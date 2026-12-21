"""@file
Carga en Odoo lo exportado con `exportar_firestore.py datos`. Corre dentro de `odoo shell`:

    MIGRACION_DATOS=<carpeta> MIGRACION_EQUIVALENCIAS=<archivo.json> \
        odoo shell -d <base> --no-http --log-level=warn < importar_odoo.py

Sin `MIGRACION_APLICAR=1` es una simulación: hace todo, informa y deshace. Se puede correr las veces que
haga falta: lo que ya se cargó se reconoce por su identificador de la app (se actualiza el padrón y no se
duplican novedades ni egresos).

El informe identifica cada caso por empresa, legajo y documento, nunca por nombre.
"""
import datetime
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

MODULE = "__migracion_rrhh__"
ROTATION = {"voluntaria": "voluntary", "involuntaria": "involuntary", "neutral": "neutral"}
CANCELLED_STATES = {"ANULADO"}
QUIET = {
    "tracking_disable": True, "mail_create_nosubscribe": True, "mail_create_nolog": True, "mail_notrack": True,
    "mail_activity_automation_skip": True, "leave_fast_create": True,
    "active_test": False,
}


class Skip(Exception):
    """El documento no se carga; el mensaje va al informe."""


class Importer:
    """Importa padrón, puestos, novedades, vacaciones y egresos de la app de Gestión de Personas."""

    def __init__(self, env, folder, config):
        self.env = env(context=dict(env.context, **QUIET))
        self.folder = Path(folder)
        self.config = config
        self.corrections = config.get("correcciones", {})
        self.counts = defaultdict(Counter)
        self.issues = defaultdict(list)
        self.today = datetime.date.today()
        self.employees = {}       # id de documento → hr.employee
        self.employee_keys = {}   # (empresa, legajo de la app) → id de documento
        self.raw_keys = {}        # id de documento → (empresa, legajo de la app), para el informe
        self.profiles = {}
        self._companies = {}
        self._departments = {}
        self._loaded = {}
        self._inactive = {}
        self._portal_people = None

    # ------------------------------------------------------------------
    # Lectura
    # ------------------------------------------------------------------
    def load(self, collection):
        if collection in self._loaded:
            return self._loaded[collection]
        self._loaded[collection] = []
        path = self.folder / f"{collection}.json"
        if not path.exists():
            self.issue(collection, "", "no está en la exportación")
            return []
        docs = json.loads(path.read_text(encoding="utf-8"))
        result = []
        for doc in docs:
            fix = self.corrections.get(f"{collection}/{doc['_id']}")
            if fix == "omitir":
                self.counts[collection]["omitidos por corrección"] += 1
                continue
            result.append({**doc, **fix} if fix else doc)
        self._loaded[collection] = result
        return result

    def issue(self, collection, doc, message):
        self.issues[collection].append((self._label(collection, doc), message))

    def _label(self, collection, doc):
        if not doc:
            return collection
        company, legajo = str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip()
        if not legajo:
            company, legajo = (self.raw_keys.get(str(doc.get("employeeId") or ""))
                               or self._portal_key(doc) or (company, "?"))
        if not re.match(r"^[A-Za-z]{0,2}\s*\d+$", legajo) and legajo != "?":
            legajo = "(no es un número)"  # puede ser el nombre de un externo: no va al informe
        parts = [company, f"legajo {legajo}"]
        if doc.get("fechaInicio"):
            parts.append(str(doc["fechaInicio"])[:10])
        return f"{' / '.join(part for part in parts if part)}  [{collection}/{doc.get('_id')}]"

    # ------------------------------------------------------------------
    # Identificador de la app ↔ registro de Odoo
    # ------------------------------------------------------------------
    def _xmlid(self, collection, key):
        return f"{collection}_{re.sub(r'[^A-Za-z0-9_]', '_', str(key))}"

    def find(self, collection, key):
        return self.env.ref(f"{MODULE}.{self._xmlid(collection, key)}", raise_if_not_found=False)

    def remember(self, collection, key, record):
        self.env["ir.model.data"].create({
            "module": MODULE, "name": self._xmlid(collection, key), "model": record._name, "res_id": record.id,
            "noupdate": True,
        })

    # ------------------------------------------------------------------
    # Conversión de valores
    # ------------------------------------------------------------------
    def date(self, value, what, required=False):
        """Fecha de la app. Con barras sólo se acepta si no se puede leer al revés.

        @throws Skip Fecha que no se puede leer sin ambigüedad.
        """
        text = str(value or "").strip()
        if not text:
            if required:
                raise Skip(f"falta {what}")
            return False
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
        if match:
            year, month, day = (int(part) for part in match.groups())
        else:
            match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", text)
            if not match:
                raise Skip(f"{what}: formato desconocido")
            day, month, year = (int(part) for part in match.groups())
            if year < 100:
                year += 2000 if year <= self.today.year % 100 else 1900
            if month > 12:
                raise Skip(f"{what}: está como mes/día")
            if day <= 12 and self.config.get("fechas_con_barras") != "dia_mes":
                raise Skip(f"{what}: con barras y ambigua (día y mes hasta 12)")
        try:
            return datetime.date(year, month, day)
        except ValueError:
            raise Skip(f"{what}: fecha inexistente") from None

    def company(self, doc):
        name = str(doc.get("empresa") or "").strip()
        if name not in self._companies:
            target = self.config.get("empresas", {}).get(name, name)
            self._companies[name] = self.env["res.company"].search([("name", "=", target)], limit=1)
        if not self._companies[name]:
            raise Skip(f"la empresa '{name}' no existe en Odoo (ver 'empresas' en las equivalencias)")
        return self._companies[name]

    def legajo(self, doc):
        text = str(doc.get("legajo") or "").strip()
        prefix = self.config.get("prefijos_legajo", {}).get(str(doc.get("empresa") or "").strip(), "")
        match = re.match(r"^([^\d]*)(\d+)$", text)
        if not match:
            raise Skip("legajo sin número")
        if match.group(1).upper() != prefix.upper():
            raise Skip(f"el prefijo del legajo no es el de la empresa ('{prefix}')")
        return int(match.group(2))

    def department(self, name):
        """Sector del grupo (sin empresa): en la app los sectores no son de una empresa, la persona sí."""
        name = str(name or "").strip()
        if not name:
            return self.env["hr.department"]
        name = self.config.get("sectores", {}).get(name, name)
        if name not in self._departments:
            Department = self.env["hr.department"]
            department = Department.search([("name", "=", name), ("company_id", "=", False)], limit=1)
            if not department:
                department = Department.create({"name": name, "company_id": False})
                self.counts["sectores"]["creados"] += 1
            self._departments[name] = department
        return self._departments[name]

    def job(self, profile_id):
        """Puesto del grupo (sin empresa), como su sector: un perfil de la app es un solo puesto."""
        profile = self.profiles.get(str(profile_id or "").strip())
        if not profile:
            return self.env["hr.job"]
        key = str(profile["_id"])
        job = self.find("perfiles", key)
        if not job:
            job = self.env["hr.job"].create({
                "name": str(profile.get("nombre") or profile.get("codigo") or "Sin nombre").strip(),
                "company_id": False,
                "department_id": self.department(profile.get("sector")).id,
            })
            self.remember("perfiles", key, job)
            self.counts["puestos"]["creados"] += 1
        return job

    def cuil(self, doc):
        from odoo.addons.hr_crucianelli.models.hr_employee import validate_cuit_cuil  # noqa: PLC0415
        digits = re.sub(r"\D", "", str(doc.get("cuil") or ""))
        if not digits:
            return False
        if len(digits) != 11 or not validate_cuit_cuil(digits):
            self.issue("employees", doc, "CUIL inválido: la ficha se carga sin CUIL")
            return False
        return digits

    # ------------------------------------------------------------------
    # Pasos
    # ------------------------------------------------------------------
    def each(self, collection, docs, handler):
        """Corre `handler` por documento; un error deja ese documento afuera y sigue."""
        for doc in docs:
            try:
                with self.env.cr.savepoint():
                    self.counts[collection][handler(doc) or "cargados"] += 1
            except Skip as skip:
                self.counts[collection]["no cargados"] += 1
                self.issue(collection, doc, str(skip))
            except Exception as error:  # noqa: BLE001 - se informa y se sigue con el resto
                self.counts[collection]["no cargados"] += 1
                self.issue(collection, doc, f"Odoo lo rechazó: {self._without_names(doc, error)}")

    def _without_names(self, doc, error):
        """Primera línea del error de Odoo, sin el nombre de la persona.

        Odoo nombra al empleado en sus mensajes y el informe se comparte: la persona ya queda identificada por
        empresa y legajo.
        """
        lines = str(error).splitlines()
        message = lines[0] if lines else type(error).__name__
        names = {str(doc.get("colaborador") or "").strip()}
        try:
            employee = self._employee_of(doc)
            if employee:
                names.add(employee.name or "")
        except Exception:  # noqa: BLE001, S110 - el informe sale igual, con el nombre que trae el documento
            pass
        for name in sorted(filter(None, names), key=len, reverse=True):
            message = re.sub(re.escape(name), "«la persona»", message, flags=re.IGNORECASE)
        return message[:200]

    def import_employees(self):
        self.profiles = {doc["_id"]: doc for doc in self.load("perfiles")}
        for doc in self.profiles.values():
            if doc.get("id"):
                self.profiles.setdefault(str(doc["id"]), doc)
        docs = self.load("employees")
        for doc in docs:
            key = (str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip())
            self.raw_keys[doc["_id"]] = self.raw_keys[str(doc.get("id") or doc["_id"])] = key
        self.each("employees", docs, self._employee)

    def _employee(self, doc):
        company = self.company(doc)
        vals = {
            "name": str(doc.get("colaborador") or "").strip(),
            "company_id": company.id,
            "legajo": self.legajo(doc),
            "contract_date_start": self.date(doc.get("fechaIngreso"), "fecha de ingreso", required=True),
            "department_id": self.department(doc.get("sector")).id,
            "integra_direccion": bool(doc.get("integraDireccion")),
        }
        if not vals["name"]:
            raise Skip("sin nombre")
        cuil = self.cuil(doc)
        if cuil:
            vals["cuil"] = cuil
        try:
            vals["birthday"] = self.date(doc.get("fechaNacimiento"), "fecha de nacimiento")
        except Skip as skip:
            self.issue("employees", doc, f"{skip}: la ficha se carga sin ese dato")
        if doc.get("email"):
            vals["work_email"] = str(doc["email"]).strip()
        if doc.get("dni"):
            vals["identification_id"] = re.sub(r"\D", "", str(doc["dni"]))
        job = self.job(doc.get("puestoId"))
        if job:
            vals["job_id"] = job.id
        extra = [self.department(name).id for name in doc.get("sectoresAdicionales") or []
                 if isinstance(name, str) and name.strip() and name.strip() != str(doc.get("sector") or "").strip()]
        vals["additional_department_ids"] = [(6, 0, sorted(set(extra) - {vals["department_id"]}))]

        Employee = self.env["hr.employee"].with_company(company)
        employee = self.find("employees", doc["_id"])
        if employee:
            if not employee.active:
                vals.pop("contract_date_start")
            employee.write(vals)
            result = "actualizados"
        else:
            employee = Employee.create(vals)
            self.remember("employees", doc["_id"], employee)
            result = "creados"
        self.employees[doc["_id"]] = employee
        if doc.get("id"):
            self.employees.setdefault(str(doc["id"]), employee)
        self.employee_keys[(str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip())] = doc["_id"]
        return result

    def _employee_of(self, doc):
        employee = self.employees.get(str(doc.get("employeeId") or ""))
        if not employee:
            key = (str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip())
            employee = self.employees.get(self.employee_keys.get(key))
        if not employee and (key := self._portal_key(doc)):
            employee = self.employees.get(self.employee_keys.get(key))
        return employee

    def _portal_key(self, doc):
        """(empresa, legajo) de la persona a la que apunta `portalPersonId`.

        Las asignaciones cargadas desde el portal de sectores no apuntan al empleado sino a su registro en
        `sector_portal_people`, que tiene la empresa y el legajo de la app.
        """
        person_id = str(doc.get("portalPersonId") or "")
        if not person_id:
            return None
        if self._portal_people is None:
            self._portal_people = {
                str(key): person for person in self.load("sector_portal_people")
                for key in (person.get("_id"), person.get("id")) if key}
        person = self._portal_people.get(person_id)
        if not person:
            return None
        return str(person.get("empresa") or "").strip(), str(person.get("legajo") or "").strip()

    def _in_app_roster(self, doc):
        """Si la persona del documento está en el padrón de la app, aunque su ficha no se haya cargado."""
        if str(doc.get("employeeId") or "") in self.raw_keys:
            return True
        key = (str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip())
        return bool(key[1]) and key in set(self.raw_keys.values())

    def import_assignments(self):
        docs = [doc for doc in self.load("asignaciones_persona_puesto") if not doc.get("esPrincipal")]
        self.each("asignaciones_persona_puesto", docs, self._assignment)

    def _assignment(self, doc):
        if self.find("asignaciones_persona_puesto", doc["_id"]):
            return "ya estaban"
        employee = self._employee_of(doc)
        if not employee:
            raise Skip("su empleado no se cargó")
        job = self.job(doc.get("puestoId"))
        result = "creadas"
        if not job:
            job = self._missing_job(doc.get("puestoId"))
            result = "creadas con un puesto que ya no está en la app"
        start = self.date(doc.get("fechaDesde"), "fecha desde", required=True)
        end = self.date(doc.get("fechaHasta"), "fecha hasta")
        if doc.get("activo") is False and not end:
            raise Skip("asignación inactiva sin fecha de fin")
        Assignment = self.env["hr.employee.job.assignment"]
        overlap = [("employee_id", "=", employee.id), ("job_id", "=", job.id),
                   "|", ("date_end", "=", False), ("date_end", ">=", start)]
        if end:
            overlap.append(("date_start", "<=", end))
        if Assignment.search_count(overlap, limit=1):
            # La app la tiene dos veces (una cargada desde el portal de sectores)
            return "repetidas en la app (no se cargan)"
        assignment = Assignment.create({
            "employee_id": employee.id, "job_id": job.id, "date_start": start, "date_end": end,
            **({} if job.department_id else {"department_id": employee.department_id.id}),
        })
        self.remember("asignaciones_persona_puesto", doc["_id"], assignment)
        return result

    def _missing_job(self, profile_id):
        """Puesto archivado para una asignación cuyo perfil ya no está en la app (el puesto se dio de baja).

        Conserva la historia de la persona; RR. HH. le puede poner el nombre real después.
        """
        key = f"faltante_{str(profile_id or '').strip()}"
        job = self.find("perfiles", key)
        if not job:
            job = self.env["hr.job"].create({
                "name": f"Puesto que ya no está en la app ({str(profile_id or '?').strip()[:8]})",
                "company_id": False, "active": False,
            })
            self.remember("perfiles", key, job)
            self.counts["puestos"]["creados archivados (ya no están en la app)"] += 1
        return job

    def import_profiles(self):
        """Todos los perfiles como puestos, también los que nadie ocupa hoy. Con `hr_crucianelli_skills`
        instalado (fase 5), además su perfil: misión, características, responsabilidades, tareas y requisitos."""
        self.each("perfiles", self.load("perfiles"), self._profile)

    def _profile(self, doc):
        existed = self.find("perfiles", doc["_id"])
        job = self.job(doc["_id"])
        if "mission" not in job._fields:
            return "ya estaban" if existed else "creados"
        if job.code or job.mission or job.description or job.duty_ids or job.requirement_ids:
            # No se pisa lo que RR. HH. ya cargó o corrigió en Odoo
            return "perfil ya estaba"
        job.write(self._profile_vals(doc))
        return "perfil cargado"

    def _profile_vals(self, doc):
        """Campos del perfil. Las competencias requeridas (paso 7), a quién reporta (fase 6) y los ocupantes
        externos (nombres de personas) no se cargan acá."""
        from odoo.tools import plaintext2html  # noqa: PLC0415

        def text(value):
            if isinstance(value, dict):
                value = value.get("descripcion") or value.get("texto") or value.get("nombre") or ""
            return str(value or "").strip()

        def requirement(category, item, name_keys, level_key=None, duration_key=None):
            item = item if isinstance(item, dict) else {"descripcion": item}
            name = next((text(item.get(key)) for key in name_keys if text(item.get(key))), "")
            level = text(item.get(level_key)) if level_key else ""
            if not name and not level:
                return None
            return (0, 0, {
                "category": category, "name": name or level, "level": level,
                "requirement": "desirable" if str(item.get("tipo") or "").lower() == "deseable" else "mandatory",
                "duration": text(item.get(duration_key)) if duration_key else "",
            })

        features = doc.get("caracteristicas") or {}
        ergonomics = doc.get("aspectosErgonomicos") or {}
        duties = [(0, 0, {"kind": "responsibility", "name": text(item)})
                  for item in doc.get("responsabilidades") or [] if text(item)]
        duties += [(0, 0, {"kind": "task", "name": text(item)}) for item in doc.get("tareasPrincipales") or [] if text(item)]
        requirements = [requirement("education", item, ("orientacion",), "nivel")
                        for item in doc.get("formacionAcademica") or []]
        requirements += [requirement("experience", item, ("descripcion",), duration_key="duracion")
                         for item in doc.get("experienciaPrevia") or []]
        requirements += [requirement("knowledge", item, ("descripcion",), "nivel")
                         for item in doc.get("formacionConocimientos") or []]
        description = text(doc.get("descripcion"))
        return {
            "code": text(doc.get("codigo")) or False,
            "area": text(doc.get("area")) or False,
            "mission": text(doc.get("mision")) or False,
            "description": plaintext2html(description) if description else False,
            "dedication": text(features.get("dedicacion")) or False,
            "shifts": text(features.get("turnos")) or False,
            "travel": text(features.get("viajes")) or False,
            "staff_in_charge": text(features.get("personalACargo")) or False,
            "physical_load": text(ergonomics.get("cargaFisica")) or False,
            "cognitive_load": text(ergonomics.get("cargaCognitiva")) or False,
            "emotional_load": text(ergonomics.get("cargaEmocional")) or False,
            "external_coverage": bool(doc.get("coberturaExterna")),
            "other_requirements": text(doc.get("requisitosAcademicos")) or False,
            "duty_ids": duties,
            "requirement_ids": [line for line in requirements if line],
        }

    # ------------------------------------------------------------------
    # Polivalencia F09-07 (fase 5, con hr_crucianelli_skills)
    # ------------------------------------------------------------------
    def import_polyvalence(self):
        """Funciones de la matriz y calificaciones con su historial. Sin `hr_crucianelli_skills` no se carga."""
        if "hr.skill.level" not in self.env or "polyvalence_value" not in self.env["hr.skill.level"]._fields:
            return
        self._f0907 = self.env.ref("hr_crucianelli_skills.skill_type_f0907")
        self._f0907_levels = {level.polyvalence_value: level for level in self._f0907.skill_level_ids}
        self.each("skills", self.load("skills"), self._function)
        history = defaultdict(list)
        for doc in self.load("historial_polivalencia"):
            history[str(doc.get("registroId") or "")].append(doc)
        self._rating_history = history
        self.each("registros_polivalencia", self.load("registros_polivalencia"), self._rating)

    def _f0907_level(self, value):
        try:
            return self._f0907_levels[int(value)]
        except (KeyError, TypeError, ValueError):
            raise Skip(f"nivel fuera de la escala F09-07 ({value})") from None

    def _function(self, doc):
        if self.find("skills", doc["_id"]):
            return "ya estaban"
        department = self.department(doc.get("sector"))
        if not department:
            raise Skip("la función no tiene sector")
        name = str(doc.get("nombreHabilidad") or "").strip()
        if not name:
            raise Skip("la función no tiene nombre")
        vals = {
            "name": name, "skill_type_id": self._f0907.id, "department_id": department.id,
            "category": str(doc.get("categoria") or doc.get("subgrupo") or "").strip() or False,
            "description": str(doc.get("descripcion") or "").strip() or False,
            "min_coverage": max(int(doc.get("coberturaMinima") or 0), 0),
            "active": doc.get("activa") is not False,
            "sequence": int(doc.get("orden") or 10),
        }
        if doc.get("puestoId"):
            vals["job_id"] = self.job(doc["puestoId"]).id
        if doc.get("nivelObjetivo") not in (None, ""):
            vals["target_level_id"] = self._f0907_level(doc["nivelObjetivo"]).id
        self.remember("skills", doc["_id"], self.env["hr.skill"].create(vals))
        return "creadas"

    def _employee_by_legajo(self, raw):
        """Persona de una calificación: la app guarda solo el legajo, con la letra de la empresa (F, L) o sin
        letra para la empresa que no tiene prefijo."""
        match = re.match(r"^([A-Za-z]*)\s*(\d+)$", str(raw or "").strip())
        if not match:
            raise Skip("el legajo no es un número (¿externo cargado por nombre?)")
        prefix, number = match.group(1).upper(), int(match.group(2))
        prefixes = self.config.get("prefijos_legajo", {})
        names = [name for name in self.config.get("empresas", {}) if str(prefixes.get(name) or "").upper() == prefix]
        if len(names) != 1:
            raise Skip(f"no se sabe de qué empresa es el legajo (prefijo '{prefix}')")
        company = self.company({"empresa": names[0]})
        employee = self.env["hr.employee"].with_context(active_test=False).search(
            [("company_id", "=", company.id), ("legajo", "=", number)])
        if len(employee) != 1:
            raise Skip("no hay una ficha con ese legajo" if not employee else "hay más de una ficha con ese legajo")
        return employee

    def _rating(self, doc):
        """Calificación vigente y, antes, una por cada cambio del historial: cada una vale desde su fecha hasta el
        día anterior a la siguiente, como guarda el historial `hr_skills`."""
        if self.find("registros_polivalencia", doc["_id"]):
            return "ya estaban"
        employee = self._employee_by_legajo(doc.get("legajo"))
        skill = self.find("skills", doc.get("skillId"))
        if not skill:
            raise Skip("su función no se cargó (ver skills)")
        Rating = self.env["hr.employee.skill"]
        if Rating.search_count([("employee_id", "=", employee.id), ("skill_id", "=", skill.id)]):
            return "repetidas en la app (no se cargan)"
        origins = {"manual": "manual", "excel": "excel", "migracion": "migration", "edicion_masiva": "bulk",
                   "capacitacion": "training"}
        steps = []
        for entry in sorted(self._rating_history.get(str(doc["_id"]), []), key=lambda e: str(e.get("fecha") or "")):
            day = self.date(entry.get("fecha"), "fecha del historial")
            if day:
                steps.append({"day": day, "value": entry.get("nivelNuevo"), "evaluator": entry.get("usuario"),
                              "note": entry.get("observacion"), "origin": origins.get(entry.get("origen"), "migration")})
        current_day = self.date(doc.get("fechaEvaluacion") or doc.get("updatedAt"), "fecha de evaluación", required=True)
        current = {"day": current_day, "value": doc.get("nivel"), "evaluator": doc.get("evaluadoPor"),
                   "note": doc.get("observaciones"), "origin": "migration"}
        if steps and self._f0907_level(steps[-1]["value"]) == self._f0907_level(current["value"]):
            last = steps[-1]
            last.update({k: v for k, v in current.items() if k in ("evaluator", "note") and v})
            last["day"] = min(last["day"], current["day"])
        else:
            current["day"] = max([current["day"]] + [step["day"] for step in steps])
            steps.append(current)
        by_day = {}
        for step in steps:  # dos cambios el mismo día: queda el último
            by_day[step["day"]] = step
        steps = [by_day[day] for day in sorted(by_day)]
        vigente = None
        for index, step in enumerate(steps):
            following = steps[index + 1]["day"] if index + 1 < len(steps) else None
            vigente = Rating.create({
                "employee_id": employee.id, "skill_id": skill.id, "skill_type_id": self._f0907.id,
                "skill_level_id": self._f0907_level(step["value"]).id, "valid_from": step["day"],
                "valid_to": following - datetime.timedelta(days=1) if following else False,
                "evaluator": str(step["evaluator"] or "").strip() or False,
                "note": str(step["note"] or "").strip() or False, "origin": step["origin"],
            })
        self.remember("registros_polivalencia", doc["_id"], vigente)
        return "cargadas con historial" if len(steps) > 1 else "cargadas"

    def import_leaves(self):
        docs = self.load("novedades")
        codes = self.config.get("tipos_novedad", {})
        wanted = []
        for doc in docs:
            kind = str(doc.get("tipo") or "").strip()
            if kind not in codes:
                self.counts["novedades"][f"no cargadas: tipo sin equivalencia ({kind})"] += 1
            elif not codes[kind]:
                self.counts["novedades"][f"no se migran: {kind}"] += 1
            else:
                wanted.append(doc)
        self._vacation_allocations()
        self.each("novedades", sorted(wanted, key=lambda doc: str(doc.get("fechaInicio"))), self._leave)

    def _vacation_allocations(self):
        Allocation = self.env["hr.leave.allocation"]
        employees = self.env["hr.employee"].browse(sorted({e.id for e in self.employees.values() if e.active}))
        for year in self.config.get("vacaciones_años", []):
            for company in employees.company_id:
                group = employees.filtered(lambda e, c=company: e.company_id == c)
                created = Allocation.with_company(company)._lct_generate(int(year), group)
                self.counts["vacaciones"][f"asignaciones {year} creadas"] += len(created)
        self.each("vacaciones_saldos", self.load("vacaciones_saldos"), self._balance)

    def _balance(self, doc):
        employee = self._employee_of(doc)
        if not employee:
            raise Skip("su empleado no se cargó")
        year = int(doc.get("periodo") or 0)
        Allocation = self.env["hr.leave.allocation"].with_company(employee.company_id)
        allocation = Allocation.search([("employee_id", "=", employee.id), ("lct_year", "=", year)], limit=1)
        if not allocation:
            allocation = Allocation._lct_generate(year, employee)
        if not allocation:
            raise Skip(f"no le corresponde asignación de {year} según su ingreso")
        allocation.lct_days_paid = float(doc.get("diasLiquidados") or 0)
        expected = float(doc.get("diasCorrespondientes") or 0)
        if expected and expected != allocation.number_of_days:
            self.issue("vacaciones_saldos", doc,
                       f"la app dice {expected:g} días de {year} y Odoo calcula {allocation.number_of_days:g}: revisar")
        return "saldos actualizados"

    def _leave(self, doc):
        if self.find("novedades", doc["_id"]):
            return "ya estaban"
        employee = self._employee_of(doc)
        if not employee:
            raise Skip("su empleado no se cargó")
        code = self.config["tipos_novedad"][str(doc.get("tipo")).strip()]
        leave_type = self.env["hr.leave.type"].search(
            [("code", "=", code), ("company_id", "in", [False, employee.company_id.id])], limit=1)
        if not leave_type:
            raise Skip(f"no hay tipo de novedad con código {code}")
        start = self.date(doc.get("fechaInicio"), "fecha de inicio", required=True)
        end = self.date(doc.get("fechaFin"), "fecha de fin") or start
        if end < start:
            raise Skip("la fecha de fin es anterior a la de inicio")
        hours = str(doc.get("unidad") or "").strip().lower().startswith("hora")
        note = str(doc.get("observaciones") or "").strip()
        vals = {
            "employee_id": employee.id, "holiday_status_id": leave_type.id,
            "request_date_from": start, "request_date_to": end,
        }
        if hours:
            amount = float(doc.get("diasOHoras") or 0)
            if leave_type.request_unit != "hour":
                raise Skip(f"está en horas ({amount:g}) y el tipo {code} se carga por día")
            if not 0 < amount <= 12 or start != end:
                raise Skip(f"cantidad de horas fuera de rango ({amount:g})")
            # La app no guarda el horario: se toma desde las 8:00 y se aclara en la descripción.
            vals.update(request_unit_hours=True, request_hour_from=8.0, request_hour_to=8.0 + amount)
            note = f"{note} (migrado: {amount:g} h, horario estimado)".strip()
        vals["name"] = note or str(doc.get("tipo")).strip()
        Leave = self.env["hr.leave"].with_company(employee.company_id)
        other = Leave.search([
            ("employee_id", "=", employee.id), ("state", "not in", ("refuse", "cancel")),
            ("request_date_from", "<=", end), ("request_date_to", ">=", start),
        ], limit=1)
        if other and not hours:
            other_type = other.holiday_status_id
            if other_type == leave_type and (other.request_date_from, other.request_date_to) == (start, end):
                return "repetidas en la app (no se cargan)"
            raise Skip(f"se superpone con {other_type.code or other_type.name} del "
                       f"{other.request_date_from:%d/%m/%Y} al {other.request_date_to:%d/%m/%Y}")
        leave = Leave.create(vals)
        if leave.state in ("confirm", "validate1"):
            leave.action_approve()
        if leave.state == "validate1":
            leave.action_approve()
        if leave.state != "validate":
            raise Skip(f"no quedó aprobada (estado {leave.state})")
        self.remember("novedades", doc["_id"], leave)
        return f"creadas {code}"

    def import_departures(self):
        self.each("egresos", sorted(self.load("egresos"), key=lambda doc: str(doc.get("fechaEgreso"))), self._departure)
        for doc_id, employee in self.employees.items():
            if employee.active and self._inactive.get(doc_id):
                self.issue("employees", self._inactive[doc_id], "figura INACTIVO en la app y no tiene egreso: quedó activo")

    def _reason(self, doc):
        name = str(doc.get("motivo") or "").strip()
        target = self.config.get("motivos_egreso", {}).get(name, name)
        rotation = ROTATION.get(str(doc.get("tipoRotacion") or "").strip().lower())
        Reason = self.env["hr.departure.reason"]
        for lang, _name in self.env["res.lang"].get_installed():
            reason = Reason.with_context(lang=lang).search([("name", "=ilike", target)], limit=1)
            if reason:
                return reason, rotation
        if not target:
            raise Skip("egreso sin motivo")
        self.counts["egresos"]["motivos creados"] += 1
        return Reason.create({"name": target, "rotation_type": rotation or "neutral"}), rotation

    def _departure(self, doc):
        if str(doc.get("estado") or "").strip().upper() in CANCELLED_STATES:
            return "anulados en la app (no se cargan)"
        if self.find("egresos", doc["_id"]):
            return "ya estaban"
        employee = self._employee_of(doc)
        date = self.date(doc.get("fechaEgreso"), "fecha de egreso", required=True)
        external_note = ""
        if not employee:
            if self._in_app_roster(doc):
                # Está en el padrón pero su ficha no se cargó: crearle otra la duplicaría
                raise Skip("su empleado no se cargó (ver employees)")
            mode = self.config.get("egresos_sin_empleado") or "omitir"
            if mode not in ("crear", "externo"):
                raise Skip("no está en el padrón de la app (¿externo?): no se carga")
            company = self.company(doc)
            vals = {
                "name": str(doc.get("colaborador") or "").strip() or "Sin nombre", "company_id": company.id,
                "department_id": self.department(doc.get("sector")).id,
            }
            if mode == "externo":
                # Sin legajo: el de la app puede ser de la agencia y chocar con uno de la nómina
                vals["employee_type"] = "contractor"
                external_note = f"Externo. Legajo en la app: {str(doc.get('legajo') or '-').strip()}"
            else:
                vals["legajo"] = self.legajo(doc)
            employee = self.env["hr.employee"].with_company(company).create(vals)
            self.remember("egresos_persona", doc["_id"], employee)
            self.counts["egresos"]["fichas de externos creadas" if external_note else "fichas creadas para egresados"] += 1
        reason, rotation = self._reason(doc)
        description = str(doc.get("observaciones") or doc.get("motivoDetalle") or "").strip()
        vals = {
            "employee_id": employee.id, "date": date, "reason_id": reason.id,
            "description": "\n".join(filter(None, [external_note, description])) or False,
        }
        if rotation:
            vals["rotation_type"] = rotation
        departure = self.env["hr.employee.departure"].with_company(employee.company_id).create(vals)
        self.remember("egresos", doc["_id"], departure)
        return "efectivos" if departure.state == "done" else "programados"

    # ------------------------------------------------------------------
    def run(self):
        self.import_employees()
        self._inactive = {
            doc["_id"]: doc for doc in self.load("employees") if str(doc.get("estado") or "").upper() == "INACTIVO"}
        self.import_assignments()
        self.import_profiles()
        self.import_polyvalence()
        self.import_leaves()       # antes de los egresos: a una ficha archivada no se le cargan novedades
        self.import_departures()
        return self.report()

    def report(self):
        lines = ["== Resultado"]
        for collection, counter in self.counts.items():
            lines.append(f"{collection}:")
            lines.extend(f"   {name}: {count}" for name, count in sorted(counter.items()))
        lines.append("")
        lines.append("== Para revisar")
        for collection, entries in self.issues.items():
            summary = Counter(re.sub(r"\(.*?\)|'.*?'|\d+", "…", message) for _label, message in entries)
            lines.append(f"{collection}: {len(entries)}")
            lines.extend(f"   {count} × {message}" for message, count in summary.most_common())
            lines.extend(f"      {label}: {message}" for label, message in entries)
        return "\n".join(lines) + "\n"


def main(env):
    folder = os.environ.get("MIGRACION_DATOS")
    config_path = os.environ.get("MIGRACION_EQUIVALENCIAS")
    if not folder or not config_path:
        raise SystemExit("Faltan MIGRACION_DATOS (carpeta) y MIGRACION_EQUIVALENCIAS (archivo .json).")
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    apply = os.environ.get("MIGRACION_APLICAR") == "1"
    report = Importer(env, folder, config).run()
    if apply:
        env.cr.commit()
        report += "\nAPLICADO: los cambios quedaron guardados.\n"
    else:
        env.cr.rollback()
        report += "\nSIMULACIÓN: no se guardó nada. Para aplicar, MIGRACION_APLICAR=1.\n"
    output = os.environ.get("MIGRACION_INFORME")
    if output:
        Path(output).write_text(report, encoding="utf-8")
    print(report)


if "env" in globals():
    main(env)  # noqa: F821 - `env` lo define `odoo shell`

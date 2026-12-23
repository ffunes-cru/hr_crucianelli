import base64
import binascii
import csv
import io
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime

from markupsafe import Markup

from odoo import Command, api, fields, models
from odoo.exceptions import UserError

from ..models.hr_employee import normalize_cuit_cuil, validate_cuit_cuil


COLUMNS = {
    "colaborador": ("name", "Colaborador"),
    "sector": ("department_id", "Sector"),
    "correo": ("work_email", "Correo"),
    "fechaingreso": ("contract_date_start", "Fecha de ingreso"),
    "cuil": ("cuil", "CUIL"),
    "dni": ("identification_id", "DNI"),
    "fechanacimiento": ("birthday", "Fecha de nacimiento"),
}
APP_CSV_LIMIT = 4 * 1024 * 1024


def _key(value):
    ascii_value = unicodedata.normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_value)


class HrRosterImport(models.TransientModel):
    _name = "hr.roster.import"
    _description = "Importar las fichas de la nómina"

    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    # La regla debe detectar también las empresas que dejaron de ser visibles.
    preview_company_ids = fields.Many2many("res.company", readonly=True, bypass_search_access=True)
    csv_file = fields.Binary(string="CSV de la app", required=True, attachment=False)
    filename = fields.Char()
    plan = fields.Json(readonly=True)
    preview = fields.Html(string="Vista previa", readonly=True)
    has_updates = fields.Boolean(readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [
            dict(vals, company_id=self.env.company.id, preview_company_ids=[Command.clear()],
                 plan=False, preview=False, has_updates=False)
            for vals in vals_list
        ]
        return super().create(vals_list)

    def write(self, vals):
        if vals.keys() - {"csv_file", "filename"}:
            raise UserError(self.env._("Los resultados del análisis se generan desde el asistente."))
        if self.filtered("plan"):
            raise UserError(self.env._("Para cambiar el archivo, volvé al primer paso."))
        return super().write(vals)

    def _read_csv(self):
        try:
            content = base64.b64decode(self.with_context(bin_size=False).csv_file)
            if len(content) > APP_CSV_LIMIT:
                raise UserError(self.env._("El CSV supera el tamaño máximo de 4 MB."))
            reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), delimiter=";", strict=True)
            headers = [_key(value) for value in next(reader, [])]
            if not {"legajo", "empresa"} <= set(headers) or len(headers) != len(set(headers)):
                raise UserError(self.env._("Usá el CSV de Nómina de Personal de la app, con Empresa y Legajo."))
            rows = []
            for number, row in enumerate(reader, 2):
                if not any(value.strip() for value in row):
                    continue
                if len(row) != len(headers):
                    raise UserError(self.env._("La fila %s tiene una cantidad incorrecta de columnas.", number))
                rows.append((number, dict(zip(headers, map(str.strip, row)))))
        except (TypeError, UnicodeError, binascii.Error, csv.Error) as error:
            raise UserError(self.env._("El archivo tiene que ser un CSV de la app en UTF-8.")) from error
        if not rows:
            raise UserError(self.env._("El CSV está vacío."))
        return rows

    @api.model
    def _legajo(self, company, value):
        pattern = r"[fF]?([0-9]+)" if _key(company.name) == "fertecsa" else r"([0-9]+)"
        match = re.fullmatch(pattern, value)
        if match and 0 < len(match[1].lstrip("0")) <= 10:
            number = int(match[1].lstrip("0"))
            if number <= 2147483647:
                return number
        return False

    def _changes(self, employee, row, departments):
        changes = {}
        for header, (field, label) in COLUMNS.items():
            value = row.get(header)
            if not value:
                continue
            old = employee[field]
            old_display, new_display = False, False
            if field in ("birthday", "contract_date_start"):
                try:
                    value = (
                        datetime.strptime(value, "%d/%m/%Y").date() if "/" in value else date.fromisoformat(value)
                    ).isoformat()
                except ValueError as error:
                    raise UserError(self.env._("Fecha inválida en %s.", label)) from error
                old = old.isoformat() if old else False
            elif field == "department_id":
                candidates = departments.get(_key(value), self.env["hr.department"])
                candidates = candidates.filtered(
                    lambda sector: not sector.company_id or sector.company_id == employee.company_id
                )
                if len(candidates) != 1:
                    raise UserError(self.env._("El sector no tiene una correspondencia única en Odoo."))
                old_display = old.name
                old = old.id
                new_display = candidates.name
                value = candidates.id
            elif field in ("cuil", "identification_id"):
                value = normalize_cuit_cuil(value)
                if not value.isascii() or not value.isdigit() or (field == "cuil" and not validate_cuit_cuil(value)):
                    raise UserError(self.env._("Valor inválido en %s.", label))
                if old and normalize_cuit_cuil(old) != value:
                    raise UserError(self.env._("%s difiere de la ficha. Revisá a quién pertenece el legajo.", label))
                if old:
                    continue
            if old != value:
                changes[field] = {"old": old, "new": value, "before": old_display or old, "after": new_display or value}
        return changes

    def _build_plan(self):
        companies_by_name = defaultdict(lambda: self.env["res.company"])
        for company in self.env.companies:
            companies_by_name[_key(company.name)] |= company
        departments = defaultdict(lambda: self.env["hr.department"])
        for department in self.env["hr.department"].search([("company_id", "in", [False, *self.env.companies.ids])]):
            departments[_key(department.name)] |= department

        source = []
        for number, row in self._read_csv():
            companies = companies_by_name[_key(row["empresa"])]
            legajo = self._legajo(companies, row["legajo"]) if len(companies) == 1 else False
            key = (companies.id, legajo) if legajo else None
            active = not row.get("estado") or _key(row["estado"]) == "activo"
            source.append((number, row, key, active))
        keys = Counter(key for _, _, key, active in source if key and active)
        employees = {
            (employee.company_id.id, employee.legajo): employee
            for employee in self.env["hr.employee"].with_context(active_test=True).search([
                ("active", "=", True),
                ("company_id", "in", list({company for company, _ in keys})),
                ("legajo", "in", list({legajo for _, legajo in keys})),
            ])
        }

        plan = []
        for number, row, key, active in source:
            result = {
                "row": number, "company": row["empresa"], "legajo": row["legajo"],
                "name": row.get("colaborador", ""),
            }
            plan.append(result)
            if not active:
                result["issue"] = self.env._("Estado distinto de Activo en el CSV.")
            elif not key:
                result["issue"] = self.env._("Empresa sin correspondencia entre las habilitadas o legajo inválido.")
            elif keys[key] != 1:
                result["issue"] = self.env._("Empresa y legajo repetidos en el CSV.")
            elif key not in employees:
                result["issue"] = self.env._("Sin ficha activa para esta empresa y legajo.")
            else:
                employee = employees[key]
                result["employee"] = employee.id
                try:
                    result["changes"] = self._changes(employee, row, departments)
                except UserError as error:
                    result["issue"] = str(error)
        self._check_proposed_cuils(plan)
        return plan

    def _check_proposed_cuils(self, plan):
        employee_model = self.env["hr.employee"].with_context(active_test=True)
        proposed = []
        for row in plan:
            if "cuil" in row.get("changes", {}):
                company = employee_model.browse(row["employee"]).company_id
                proposed.append((row, (company.id, row["changes"]["cuil"]["new"])))
        if not proposed:
            return
        keys = Counter(key for _, key in proposed)
        used = {
            (employee.company_id.id, employee.cuil)
            for employee in employee_model.search([
                ("active", "=", True),
                ("company_id", "in", list({company for company, _ in keys})),
                ("cuil", "in", list({cuil for _, cuil in keys})),
            ])
        }
        for row, key in proposed:
            if keys[key] > 1 or key in used:
                row.pop("changes")
                row["issue"] = self.env._("CUIL repetido en el CSV o usado por otra ficha activa de la empresa.")

    def _render_preview(self, plan):
        names_by_field = dict(COLUMNS.values())
        counts = Counter("omitted" if row.get("issue") else "update" if row["changes"] else "same" for row in plan)
        summary = self.env._(
            "%(update)s para actualizar · %(same)s sin cambios · %(omitted)s omitidas",
            update=counts["update"], same=counts["same"], omitted=counts["omitted"],
        )
        lines = []
        for row in plan:
            if row.get("issue"):
                difference = Markup("<strong>%s</strong> %s") % (self.env._("Omitida."), row["issue"])
            elif row["changes"]:
                difference = Markup("<br/>").join(
                    Markup("<strong>%s</strong> %s → %s")
                    % (names_by_field[field], values["before"] or "—", values["after"])
                    for field, values in row["changes"].items()
                )
            else:
                difference = Markup("%s") % self.env._("Sin cambios")
            lines.append(Markup("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>") % (
                row["row"], row["company"], row["legajo"], row["name"], difference,
            ))
        return Markup(
            '<p><strong>%s</strong></p><table class="table table-sm table-striped">'
            "<thead><tr><th>Fila</th><th>Empresa</th><th>Legajo</th><th>Colaborador</th>"
            "<th>Cambios previstos (anterior → nuevo)</th></tr></thead><tbody>%s</tbody></table>"
        ) % (summary, Markup("").join(lines))

    def _reopen(self):
        action = self.env["ir.actions.act_window"]._for_xml_id("hr_crucianelli.action_hr_roster_import")
        action["res_id"] = self.id
        return action

    def action_preview(self):
        self.ensure_one()
        self.check_access("write")
        self.lock_for_update()
        plan = self._build_plan()
        super().write({
            "plan": plan,
            "preview_company_ids": [Command.set(self.env.companies.ids)],
            "has_updates": any(row.get("changes") for row in plan),
            "preview": self._render_preview(plan),
        })
        return self._reopen()

    def action_back(self):
        self.ensure_one()
        self.check_access("write")
        self.lock_for_update()
        super().write({
            "plan": False, "has_updates": False, "preview": False, "preview_company_ids": [Command.clear()],
        })
        return self._reopen()

    def action_apply(self):
        self.ensure_one()
        self.check_access("write")
        self.lock_for_update()
        if not self.has_updates or not self.plan:
            raise UserError(self.env._("Generá una vista previa con cambios antes de aplicar."))
        employees = self.env["hr.employee"].browse([row["employee"] for row in self.plan if row.get("changes")])
        employees.check_access("write")
        employees.lock_for_update()
        employees.version_id.lock_for_update()
        if self._build_plan() != self.plan:
            raise UserError(self.env._("Los datos cambiaron desde la revisión. Volvé a generar la vista previa."))
        with self.env.cr.savepoint():
            for row in self.plan:
                changes = row.get("changes")
                if changes:
                    values = {field: value["new"] for field, value in changes.items()}
                    try:
                        employees.browse(row["employee"]).write(values)
                    except UserError as error:
                        raise UserError(self.env._("Fila %(row)s. %(reason)s", row=row["row"], reason=str(error))) from error
        count = len(employees)
        self.unlink()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success", "message": self.env._("Se actualizaron %s fichas.", count),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }

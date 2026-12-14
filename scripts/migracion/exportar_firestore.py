#!/usr/bin/env python3
"""@file
Exporta la app de Gestión de Personas (Firestore) para migrarla a Odoo.

Tiene dos órdenes separadas:

- ``esquema``: lee la base y escribe un resumen **sin datos de personas** (colecciones, campos, tipos,
  formatos y los valores de unos pocos campos de catálogo). Ese resumen se puede compartir.
- ``datos``: baja cada colección a un JSON. Esos archivos tienen datos personales: quedan en la máquina
  donde se corre y no se comparten ni se suben a un repositorio.

``esquema`` también puede leer una carpeta ya exportada (``--desde``), sin conectarse.
"""
import argparse
import base64
import datetime
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Campos de catálogo: lo único cuyos valores aparecen en el resumen.
CATALOG_FIELDS = {
    "tipo", "empresa", "sector", "unidad", "estado", "estadoAprobacion", "macroArea", "activo", "rol", "role",
    "motivo", "tipoRotacion",
}
# Fechas de las que se informa la cantidad por año. La de nacimiento queda afuera a propósito.
YEAR_FIELDS = {"fechaInicio", "fechaFin", "fechaIngreso", "fechaEgreso", "creadoEl", "createdAt", "updatedAt"}
# Campos de los que se informa el formato (dígitos como 9, letras como A), nunca el valor.
SHAPE_FIELDS = YEAR_FIELDS | {"legajo", "cuil", "dni", "fechaNacimiento"}

MAX_VALUES = 60       # más valores distintos que esto: no es un catálogo, se informa sólo la cantidad
MAX_VALUE_LENGTH = 60  # un valor más largo es texto libre: no se muestra
MAX_FIELDS = 80       # más campos distintos que esto: son claves dinámicas (legajos, mails), no se listan
MAX_SHAPES = 8
# Un nombre de campo con @ o sólo de números es un mail o un legajo usado como clave: no se muestra.
_DYNAMIC_KEY = re.compile(r"@|^\d+$")


def _type_name(value):
    if value is None:
        return "vacío"
    if isinstance(value, bool):
        return "booleano"
    if isinstance(value, (int, float)):
        return "número"
    if isinstance(value, str):
        return "texto" if value.strip() else "texto vacío"
    if isinstance(value, list):
        return "lista"
    if isinstance(value, dict):
        return "mapa"
    return type(value).__name__


def _shape(value):
    """Formato de un valor: '20-12345678-9' → '99-99999999-9'."""
    text = re.sub(r"[^\W\d_]", "A", str(value), flags=re.UNICODE)
    return re.sub(r"\d", "9", text)


def _year(value):
    text = str(value)
    match = re.match(r"^(\d{4})-\d{2}-\d{2}", text) or re.match(r"^\d{1,2}/\d{1,2}/(\d{4})", text)
    return match.group(1) if match else None


def summarize_collection(docs):
    """Resumen de una colección sin valores personales."""
    fields = defaultdict(lambda: {"presentes": 0, "tipos": Counter(), "valores": Counter(),
                                  "formatos": Counter(), "años": Counter()})
    for doc in docs:
        for name, value in doc.items():
            if name == "_id":
                continue
            if _DYNAMIC_KEY.search(name):
                name = "<clave dinámica>"
            info = fields[name]
            info["presentes"] += 1
            kind = _type_name(value)
            info["tipos"][kind] += 1
            if kind in ("vacío", "texto vacío", "lista", "mapa"):
                continue
            if name in CATALOG_FIELDS:
                info["valores"][str(value).strip()] += 1
            if name in SHAPE_FIELDS:
                info["formatos"][_shape(value)] += 1
            if name in YEAR_FIELDS:
                info["años"][_year(value) or "sin año"] += 1

    summary = {"documentos": len(docs)}
    if len(fields) > MAX_FIELDS:
        summary["campos"] = f"{len(fields)} nombres de campo distintos: son claves dinámicas, no se listan"
        return summary
    summary["campos"] = {}
    for name in sorted(fields):
        info = fields[name]
        entry = {"presentes": info["presentes"], "tipos": dict(info["tipos"])}
        values = info["valores"]
        if values:
            if len(values) > MAX_VALUES or any(len(value) > MAX_VALUE_LENGTH or "@" in value for value in values):
                entry["valores"] = f"{len(values)} valores distintos (no se listan)"
            else:
                entry["valores"] = dict(values.most_common())
        if info["formatos"]:
            common = info["formatos"].most_common(MAX_SHAPES)
            entry["formatos"] = dict(common)
            rest = len(info["formatos"]) - len(common)
            if rest > 0:
                entry["otros_formatos"] = rest
        if info["años"]:
            entry["años"] = dict(sorted(info["años"].items()))
        summary["campos"][name] = entry
    return summary


def cross_checks(collections):
    """Controles entre colecciones, sólo en cantidades."""
    checks = {}
    employees = collections.get("employees")
    if employees is None:
        return checks

    def key(doc):
        return (str(doc.get("empresa") or "").strip(), str(doc.get("legajo") or "").strip())

    keys = Counter(key(doc) for doc in employees)
    checks["empleados_sin_legajo"] = sum(count for (_company, legajo), count in keys.items() if not legajo)
    checks["legajos_repetidos_en_la_misma_empresa"] = sum(
        1 for (_company, legajo), count in keys.items() if legajo and count > 1)
    checks["empleados_sin_fecha_de_ingreso"] = sum(1 for doc in employees if not doc.get("fechaIngreso"))
    checks["empleados_sin_cuil"] = sum(1 for doc in employees if not doc.get("cuil"))
    # Prefijo de letras del legajo por empresa: sólo las letras, nunca el número.
    prefixes = Counter(
        f"{company}: prefijo '{re.match(r'[^0-9]*', legajo).group(0)}'" for (company, legajo) in keys if legajo)
    checks.update({f"legajos_de_{name}": count for name, count in sorted(prefixes.items())})
    # Fechas de ingreso con barras: cuáles se leen de una sola forma y cuáles no.
    slashed = Counter()
    for doc in employees:
        match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", str(doc.get("fechaIngreso") or "").strip())
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            order = "mes/día" if second > 12 else "día/mes" if first > 12 else "ambigua (día y mes hasta 12)"
            slashed[f"{order}, año de {len(match.group(3))} cifras"] += 1
    checks.update({f"ingresos_con_barras_{name}": count for name, count in sorted(slashed.items())})
    egresos = collections.get("egresos")
    if egresos is not None:
        ids = {doc.get("id") or doc.get("_id") for doc in employees} | {doc.get("_id") for doc in employees}
        checks["egresos_con_empleado_en_el_padrón"] = sum(
            1 for doc in egresos if doc.get("employeeId") in ids or key(doc) in keys)
        checks["egresos_sin_empleado_en_el_padrón"] = len(egresos) - checks["egresos_con_empleado_en_el_padrón"]
    legajos = {legajo for (_company, legajo) in keys if legajo}
    novedades = collections.get("novedades")
    if novedades is not None:
        checks["novedades_con_legajo_que_no_es_de_ningún_empleado"] = sum(
            1 for doc in novedades if str(doc.get("legajo") or "").strip() not in legajos)
        checks["novedades_con_fin_anterior_al_inicio"] = sum(
            1 for doc in novedades
            if doc.get("fechaInicio") and doc.get("fechaFin")
            and _year(doc["fechaInicio"]) and str(doc["fechaFin"]) < str(doc["fechaInicio"]))
    return checks


def build_summary(collections):
    return {
        "colecciones": {name: summarize_collection(docs) for name, docs in sorted(collections.items())},
        "controles": cross_checks(collections),
    }


def render_summary(summary):
    lines = []
    for name, info in summary["colecciones"].items():
        lines.append(f"== {name}: {info['documentos']} documentos")
        if isinstance(info["campos"], str):
            lines.append(f"   {info['campos']}")
            continue
        for field, entry in info["campos"].items():
            types = ", ".join(f"{kind} {count}" for kind, count in entry["tipos"].items())
            lines.append(f"   {field}: en {entry['presentes']} ({types})")
            for label in ("valores", "formatos", "años"):
                value = entry.get(label)
                if isinstance(value, dict):
                    lines.append(f"      {label}: " + "; ".join(f"{key} = {count}" for key, count in value.items()))
                elif value:
                    lines.append(f"      {label}: {value}")
            if entry.get("otros_formatos"):
                lines.append(f"      y {entry['otros_formatos']} formatos más")
        lines.append("")
    if summary["controles"]:
        lines.append("== Controles")
        lines.extend(f"   {name.replace('_', ' ')}: {count}" for name, count in summary["controles"].items())
    return "\n".join(lines) + "\n"


def _plain(value):
    """Convierte los tipos de Firestore a algo que entra en un JSON."""
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return base64.b64encode(value).decode()
    if hasattr(value, "latitude") and hasattr(value, "longitude"):
        return {"latitude": value.latitude, "longitude": value.longitude}
    if hasattr(value, "path") and not isinstance(value, (str, int, float, bool)):
        return value.path
    return value


# Lo que carga hoy `importar_odoo.py`. Bajar sólo esto son unas 17.500 lecturas, no las 23.000 de la base.
# `sector_portal_people` no se importa: sirve para encontrar al empleado de las asignaciones del portal.
IMPORTED_COLLECTIONS = (
    "employees", "perfiles", "asignaciones_persona_puesto", "novedades", "egresos", "vacaciones_saldos",
    "sector_portal_people",
    # Polivalencia F09-07 (fase 5): unas 15.600 lecturas más
    "skills", "registros_polivalencia", "historial_polivalencia",
)


def read_firestore(project, database, only=None, skip=(), on_collection=None):
    """Colecciones de primer nivel. Las subcolecciones no se leen: la app no las usa.

    Cada documento leído cuenta para la cuota diaria de Firestore (50.000 en el plan gratuito, compartida
    con la app). Si la cuota se agota, lo ya bajado queda guardado por `on_collection`.

    @param only Nombres de colección a leer (por defecto, todas).
    @param skip Colecciones que no se vuelven a leer.
    @param on_collection Se llama con (nombre, documentos) al terminar cada colección.
    """
    try:
        from google.cloud import firestore  # noqa: PLC0415
    except ImportError:
        sys.exit("Falta la librería: correr con  uv run --no-project --with google-cloud-firestore python …")
    client = firestore.Client(project=project, database=database)
    collections = {}
    found = False
    for collection in client.collections():
        found = True
        if (only and collection.id not in only) or collection.id in skip:
            continue
        try:
            docs = [{"_id": doc.id, **_plain(doc.to_dict() or {})} for doc in collection.stream()]
        except Exception as error:  # noqa: BLE001 - se corta con un mensaje claro en vez de la traza
            if "Quota exceeded" not in str(error) and "ResourceExhausted" not in type(error).__name__:
                raise
            sys.exit(
                f"Se agotó la cuota diaria de lecturas de Firestore en '{collection.id}'. La app tampoco puede "
                "leer hasta que se renueve (medianoche de la hora del Pacífico). Volver a correr después: "
                "lo que ya se bajó no se vuelve a leer.")
        collections[collection.id] = docs
        if on_collection:
            on_collection(collection.id, docs)
        print(f"  {collection.id}: {len(docs)}", file=sys.stderr)
    if not found:
        sys.exit("La base no tiene colecciones: revisar --proyecto y --base (no es la '(default)').")
    return collections


def read_folder(folder):
    files = sorted(Path(folder).glob("*.json"))
    if not files:
        sys.exit(f"No hay archivos .json en {folder}")
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in files}


def _private_folder(path):
    """Carpeta sólo para el usuario y fuera de cualquier repositorio."""
    folder = Path(path).expanduser().resolve()
    for parent in (folder, *folder.parents):
        if (parent / ".git").exists():
            sys.exit(f"{folder} está dentro de un repositorio ({parent}). Elegir una carpeta fuera de git.")
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    return folder


def _write_private(path, text):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)


def command_schema(args):
    collections = read_folder(args.desde) if args.desde else read_firestore(args.proyecto, args.base)
    summary = build_summary(collections)
    text = render_summary(summary)
    if args.salida:
        Path(args.salida).write_text(text, encoding="utf-8")
        Path(args.salida).with_suffix(".json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Resumen en {args.salida}", file=sys.stderr)
    else:
        print(text)


def command_data(args):
    folder = _private_folder(args.salida)
    only = None if args.todas else set(args.colecciones or IMPORTED_COLLECTIONS)
    done = set() if args.rehacer else {path.stem for path in folder.glob("*.json")}
    if done:
        print(f"Ya estaban y no se vuelven a leer: {', '.join(sorted(done))}", file=sys.stderr)

    def save(name, docs):
        _write_private(folder / f"{name}.json", json.dumps(docs, ensure_ascii=False, indent=1))

    collections = read_firestore(args.proyecto, args.base, only=only, skip=done, on_collection=save)
    print(f"{len(collections)} colecciones nuevas en {folder}. Tienen datos personales: no compartir ni subir.",
          file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].replace("@file\n", ""))
    commands = parser.add_subparsers(dest="orden", required=True)

    def connection(sub, required):
        sub.add_argument("--proyecto", required=required, help="ID del proyecto de Firebase")
        sub.add_argument("--base", required=required, help="ID de la base de Firestore (la de la app, no '(default)')")

    schema = commands.add_parser("esquema", help="resumen sin datos de personas, para compartir")
    connection(schema, required=False)
    schema.add_argument("--desde", help="carpeta ya exportada con 'datos'; no se conecta a Firestore")
    schema.add_argument("--salida", help="archivo .txt del resumen (por defecto, se muestra en pantalla)")
    schema.set_defaults(run=command_schema)

    data = commands.add_parser("datos", help="baja las colecciones completas a JSON (datos personales)")
    connection(data, required=True)
    data.add_argument("--salida", required=True, help="carpeta de destino, fuera de cualquier repositorio")
    data.add_argument("--colecciones", nargs="+", help="cuáles bajar (por defecto, las que usa el importador)")
    data.add_argument("--todas", action="store_true", help="bajar todas las colecciones (unas 23.000 lecturas)")
    data.add_argument("--rehacer", action="store_true", help="volver a leer las que ya están en la carpeta")
    data.set_defaults(run=command_data)

    args = parser.parse_args(argv)
    if args.orden == "esquema" and not args.desde and not (args.proyecto and args.base):
        parser.error("esquema necesita --desde, o --proyecto y --base")
    args.run(args)


if __name__ == "__main__":
    main()

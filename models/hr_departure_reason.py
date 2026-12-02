"""@file
Tipo de rotación de cada motivo de egreso.
"""
from odoo import api, fields, models

ROTATION_TYPES = [
    ("voluntary", "Voluntaria"),
    ("involuntary", "Involuntaria"),
    ("neutral", "Neutral"),
]

## Nombre que se le da a cada motivo que trae Odoo, y los nombres de origen que se reemplazan (el original
## en inglés y sus traducciones: "Retirado" no se reconoce como jubilación).
CORE_REASON_NAMES = {
    "hr.departure_fired": ("Despido", {"Fired", "Despedido"}),
    "hr.departure_resigned": ("Renuncia", {"Resigned", "Renunció", "Renunciado"}),
    "hr.departure_retired": ("Jubilación", {"Retired", "Retirado", "Jubilado"}),
}


class HrDepartureReason(models.Model):
    """Motivo de egreso con su tipo de rotación, que es el que usan los indicadores."""

    _inherit = "hr.departure.reason"

    rotation_type = fields.Selection(
        ROTATION_TYPES, string="Tipo de rotación", required=True, default="neutral",
        help="Voluntaria: la persona decide irse (renuncia, abandono).\n"
        "Involuntaria: decide la empresa (despido).\n"
        "Neutral: no cuenta para ninguna de las dos (jubilación, fin de contrato, mutuo acuerdo).",
    )

    @api.model
    def _rename_core_reasons(self):
        """Pone en castellano los tres motivos que trae Odoo, en cada idioma español instalado.

        Corre en cada actualización, porque actualizar `hr` vuelve a cargar su traducción. Sólo pisa los
        nombres de origen: si RR. HH. renombró el motivo, queda como lo dejó.
        """
        langs = [code for code, _name in self.env["res.lang"].get_installed() if code.startswith("es")]
        for xmlid, (name, originals) in CORE_REASON_NAMES.items():
            reason = self.env.ref(xmlid, raise_if_not_found=False)
            if not reason:
                continue
            for lang in langs:
                localized = reason.with_context(lang=lang)
                if localized.name in originals:
                    localized.name = name

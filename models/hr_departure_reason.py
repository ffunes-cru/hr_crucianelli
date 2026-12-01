"""@file
Tipo de rotación de cada motivo de egreso.
"""
from odoo import fields, models

ROTATION_TYPES = [
    ("voluntary", "Voluntaria"),
    ("involuntary", "Involuntaria"),
    ("neutral", "Neutral"),
]


class HrDepartureReason(models.Model):
    """Motivo de egreso con su tipo de rotación, que es el que usan los indicadores."""

    _inherit = "hr.departure.reason"

    rotation_type = fields.Selection(
        ROTATION_TYPES, string="Tipo de rotación", required=True, default="neutral",
        help="Voluntaria: la persona decide irse (renuncia, abandono).\n"
        "Involuntaria: decide la empresa (despido).\n"
        "Neutral: no cuenta para ninguna de las dos (jubilación, fin de contrato, mutuo acuerdo).",
    )

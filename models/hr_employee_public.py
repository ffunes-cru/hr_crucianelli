"""@file
Perfil público del empleado (`hr.employee.public`): lo que ve de una persona quien no es de RR. HH.

Odoo sólo deja leer `hr.employee` a un usuario que no es de RR. HH. si todos los campos que se leen existen
también en el perfil público. El legajo y la marca Integra Dirección no tienen grupo, así que tienen que estar
acá: si faltan, cualquier lectura de una ficha por un Responsable de sector o un Coordinador de Capacitación
(por ejemplo, la lista de participantes de un curso) falla. El CUIL no está: es sólo de RR. HH.
"""
from odoo import fields, models


class HrEmployeePublic(models.Model):
    """Perfil público con legajo y marca Integra Dirección."""

    _inherit = "hr.employee.public"

    legajo = fields.Integer(string="N° de Legajo", readonly=True)
    integra_direccion = fields.Boolean(string="Integra Dirección", readonly=True)

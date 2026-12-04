"""@file
Sectores y puestos del grupo: un sector o un puesto nuevo nace sin empresa.

En el grupo los sectores no son de una empresa: un mismo sector junta gente de varias (así los usa la app de
Gestión de Personas, donde el sector no tiene empresa y la persona sí). Odoo ya lo permite: un sector sin
empresa se ve desde todas y acepta empleados de cualquiera. Lo único que se cambia es el valor por defecto,
que en Odoo es la empresa activa. Un sector propio de una empresa se sigue pudiendo cargar eligiéndola.

Los puestos siguen la misma regla: el puesto de un sector del grupo lo ocupa gente de varias empresas, y un
puesto con empresa solo se le puede asignar a gente de esa empresa.
"""
from odoo import fields, models


class HrDepartment(models.Model):
    """Sector (`hr.department`) sin empresa por defecto."""

    _inherit = "hr.department"

    company_id = fields.Many2one(
        default=False,
        help="Vacío: el sector es del grupo y puede tener gente de todas las empresas. Con una empresa, solo "
        "acepta empleados de esa empresa.",
    )


class HrJob(models.Model):
    """Puesto (`hr.job`) sin empresa por defecto."""

    _inherit = "hr.job"

    company_id = fields.Many2one(
        default=False,
        help="Vacío: el puesto es del grupo y lo puede ocupar gente de todas las empresas. Con una empresa, solo "
        "gente de esa empresa.",
    )

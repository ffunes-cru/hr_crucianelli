"""@file
Sectores autorizados de cada usuario, para el rol *Responsable de sector*.

En la app, un responsable o jefatura veía y editaba sólo los perfiles, evaluaciones y matrices de
los sectores que RR. HH. le habilitaba (colección `sector_access`). Acá es una lista de departamentos
en el usuario, que leen las reglas de registro (`user.hr_sector_ids`). Un sector habilitado incluye sus
subsectores (`child_of`).
"""
from odoo import fields, models


class ResUsers(models.Model):
    """Usuario con los sectores que puede gestionar como responsable de sector."""

    _inherit = "res.users"

    hr_sector_ids = fields.Many2many(
        "hr.department",
        "res_users_hr_sector_rel",
        "user_id",
        "department_id",
        string="Sectores autorizados",
        help="Sectores (y sus subsectores) que gestiona como responsable de sector. Sólo tiene efecto "
        "con el rol Responsable de sector.",
    )

    def _get_invalidation_fields(self):
        """Cambiar los sectores invalida el caché de reglas de registro, como cambiar de grupo.

        Sin esto, el dominio ya calculado (`ir.rule._compute_domain`, cacheado por usuario) seguiría
        dando acceso a un sector quitado hasta reiniciar el servidor.

        @return Campos de `res.users` que limpian los cachés del registro al escribirse.
        """
        return super()._get_invalidation_fields() | {"hr_sector_ids"}

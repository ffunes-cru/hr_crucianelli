"""@file
Asistente estándar de bajas: toda baja deja su egreso, y con fecha futura queda programada.
"""
from odoo import fields, models
from odoo.tools import html2plaintext


class HrDepartureWizard(models.TransientModel):
    """Baja de empleados con registro de egreso y posibilidad de programarla."""

    _inherit = "hr.departure.wizard"

    def action_register_departure(self):
        """Con fecha futura no archiva: programa la baja. Con fecha de hoy o pasada, da la baja como
        siempre y además deja el egreso efectivo."""
        if self.env.context.get("departure_registered"):
            return super().action_register_departure()
        Departure = self.env["hr.employee.departure"]
        vals = {
            "date": self.departure_date,
            "reason_id": self.departure_reason_id.id,
            "description": self._departure_plain_description(),
            "remove_user": self.remove_related_user,
        }
        # Sólo se programa lo que viene del botón Archivar con la persona todavía activa
        schedule = (
            self.departure_date > fields.Date.context_today(self)
            and self.env.context.get("employee_termination")
            and all(self.employee_ids.mapped("active"))
        )
        if schedule:
            Departure.create([dict(vals, employee_id=employee.id) for employee in self.employee_ids])
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Baja programada",
                    "message": f"La baja queda programada para el {self.departure_date:%d/%m/%Y}. "
                    "La persona sigue activa hasta ese día.",
                    "type": "success",
                    "next": {"type": "ir.actions.act_window_close"},
                },
            }
        employees = self.employee_ids
        result = super().action_register_departure()
        # Ya quedó dada de baja: el egreso se crea efectivo, sin volver a pasar por el asistente
        Departure.create(
            [dict(vals, employee_id=employee.id, state="done") for employee in employees])
        return result

    def _departure_plain_description(self):
        """@return La información adicional del asistente (HTML) como texto."""
        self.ensure_one()
        if not self.departure_description:
            return False
        return html2plaintext(self.departure_description).strip() or False

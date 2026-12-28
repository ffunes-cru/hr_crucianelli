from odoo import fields, models


class HrJob(models.Model):
    _inherit = "hr.job"

    def action_open_roster_occupants(self):
        """Muestra el personal activo con este puesto principal o secundario vigente."""
        self.ensure_one()
        self.check_access("read")
        today = fields.Date.context_today(self)
        assignments = self.env["hr.employee.job.assignment"].search([
            ("job_id", "=", self.id),
            ("date_start", "<=", today),
            "|", ("date_end", "=", False), ("date_end", ">=", today),
        ])
        action = self.env["ir.actions.act_window"]._for_xml_id("hr.open_view_employee_list_my")
        action.pop("path", None)
        action.update(
            name=self.env._("Personas asignadas"),
            domain=[
                ("active", "=", True),
                ("company_id", "in", self.env.companies.ids),
                "|", ("job_id", "=", self.id), ("id", "in", assignments.employee_id.ids),
            ],
        )
        return action

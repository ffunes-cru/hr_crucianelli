"""@file
Egresos: registro de cada baja, programada o efectiva.

Odoo archiva al empleado en el momento en que se registra la baja. Acá la baja puede cargarse con fecha
futura (*programada*): el empleado sigue activo hasta ese día, en que una tarea programada la hace
*efectiva* con el mismo asistente estándar de Odoo. Toda baja, programada o inmediata, deja un registro
con el sector y el puesto que la persona tenía, que es de donde salen los indicadores de rotación.
"""
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .hr_departure_reason import ROTATION_TYPES


class HrEmployeeDeparture(models.Model):
    """Una baja de un empleado."""

    _name = "hr.employee.departure"
    _description = "Egreso"
    _inherit = ["mail.thread"]
    _order = "date desc, id desc"

    employee_id = fields.Many2one(
        "hr.employee", string="Empleado", required=True, index=True, ondelete="cascade",
        context={"active_test": False}, tracking=True,
    )
    company_id = fields.Many2one(related="employee_id.company_id", store=True, index=True)
    legajo = fields.Integer(string="N° de Legajo", readonly=True, aggregator=None)
    department_id = fields.Many2one(
        "hr.department", string="Sector", readonly=True,
        help="Sector que tenía la persona cuando se cargó la baja.",
    )
    job_id = fields.Many2one(
        "hr.job", string="Puesto", readonly=True, help="Puesto que tenía la persona cuando se cargó la baja.")
    date = fields.Date(string="Fecha de egreso", required=True, tracking=True, index=True)
    reason_id = fields.Many2one(
        "hr.departure.reason", string="Motivo", required=True, tracking=True, ondelete="restrict")
    rotation_type = fields.Selection(
        ROTATION_TYPES, string="Tipo de rotación", required=True, tracking=True,
        compute="_compute_rotation_type", store=True, readonly=False, precompute=True,
        help="Sale del motivo; se puede corregir para un caso particular.",
    )
    description = fields.Text(string="Observaciones")
    remove_user = fields.Boolean(
        string="Desactivar el usuario",
        help="Al hacerse efectiva la baja, se archiva también el usuario de la persona (si no lo usa otro empleado).",
    )
    state = fields.Selection(
        [("scheduled", "Programada"), ("done", "Efectiva"), ("cancelled", "Anulada")],
        string="Estado", required=True, default="scheduled", tracking=True, index=True, copy=False,
    )

    _one_scheduled_per_employee = models.UniqueIndex(
        "(employee_id) WHERE state = 'scheduled'",
        "La persona ya tiene una baja programada. Reprogramala o anulala antes de cargar otra.",
    )

    @api.depends("employee_id", "date")
    def _compute_display_name(self):
        """Nombre: persona y fecha."""
        for departure in self:
            date = fields.Date.to_string(departure.date) if departure.date else ""
            departure.display_name = f"{departure.employee_id.name or ''} ({date})"

    @api.depends("reason_id")
    def _compute_rotation_type(self):
        """El tipo de rotación sale del motivo."""
        for departure in self:
            departure.rotation_type = departure.reason_id.rotation_type or "neutral"

    @api.constrains("date", "employee_id")
    def _check_date(self):
        """@throws ValidationError La fecha es anterior al ingreso de la persona."""
        for departure in self:
            start = departure.employee_id.sudo().contract_date_start
            if start and departure.date < start:
                raise ValidationError(
                    f"La fecha de egreso de {departure.employee_id.name} no puede ser anterior a su ingreso.")

    @api.model_create_multi
    def create(self, vals_list):
        """Guarda el legajo, sector y puesto del momento, y hace efectivas las bajas con fecha ya cumplida."""
        employees = self.env["hr.employee"].with_context(active_test=False).browse(
            [vals["employee_id"] for vals in vals_list if vals.get("employee_id")])
        by_id = {employee.id: employee for employee in employees}
        for vals in vals_list:
            employee = by_id.get(vals.get("employee_id"))
            if employee:
                vals.setdefault("legajo", employee.legajo)
                vals.setdefault("department_id", employee.department_id.id)
                vals.setdefault("job_id", employee.job_id.id)
        departures = super().create(vals_list)
        departures._apply_due()
        return departures

    def write(self, vals):
        """Sólo una baja programada cambia de fecha (reprogramar), de persona o de motivo de fondo.

        @throws UserError Se intenta cambiar la fecha o la persona de una baja efectiva o anulada.
        """
        if {"date", "employee_id"} & set(vals) and any(d.state != "scheduled" for d in self):
            raise UserError("Sólo se puede cambiar la fecha o la persona de una baja programada.")
        result = super().write(vals)
        if "date" in vals:
            self._apply_due()
        return result

    @api.ondelete(at_uninstall=False)
    def _unlink_except_done(self):
        """@throws UserError Se intenta borrar una baja efectiva: se anula, no se borra."""
        if any(departure.state == "done" for departure in self):
            raise UserError("Una baja efectiva no se borra: anulala para reincorporar a la persona.")

    # ------------------------------------------------------------------
    # Hacer efectiva
    # ------------------------------------------------------------------
    def _apply_due(self):
        """Hace efectivas las bajas programadas cuya fecha ya llegó."""
        today = fields.Date.context_today(self)
        self.filtered(lambda d: d.state == "scheduled" and d.date <= today)._make_effective()

    def _make_effective(self):
        """Archiva al empleado con el asistente estándar de bajas y marca el egreso como efectivo."""
        for departure in self:
            employee = departure.employee_id
            if employee.active:
                wizard = self.env["hr.departure.wizard"].with_context(
                    employee_termination=True, departure_registered=True, active_ids=employee.ids,
                ).create({
                    "employee_ids": [(6, 0, employee.ids)],
                    "departure_reason_id": departure.reason_id.id,
                    "departure_description": departure.description,
                    "departure_date": departure.date,
                    "remove_related_user": departure.remove_user,
                    "set_date_end": True,
                })
                wizard.action_register_departure()
            departure.state = "done"

    def action_make_effective(self):
        """Hace efectiva la baja hoy, sin esperar a su fecha.

        @throws UserError La baja no está programada.
        """
        for departure in self:
            if departure.state != "scheduled":
                raise UserError(f"La baja de {departure.employee_id.name} no está programada.")
        today = fields.Date.context_today(self)
        for departure in self:
            if departure.date > today:
                departure.date = today
        self.filtered(lambda d: d.state == "scheduled")._make_effective()

    def action_cancel(self):
        """Anula la baja. Si ya era efectiva, reincorpora a la persona: la desarchiva y le quita la fecha
        de fin de contrato que le había puesto la baja."""
        for departure in self:
            if departure.state == "done":
                employee = departure.employee_id
                version = employee.version_id
                if version.contract_date_end == departure.date:
                    version.contract_date_end = False
                if not employee.active:
                    employee.action_unarchive()
            departure.state = "cancelled"
        # A la base ya: el índice que impide dos bajas programadas mira el estado guardado
        self.flush_recordset(["state"])

    @api.model
    def _cron_apply_due(self):
        """Tarea diaria: hace efectivas las bajas programadas que llegaron a su fecha."""
        self.search([("state", "=", "scheduled"), ("date", "<=", fields.Date.context_today(self))])._make_effective()

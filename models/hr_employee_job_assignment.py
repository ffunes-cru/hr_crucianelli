"""@file
Puestos secundarios del empleado, con fechas.

El puesto principal es el estándar de Odoo (`job_id`, fechado en la versión del empleado). La app
permitía además asignar a una persona a otros puestos por un período (cubre una función en otro
sector, rota, etc.). Cada asignación guarda el sector del puesto, que es lo que usan las reglas de
acceso de los responsables de sector.
"""
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployeeJobAssignment(models.Model):
    """Asignación de un empleado a un puesto secundario entre dos fechas."""

    _name = "hr.employee.job.assignment"
    _description = "Puesto secundario del empleado"
    _order = "date_start desc, id desc"
    _check_company_auto = True

    employee_id = fields.Many2one(
        "hr.employee", string="Empleado", required=True, index=True, ondelete="cascade", check_company=True
    )
    company_id = fields.Many2one(related="employee_id.company_id", store=True, index=True)
    job_id = fields.Many2one("hr.job", string="Puesto", required=True, check_company=True)
    department_id = fields.Many2one(
        "hr.department",
        string="Sector",
        compute="_compute_department_id",
        store=True,
        precompute=True,  # obligatorio: se calcula antes del INSERT, si no viola el NOT NULL
        readonly=False,
        required=True,
        index=True,
        check_company=True,
        help="Sector del puesto. Se completa con el del puesto y se puede cambiar.",
    )
    date_start = fields.Date(string="Desde", required=True, default=fields.Date.context_today)
    date_end = fields.Date(string="Hasta", help="Vacío: vigente sin fecha de fin.")
    is_current = fields.Boolean(string="Vigente", compute="_compute_is_current")

    def write(self, vals):
        """Vuelve a verificar el acceso después de escribir si cambia el sector.

        Las reglas de registro se evalúan sobre los valores de antes: sin esta verificación, un
        responsable de sector podría pasar una asignación de su sector a otro (cambiando el sector o un
        puesto de otro sector). La app lo rechazaba igual (`canKeepSectorOnUpdate`).

        @param vals Valores a escribir.
        @return True.
        @throws AccessError El registro quedó en un sector al que el usuario no tiene acceso.
        """
        res = super().write(vals)
        if not self.env.su and {"department_id", "job_id", "employee_id"} & vals.keys():
            self.check_access("write")
        return res

    @api.depends("job_id")
    def _compute_department_id(self):
        """Toma el sector del puesto; si el puesto no tiene sector, deja el que había."""
        for assignment in self:
            if assignment.job_id.department_id:
                assignment.department_id = assignment.job_id.department_id

    @api.depends("date_start", "date_end")
    @api.depends_context("date")
    def _compute_is_current(self):
        """Vigente hoy: empezó y no terminó."""
        today = fields.Date.context_today(self)
        for assignment in self:
            assignment.is_current = assignment.date_start <= today and (
                not assignment.date_end or assignment.date_end >= today
            )

    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        """La fecha de fin no es anterior a la de inicio.

        @throws ValidationError Fin antes del inicio.
        """
        for assignment in self:
            if assignment.date_end and assignment.date_end < assignment.date_start:
                raise ValidationError("La fecha de fin del puesto secundario es anterior a la de inicio.")

    @api.constrains("employee_id", "job_id", "date_start", "date_end")
    def _check_overlap(self):
        """El mismo empleado no tiene dos asignaciones al mismo puesto que se superpongan.

        Busca con `sudo()` porque un responsable de sector no ve las asignaciones de otros sectores y
        la superposición tiene que detectarse igual. Sólo cuenta registros; no devuelve datos.

        @throws ValidationError Períodos superpuestos para el mismo puesto.
        """
        for assignment in self:
            domain = [
                ("id", "!=", assignment.id),
                ("employee_id", "=", assignment.employee_id.id),
                ("job_id", "=", assignment.job_id.id),
                "|", ("date_end", "=", False), ("date_end", ">=", assignment.date_start),
            ]
            if assignment.date_end:
                domain.append(("date_start", "<=", assignment.date_end))
            if self.sudo().search_count(domain, limit=1):
                raise ValidationError(
                    f"'{assignment.employee_id.name}' ya tiene asignado el puesto "
                    f"'{assignment.job_id.name}' en un período que se superpone."
                )

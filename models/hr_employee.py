"""@file
Empleado en el padrón del grupo: legajo y CUIL, y sectores.

Legajo y CUIL los carga RR. HH. una sola vez y los leen los demás módulos (la liquidación de
`payroll_arg` incluida). Cada una de las cinco empresas numera sus legajos por su cuenta, así que el
legajo se repite entre empresas y es único sólo dentro de cada una. El CUIL tampoco es único global:
la misma persona puede trabajar en dos empresas del grupo.

El sector principal es el departamento estándar de Odoo (`department_id`, fechado en la versión). La
app permitía además sectores adicionales (una persona que reparte su trabajo entre dos sectores) y
marcar a quien integra Dirección.
"""
from odoo import api, fields, models
from odoo.exceptions import ValidationError

# Externos (agencia, contratistas y pasantes): no son de la nómina, no cuentan en la dotación ni en la rotación
EXTERNAL_EMPLOYEE_TYPES = ("trainee", "contractor", "freelance")
CUIL_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def normalize_cuit_cuil(value):
    """Saca guiones, puntos y espacios de un CUIT / CUIL.

    @param value CUIT o CUIL tal como se tipeó o vino en una importación.
    @return Sólo los caracteres significativos, o el mismo valor si está vacío.
    """
    if not value:
        return value
    return "".join(char for char in value if char not in "-. ")


def validate_cuit_cuil(value):
    """Valida el dígito verificador de un CUIT / CUIL (módulo 11, pesos 5-4-3-2-7-6-5-4-3-2).

    Si el resto da 10 el dígito es 9: es lo que ARCA asigna en los CUIL de prefijo 23 / 24 / 33.

    @param value CUIT o CUIL, con o sin guiones. Vacío se considera válido (campo opcional).
    @return True si es válido.
    """
    if not value:
        return True
    cuit = normalize_cuit_cuil(value)
    if len(cuit) != 11 or not cuit.isdigit():
        return False
    verifier = 11 - sum(int(cuit[i]) * CUIL_WEIGHTS[i] for i in range(10)) % 11
    if verifier == 11:
        verifier = 0
    elif verifier == 10:
        verifier = 9
    return int(cuit[10]) == verifier


class HrEmployee(models.Model):
    """Empleado con legajo y CUIL únicos dentro de su empresa."""

    _inherit = "hr.employee"

    legajo = fields.Integer(
        string="N° de Legajo",
        index=True,
        copy=False,
        tracking=True,
        help="Número de legajo del trabajador. Único dentro de la empresa; otra empresa del grupo "
        "puede usar el mismo número.",
    )
    cuil = fields.Char(
        string="CUIL",
        size=11,
        index=True,
        copy=False,
        tracking=True,
        groups="hr.group_hr_user",
        help="11 dígitos sin guiones. Único dentro de la empresa.",
    )
    roster_status = fields.Selection(
        [("active", "Activo"), ("inactive", "Inactivo")],
        string="Estado", compute="_compute_roster_status", groups="hr.group_hr_user",
    )

    @api.depends("active")
    def _compute_roster_status(self):
        """Muestra en la nómina el estado de archivo de la ficha."""
        for employee in self:
            employee.roster_status = "active" if employee.active else "inactive"

    additional_department_ids = fields.Many2many(
        "hr.department",
        "hr_employee_additional_department_rel",
        "employee_id",
        "department_id",
        string="Sectores adicionales",
        check_company=True,
        help="Otros sectores en los que trabaja, además del principal: del grupo o de su empresa. Cuentan para "
        "el acceso de los responsables de sector y para las matrices de esos sectores.",
    )
    integra_direccion = fields.Boolean(
        string="Integra Dirección",
        tracking=True,
        help="Forma parte de la Dirección de la empresa.",
    )
    job_assignment_ids = fields.One2many(
        "hr.employee.job.assignment",
        "employee_id",
        string="Puestos secundarios (historial)",
        groups="hr.group_hr_user",
    )
    departure_ids = fields.One2many(
        "hr.employee.departure", "employee_id", string="Egresos", groups="hr.group_hr_user")
    scheduled_departure_date = fields.Date(
        string="Baja programada", compute="_compute_scheduled_departure_date", store=True,
        groups="hr.group_hr_user", help="Fecha en que se hace efectiva la baja ya cargada.",
    )
    secondary_job_ids = fields.Many2many(
        "hr.job",
        string="Puestos secundarios",
        compute="_compute_secondary_job_ids",
        groups="hr.group_hr_user",
        help="Puestos secundarios vigentes hoy.",
    )

    # Un entero vacío se guarda como 0, no como NULL: por eso el legajo se filtra con `<> 0`.
    # Los empleados archivados (egresados) no cuentan, para poder reingresar con el mismo legajo.
    _legajo_company_uniq = models.UniqueIndex(
        "(company_id, legajo) WHERE active AND legajo <> 0",
        "Ya hay un empleado activo con ese legajo en la empresa.",
    )
    _cuil_company_uniq = models.UniqueIndex(
        "(company_id, cuil) WHERE active AND cuil IS NOT NULL AND cuil <> ''",
        "Ya hay un empleado activo con ese CUIL en la empresa.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Guarda el CUIL sin guiones, como lo piden el F.931 y el LSD."""
        for vals in vals_list:
            if vals.get("cuil"):
                vals["cuil"] = normalize_cuit_cuil(vals["cuil"])
        return super().create(vals_list)

    def write(self, vals):
        """Guarda el CUIL sin guiones, como lo piden el F.931 y el LSD."""
        if vals.get("cuil"):
            vals = dict(vals, cuil=normalize_cuit_cuil(vals["cuil"]))
        return super().write(vals)

    @api.constrains("legajo")
    def _check_legajo(self):
        """El legajo no puede ser negativo.

        @throws ValidationError Legajo menor que cero.
        """
        for employee in self:
            if employee.legajo < 0:
                raise ValidationError(f"El legajo de '{employee.name}' no puede ser negativo.")

    @api.depends("job_assignment_ids.date_start", "job_assignment_ids.date_end", "job_assignment_ids.job_id")
    @api.depends_context("date")
    def _compute_secondary_job_ids(self):
        """Puestos de las asignaciones secundarias vigentes hoy."""
        for employee in self:
            employee.secondary_job_ids = employee.job_assignment_ids.filtered("is_current").job_id

    @api.depends("departure_ids.state", "departure_ids.date")
    def _compute_scheduled_departure_date(self):
        """Fecha de la baja programada, si hay una."""
        for employee in self:
            scheduled = employee.departure_ids.filtered(lambda d: d.state == "scheduled")
            employee.scheduled_departure_date = scheduled[:1].date

    def action_open_departures(self):
        """Abre los egresos de la persona."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("hr_crucianelli.hr_employee_departure_action")
        action["domain"] = [("employee_id", "=", self.id)]
        action["context"] = {"default_employee_id": self.id}
        return action

    def action_edit_roster(self):
        """Abre los datos de la nómina en un formulario corto."""
        self.ensure_one()
        self.check_access("write")
        action = self.env["ir.actions.act_window"]._for_xml_id("hr_crucianelli.hr_employee_roster_create")
        action.update(name=self.env._("Editar ficha"), res_id=self.id)
        return action

    def action_edit_roster_jobs(self):
        """Abre las asignaciones de puesto de la persona."""
        action = self.action_edit_roster()
        action.update(name=self.env._("Puestos"), context={"roster_jobs_only": True})
        return action

    def action_register_roster_departure(self):
        """Preselecciona la persona sin archivar la ficha al abrir el formulario."""
        self.ensure_one()
        self.check_access("write")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Registrar baja"),
            "res_model": "hr.employee.departure",
            "views": [(self.env.ref("hr_crucianelli.hr_employee_departure_view_form").id, "form")],
            "target": "new",
            "context": {"default_employee_id": self.id},
        }

    @api.constrains("additional_department_ids", "company_id")
    def _check_additional_departments_company(self):
        """Los sectores adicionales son del grupo (sin empresa) o de la empresa del empleado.

        `hr.employee` no tiene `_check_company_auto`, así que `check_company=True` sólo filtra el
        selector; esta restricción lo hace valer al guardar.

        @throws UserError Un sector adicional es propio de otra empresa.
        """
        self._check_company(["additional_department_ids"])

    @api.constrains("cuil")
    def _check_cuil(self):
        """El CUIL debe tener dígito verificador válido (lo exigen el F.931 y el LSD).

        @throws ValidationError CUIL inválido.
        """
        for employee in self:
            if employee.cuil and not validate_cuit_cuil(employee.cuil):
                raise ValidationError(f"El CUIL '{employee.cuil}' de '{employee.name}' no es válido.")

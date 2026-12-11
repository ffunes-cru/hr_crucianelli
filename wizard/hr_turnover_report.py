"""@file
Indicador de rotación de un período.

Tasa = egresos efectivos del período / dotación promedio × 100, con dotación promedio = (dotación al
inicio + dotación al final) / 2. Es la misma fórmula que usaba la app de Gestión de Personas, pero con la
dotación real de cada fecha en lugar de una estimación.
"""
from datetime import timedelta

from odoo import api, fields, models

from ..models.hr_employee import EXTERNAL_EMPLOYEE_TYPES


class HrTurnoverReport(models.TransientModel):
    """Rotación total, voluntaria e involuntaria de un período."""

    _name = "hr.turnover.report"
    _description = "Indicador de rotación"

    date_from = fields.Date(
        string="Desde", required=True, default=lambda self: fields.Date.context_today(self).replace(month=1, day=1))
    date_to = fields.Date(string="Hasta", required=True, default=fields.Date.context_today)
    company_ids = fields.Many2many(
        "res.company", string="Empresas", required=True, default=lambda self: self.env.companies)
    department_id = fields.Many2one("hr.department", string="Sector", help="Vacío: todos. Incluye sus subsectores.")

    headcount_start = fields.Integer(string="Dotación al inicio", compute="_compute_turnover")
    headcount_end = fields.Integer(string="Dotación al final", compute="_compute_turnover")
    headcount_average = fields.Float(string="Dotación promedio", compute="_compute_turnover", digits=(16, 1))
    departures = fields.Integer(string="Egresos efectivos", compute="_compute_turnover")
    departures_voluntary = fields.Integer(string="Voluntarios", compute="_compute_turnover")
    departures_involuntary = fields.Integer(string="Involuntarios", compute="_compute_turnover")
    departures_neutral = fields.Integer(string="Neutrales", compute="_compute_turnover")
    rate = fields.Float(string="Rotación total (%)", compute="_compute_turnover", digits=(16, 1))
    rate_voluntary = fields.Float(string="Rotación voluntaria (%)", compute="_compute_turnover", digits=(16, 1))
    rate_involuntary = fields.Float(string="Rotación involuntaria (%)", compute="_compute_turnover", digits=(16, 1))

    def _departure_domain(self):
        """@return Dominio de los egresos efectivos del período y el alcance elegidos, sin los de externos."""
        self.ensure_one()
        domain = [
            ("state", "=", "done"), ("date", ">=", self.date_from), ("date", "<=", self.date_to),
            ("company_id", "in", self.company_ids.ids),
            ("employee_id.employee_type", "not in", EXTERNAL_EMPLOYEE_TYPES),
        ]
        if self.department_id:
            domain.append(("department_id", "child_of", self.department_id.id))
        return domain

    def _headcount(self, date):
        """Personas en la dotación al terminar el día `date`. Los externos no cuentan.

        Cuenta a quien ingresó hasta ese día y no tiene un egreso efectivo hasta ese día. Sin fecha de
        ingreso cargada se toma la de alta de la ficha.

        @param date Fecha de corte.
        @return Cantidad de personas.
        """
        self.ensure_one()
        domain = [("company_id", "in", self.company_ids.ids), ("employee_type", "not in", EXTERNAL_EMPLOYEE_TYPES)]
        if self.department_id:
            domain.append(("department_id", "child_of", self.department_id.id))
        employees = self.env["hr.employee"].sudo().with_context(active_test=False).search(domain)
        gone = dict(self.env["hr.employee.departure"].sudo()._read_group(
            [("state", "=", "done"), ("employee_id", "in", employees.ids), ("date", "<=", date)],
            ["employee_id"], ["date:max"]))
        count = 0
        for employee in employees:
            start = employee.contract_date_start or employee.create_date.date()
            if start > date or employee in gone:
                continue
            # Archivada sin egreso registrado (ficha vieja): cuenta hasta su fecha de baja, si la tiene
            if not employee.active and (not employee.departure_date or employee.departure_date <= date):
                continue
            count += 1
        return count

    @api.depends("date_from", "date_to", "company_ids", "department_id")
    def _compute_turnover(self):
        """Dotaciones, egresos por tipo y tasas del período."""
        Departure = self.env["hr.employee.departure"].sudo()
        for report in self:
            values = dict.fromkeys((
                "headcount_start", "headcount_end", "headcount_average", "departures", "departures_voluntary",
                "departures_involuntary", "departures_neutral", "rate", "rate_voluntary", "rate_involuntary"), 0)
            if report.date_from and report.date_to and report.date_from <= report.date_to and report.company_ids:
                by_type = dict(Departure._read_group(report._departure_domain(), ["rotation_type"], ["__count"]))
                # La dotación al inicio es la del cierre del día anterior al período
                start = report._headcount(report.date_from - timedelta(days=1))
                end = report._headcount(report.date_to)
                average = (start + end) / 2
                total = sum(by_type.values())
                values.update(
                    headcount_start=start, headcount_end=end, headcount_average=average, departures=total,
                    departures_voluntary=by_type.get("voluntary", 0),
                    departures_involuntary=by_type.get("involuntary", 0),
                    departures_neutral=by_type.get("neutral", 0),
                )
                if average:
                    values.update(
                        rate=total / average * 100,
                        rate_voluntary=values["departures_voluntary"] / average * 100,
                        rate_involuntary=values["departures_involuntary"] / average * 100,
                    )
            report.update(values)

    def action_view_departures(self):
        """Abre los egresos que cuenta el indicador."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("hr_crucianelli.hr_employee_departure_action")
        action["domain"] = self._departure_domain()
        action["context"] = {}
        return action

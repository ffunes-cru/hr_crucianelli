"""@file
Tests de egresos: baja programada, efectiva y anulada, registro desde el asistente estándar y rotación.
"""
from datetime import date, timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestDeparture(TransactionCase):
    """Ciclo de vida de una baja y sus indicadores."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env.user)
        cls.company = cls.env["res.company"].create({"name": "Empresa Rotación"})
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.sector = cls.env["hr.department"].create({"name": "Soldadura", "company_id": cls.company.id})
        cls.job = cls.env["hr.job"].create({"name": "Soldador", "company_id": cls.company.id})
        cls.Departure = cls.env["hr.employee.departure"]
        cls.resigned = cls.env.ref("hr.departure_resigned")
        cls.fired = cls.env.ref("hr.departure_fired")
        cls.retired = cls.env.ref("hr.departure_retired")
        cls.employees = cls.env["hr.employee"].create([
            {"name": f"Persona {i}", "legajo": 500 + i, "company_id": cls.company.id,
             "department_id": cls.sector.id, "job_id": cls.job.id,
             "contract_date_start": date(cls.today.year - 2, 1, 1)}
            for i in range(10)
        ])
        cls.employee = cls.employees[0]

    def _departure(self, employee, when, reason=None, **vals):
        return self.Departure.create({
            "employee_id": employee.id, "date": when, "reason_id": (reason or self.resigned).id, **vals})

    def _wizard(self, employee, when, reason=None):
        return self.env["hr.departure.wizard"].with_context(
            employee_termination=True, active_ids=employee.ids,
        ).create({
            "employee_ids": [(6, 0, employee.ids)], "departure_date": when,
            "departure_reason_id": (reason or self.resigned).id, "set_date_end": True,
        })

    def test_tipo_de_rotacion_de_los_motivos(self):
        self.assertEqual(self.resigned.rotation_type, "voluntary")
        self.assertEqual(self.fired.rotation_type, "involuntary")
        self.assertEqual(self.retired.rotation_type, "neutral")
        self.assertEqual(self.env.ref("hr_crucianelli.departure_job_abandonment").rotation_type, "voluntary")

    def test_motivos_de_odoo_en_castellano(self):
        self.env["res.lang"]._activate_lang("es_AR")
        retired = self.retired.with_context(lang="es_AR")
        retired.name = "Retirado"
        self.env["hr.departure.reason"]._rename_core_reasons()
        self.assertEqual(retired.name, "Jubilación")
        # Un nombre que puso RR. HH. no se pisa.
        retired.name = "Jubilación ordinaria"
        self.env["hr.departure.reason"]._rename_core_reasons()
        self.assertEqual(retired.name, "Jubilación ordinaria")

    def test_baja_programada_no_archiva(self):
        future = self.today + timedelta(days=10)
        departure = self._departure(self.employee, future)
        self.assertEqual(departure.state, "scheduled")
        self.assertTrue(self.employee.active)
        self.assertEqual(self.employee.scheduled_departure_date, future)
        self.assertEqual((departure.legajo, departure.department_id, departure.job_id), (500, self.sector, self.job))
        self.assertEqual(departure.rotation_type, "voluntary")

    def test_una_sola_baja_programada(self):
        self._departure(self.employee, self.today + timedelta(days=10))
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            self._departure(self.employee, self.today + timedelta(days=20))

    def test_el_cron_la_hace_efectiva(self):
        future = self.today + timedelta(days=3)
        departure = self._departure(self.employee, future, reason=self.fired)
        self.Departure._cron_apply_due()
        self.assertEqual(departure.state, "scheduled")
        # Llega el día: la fecha se adelanta sin pasar por write (que la haría efectiva en el acto)
        self.env.cr.execute("UPDATE hr_employee_departure SET date = %s WHERE id = %s", (self.today, departure.id))
        departure.invalidate_recordset()
        self.Departure._cron_apply_due()
        self.assertEqual(departure.state, "done")
        self.assertFalse(self.employee.active)
        self.assertEqual(self.employee.departure_reason_id, self.fired)
        self.assertEqual(self.employee.departure_date, self.today)
        self.assertEqual(self.employee.version_id.contract_date_end, self.today)
        self.assertFalse(self.employee.scheduled_departure_date)

    def test_baja_con_fecha_de_hoy_es_efectiva(self):
        departure = self._departure(self.employee, self.today)
        self.assertEqual(departure.state, "done")
        self.assertFalse(self.employee.active)

    def test_reprogramar(self):
        departure = self._departure(self.employee, self.today + timedelta(days=10))
        departure.date = self.today + timedelta(days=30)
        self.assertEqual(self.employee.scheduled_departure_date, self.today + timedelta(days=30))
        departure.action_make_effective()
        self.assertEqual((departure.state, departure.date), ("done", self.today))
        with self.assertRaises(UserError):
            departure.date = self.today + timedelta(days=5)

    def test_anular_programada(self):
        departure = self._departure(self.employee, self.today + timedelta(days=10))
        departure.action_cancel()
        self.assertEqual(departure.state, "cancelled")
        self.assertTrue(self.employee.active)
        self.assertFalse(self.employee.scheduled_departure_date)
        # Anulada la anterior, se puede programar otra
        self._departure(self.employee, self.today + timedelta(days=20))

    def test_anular_efectiva_reincorpora(self):
        departure = self._departure(self.employee, self.today)
        departure.action_cancel()
        self.assertEqual(departure.state, "cancelled")
        self.assertTrue(self.employee.active)
        self.assertFalse(self.employee.departure_date)
        self.assertFalse(self.employee.version_id.contract_date_end)

    def test_no_se_borra_una_efectiva(self):
        departure = self._departure(self.employee, self.today)
        with self.assertRaises(UserError):
            departure.unlink()

    def test_fecha_anterior_al_ingreso(self):
        with self.assertRaises(ValidationError):
            self._departure(self.employee, date(self.today.year - 3, 1, 1))

    def test_asistente_con_fecha_futura_programa(self):
        future = self.today + timedelta(days=15)
        self._wizard(self.employee, future).action_register_departure()
        departure = self.Departure.search([("employee_id", "=", self.employee.id)])
        self.assertEqual((departure.state, departure.date), ("scheduled", future))
        self.assertTrue(self.employee.active)

    def test_asistente_con_fecha_de_hoy_deja_el_egreso(self):
        self._wizard(self.employee, self.today, reason=self.fired).action_register_departure()
        self.assertFalse(self.employee.active)
        departure = self.Departure.search([("employee_id", "=", self.employee.id)])
        self.assertEqual(len(departure), 1)
        self.assertEqual((departure.state, departure.rotation_type), ("done", "involuntary"))

    def test_indicador_de_rotacion(self):
        year_start = self.today.replace(month=1, day=1)
        # 10 personas al inicio; se van 2 (una renuncia y un despido) y una jubilación queda programada
        self._departure(self.employees[1], self.today, reason=self.resigned)
        self._departure(self.employees[2], self.today, reason=self.fired)
        self._departure(self.employees[3], self.today + timedelta(days=40), reason=self.retired)
        report = self.env["hr.turnover.report"].create({
            "date_from": year_start, "date_to": self.today, "company_ids": [(6, 0, self.company.ids)]})
        self.assertEqual((report.headcount_start, report.headcount_end), (10, 8))
        self.assertEqual(report.headcount_average, 9)
        self.assertEqual(report.opening_departure_rate, 20)
        self.assertEqual(
            (report.departures, report.departures_voluntary, report.departures_involuntary), (2, 1, 1))
        self.assertAlmostEqual(report.rate, 2 / 9 * 100, places=1)
        self.assertAlmostEqual(report.rate_voluntary, 1 / 9 * 100, places=1)
        self.assertEqual(self.Departure.search_count(report._departure_domain()), 2)

    def test_egresos_sobre_dotacion_inicial_no_resta_las_altas(self):
        report = self.env["hr.turnover.report"].create({
            "date_from": self.today.replace(month=1, day=1),
            "date_to": self.today,
            "company_ids": [(6, 0, self.company.ids)],
        })
        self._departure(self.employees[1], self.today)
        Employee = self.env["hr.employee"]
        Employee.create({
            "name": "Alta de prueba", "company_id": self.company.id, "department_id": self.sector.id,
            "contract_date_start": self.today,
        })
        self.assertEqual((report.headcount_start, report.headcount_end, report.opening_departure_rate), (10, 10, 10))
        self.assertEqual(report.rate, 10)

        Employee.create({
            "name": "Otra alta de prueba", "company_id": self.company.id, "department_id": self.sector.id,
            "contract_date_start": self.today,
        })
        report.invalidate_recordset(["headcount_end", "opening_departure_rate"])
        self.assertEqual((report.headcount_end, report.opening_departure_rate), (11, 10))

    def test_cierre_confirmado_aplica_solo_a_empresa_y_periodo(self):
        year_start = self.today.replace(month=1, day=1)
        key = f"{self.company.id}:{year_start}:{self.today}"
        self.env["ir.config_parameter"].sudo().set_param(
            "hr_crucianelli.opening_departures_reference", '{"%s":{"initial":40,"departures":3}}' % key)
        report = self.env["hr.turnover.report"].with_company(self.company).create({
            "date_from": year_start, "date_to": self.today, "company_ids": [(6, 0, self.company.ids)],
        })
        self.assertEqual((report.opening_departure_headcount, report.opening_departure_total, report.opening_departure_rate),
                         (40, 3, 7.5))
        self.assertEqual((report.headcount_start, report.departures, report.rate), (10, 0, 0))
        report.department_id = self.sector
        self.assertFalse(report.opening_departure_reference)

    def test_los_externos_no_cuentan_en_la_rotacion(self):
        year_start = self.today.replace(month=1, day=1)
        external = self.env["hr.employee"].create({
            "name": "Persona de agencia", "company_id": self.company.id, "department_id": self.sector.id,
            "employee_type": "contractor", "contract_date_start": date(self.today.year - 2, 1, 1)})
        self._departure(external, self.today)
        self._departure(self.employees[1], self.today)
        report = self.env["hr.turnover.report"].create({
            "date_from": year_start, "date_to": self.today, "company_ids": [(6, 0, self.company.ids)]})
        self.assertEqual((report.headcount_start, report.headcount_end, report.departures), (10, 9, 1))
        self.assertNotIn(external, self.Departure.search(report._departure_domain()).employee_id)

    def test_rotacion_sin_dotacion(self):
        report = self.env["hr.turnover.report"].create({
            "date_from": date(1990, 1, 1), "date_to": date(1990, 12, 31),
            "company_ids": [(6, 0, self.company.ids)]})
        self.assertEqual((report.headcount_average, report.rate), (0, 0))
        self.assertEqual((report.opening_departure_headcount, report.opening_departure_rate), (0, 0))

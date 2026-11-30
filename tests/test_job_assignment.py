"""@file
Tests de los puestos secundarios con fechas: sector del puesto, vigencia y superposición.
"""
from datetime import date, timedelta

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestJobAssignment(TransactionCase):
    """Asignación de un empleado a puestos secundarios por un período."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calidad = cls.env["hr.department"].create({"name": "Calidad"})
        cls.inspector = cls.env["hr.job"].create({"name": "Inspector", "department_id": cls.calidad.id})
        cls.sin_sector = cls.env["hr.job"].create({"name": "Brigadista"})
        cls.employee = cls.env["hr.employee"].create({"name": "Uno"})
        cls.Assignment = cls.env["hr.employee.job.assignment"]
        cls.today = date.today()

    def _assign(self, job, start, end=False, **vals):
        return self.Assignment.create({
            "employee_id": self.employee.id, "job_id": job.id, "date_start": start, "date_end": end, **vals})

    def test_sector_del_puesto(self):
        assignment = self._assign(self.inspector, self.today)
        self.assertEqual(assignment.department_id, self.calidad)

    def test_puesto_sin_sector_pide_sector(self):
        assignment = self._assign(self.sin_sector, self.today, department_id=self.calidad.id)
        self.assertEqual(assignment.department_id, self.calidad)

    def test_vigencia(self):
        pasado = self._assign(self.sin_sector, self.today - timedelta(days=60), self.today - timedelta(days=30),
                              department_id=self.calidad.id)
        vigente = self._assign(self.inspector, self.today - timedelta(days=10))
        self.assertFalse(pasado.is_current)
        self.assertTrue(vigente.is_current)
        self.assertEqual(self.employee.secondary_job_ids, self.inspector)

    def test_fin_antes_del_inicio(self):
        with self.assertRaises(ValidationError):
            self._assign(self.inspector, self.today, self.today - timedelta(days=1))

    def test_superposicion_mismo_puesto(self):
        self._assign(self.inspector, self.today - timedelta(days=30))
        with self.assertRaises(ValidationError):
            self._assign(self.inspector, self.today)

    def test_mismo_puesto_en_periodos_separados(self):
        self._assign(self.inspector, self.today - timedelta(days=60), self.today - timedelta(days=31))
        self._assign(self.inspector, self.today - timedelta(days=30))

    def test_puesto_de_otra_empresa(self):
        otra = self.env["res.company"].create({"name": "Empresa B"})
        puesto_b = self.env["hr.job"].create({"name": "Vendedor B", "company_id": otra.id})
        with self.assertRaises(UserError):
            self._assign(puesto_b, self.today, department_id=self.calidad.id)

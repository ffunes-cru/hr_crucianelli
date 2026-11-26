"""@file
Tests del legajo y el CUIL: unicidad por empresa, empleados sin legajo, reingresos y validación.
"""
from psycopg2.errors import UniqueViolation

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from ..models.hr_employee import validate_cuit_cuil

# CUIL de prueba con dígito verificador válido (no corresponden a personas reales).
CUIL_A = "20123456786"
CUIL_B = "27123456780"


@tagged("post_install", "-at_install")
class TestHrEmployeeLegajo(TransactionCase):
    """Legajo y CUIL únicos dentro de cada empresa del grupo."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "Empresa B"})
        cls.Employee = cls.env["hr.employee"]

    def _employee(self, name, company=None, **vals):
        return self.Employee.create({"name": name, "company_id": (company or self.company_a).id, **vals})

    def test_legajo_repetido_misma_empresa(self):
        self._employee("Uno", legajo=100)
        with mute_logger("odoo.sql_db"), self.assertRaises(UniqueViolation), self.cr.savepoint():
            self._employee("Dos", legajo=100)

    def test_legajo_repetido_otra_empresa(self):
        self._employee("Uno", legajo=100)
        other = self._employee("Dos", company=self.company_b, legajo=100)
        self.assertEqual(other.legajo, 100)

    def test_varios_sin_legajo(self):
        """Un entero vacío se guarda como 0: varios empleados sin legajo no chocan."""
        self._employee("Uno")
        self._employee("Dos", legajo=0)
        self._employee("Tres")

    def test_reingreso_con_mismo_legajo(self):
        """El egresado archivado no bloquea su legajo para un alta nueva."""
        self._employee("Uno", legajo=100).action_archive()
        self._employee("Uno reingreso", legajo=100)

    def test_legajo_negativo(self):
        with self.assertRaises(ValidationError):
            self._employee("Uno", legajo=-1)

    def test_cuil_repetido_misma_empresa(self):
        self._employee("Uno", cuil=CUIL_A)
        with mute_logger("odoo.sql_db"), self.assertRaises(UniqueViolation), self.cr.savepoint():
            self._employee("Dos", cuil=CUIL_A)

    def test_cuil_repetido_otra_empresa(self):
        """La misma persona puede trabajar en dos empresas del grupo."""
        self._employee("Uno", cuil=CUIL_A)
        self._employee("Uno", company=self.company_b, cuil=CUIL_A)

    def test_cuil_con_guiones_se_normaliza(self):
        employee = self._employee("Uno", cuil="27-12345678-0")
        self.assertEqual(employee.cuil, CUIL_B)
        employee.write({"cuil": "20-12345678-6"})
        self.assertEqual(employee.cuil, CUIL_A)

    def test_cuil_invalido(self):
        with self.assertRaises(ValidationError):
            self._employee("Uno", cuil="20123456789")

    def test_validate_cuit_cuil(self):
        self.assertTrue(validate_cuit_cuil(False))
        self.assertTrue(validate_cuit_cuil(CUIL_A))
        self.assertTrue(validate_cuit_cuil("20-12345678-6"))
        self.assertFalse(validate_cuit_cuil("2012345678"))
        self.assertFalse(validate_cuit_cuil("2012345678A"))

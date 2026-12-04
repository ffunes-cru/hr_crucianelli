"""@file
Tests del padrón: legajo y CUIL (unicidad por empresa, empleados sin legajo, reingresos, validación)
y sectores adicionales.
"""
from psycopg2.errors import UniqueViolation

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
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

    def test_usuario_que_no_es_de_rrhh_lee_la_ficha_publica(self):
        """El legajo está en el perfil público: sin eso, recorrer empleados fallaba para quien no es de RR. HH."""
        empleados = self._employee("Uno", legajo=11) | self._employee("Dos", legajo=12)
        interno = new_test_user(self.env, login="interno_sin_rrhh", groups="base.group_user")
        vistos = self.Employee.with_user(interno).browse(empleados.ids)
        self.assertEqual([(e.name, e.legajo) for e in vistos.filtered("active")], [("Uno", 11), ("Dos", 12)])
        with self.assertRaises(AccessError):
            vistos.read(["cuil"])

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


@tagged("post_install", "-at_install")
class TestHrEmployeeSectores(TransactionCase):
    """Sector principal (departamento estándar) y sectores adicionales."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Department = cls.env["hr.department"]
        cls.produccion = Department.create({"name": "Producción"})
        cls.calidad = Department.create({"name": "Calidad"})
        cls.otra_empresa = cls.env["res.company"].create({"name": "Empresa B"})
        cls.sector_otra_empresa = Department.create({"name": "Ventas B", "company_id": cls.otra_empresa.id})
        cls.employee = cls.env["hr.employee"].create({"name": "Uno", "department_id": cls.produccion.id})

    def test_sector_adicional(self):
        self.employee.additional_department_ids = self.calidad
        self.assertEqual(self.employee.additional_department_ids, self.calidad)

    def test_sector_adicional_de_otra_empresa(self):
        with self.assertRaises(UserError), self.cr.savepoint():
            self.employee.additional_department_ids = self.sector_otra_empresa

    def test_sector_nuevo_es_del_grupo(self):
        """Un sector nace sin empresa y acepta gente de cualquier empresa, como principal o adicional."""
        self.assertFalse(self.produccion.company_id)
        de_otra = self.env["hr.employee"].create({
            "name": "Dos", "company_id": self.otra_empresa.id, "department_id": self.produccion.id})
        de_otra.additional_department_ids = self.calidad
        self.assertEqual(de_otra.department_id, self.produccion)
        self.assertEqual((self.employee | de_otra).mapped("company_id"), self.env.company | self.otra_empresa)

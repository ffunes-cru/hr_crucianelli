"""@file
Tests del padrón: legajo y CUIL (unicidad por empresa, empleados sin legajo, reingresos, validación)
y sectores adicionales.
"""
from datetime import timedelta

from lxml import etree
from psycopg2.errors import UniqueViolation

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger
from odoo.tools.safe_eval import safe_eval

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

    def test_nomina_muestra_la_lista_y_el_estado_de_la_ficha(self):
        action = self.env.ref("hr.open_view_employee_list_my")
        self.assertEqual(action.views[0][1], "list")
        view = self.env.ref("hr.view_employee_tree")
        arch = etree.fromstring(self.Employee.get_view(view_id=view.id, view_type="list")["arch"])
        columns = arch.xpath("./field/@name")
        ordered = [
            "legajo", "name", "work_email", "company_id", "department_id", "job_id",
            "identification_id", "cuil", "contract_date_start", "roster_status",
        ]
        self.assertEqual([name for name in dict.fromkeys(columns) if name in ordered], ordered)
        for button in (
            "get_formview_action", "action_edit_roster", "action_edit_roster_jobs", "action_register_roster_departure",
        ):
            self.assertTrue(arch.xpath("./button[@name=$name]", name=button))
        employee = self._employee("Persona de prueba", legajo=718)
        self.assertEqual(employee.roster_status, "active")
        employee.action_archive()
        self.assertEqual(employee.roster_status, "inactive")

    def test_alta_edicion_y_asignacion_desde_la_nomina(self):
        rrhh = new_test_user(self.env, login="rrhh_nomina", groups="hr.group_hr_manager")
        employees = self.Employee.with_user(rrhh)
        create_action = self.env.ref("hr_crucianelli.hr_employee_roster_create")
        self.assertEqual(create_action.target, "new")
        form = Form(employees, view=create_action.view_id.id)
        form.name = "Persona ficticia de alta"
        form.legajo = 724
        employee = form.save()
        edit_action = employee.action_edit_roster()
        self.assertEqual(edit_action["target"], "new")
        self.assertEqual(edit_action["res_id"], employee.id)
        with Form(employee, view=edit_action["views"][0][0]) as form:
            form.work_email = "nomina@example.invalid"
        self.assertEqual(employee.work_email, "nomina@example.invalid")

        department = self.env["hr.department"].create({"name": "Sector de prueba"})
        job, secondary_job = self.env["hr.job"].create([
            {"name": "Puesto de prueba", "department_id": department.id},
            {"name": "Puesto secundario de prueba", "department_id": department.id},
        ])
        job_action = employee.action_edit_roster_jobs()
        with Form(employee.with_context(**job_action["context"]), view=job_action["views"][0][0]) as form:
            form.job_id = job
            with form.job_assignment_ids.new() as assignment:
                assignment.job_id = secondary_job
        self.assertEqual(employee.job_id, job)
        self.assertEqual(employee.secondary_job_ids, secondary_job)

        departure_action = employee.action_register_roster_departure()
        self.assertEqual(departure_action["context"]["default_employee_id"], employee.id)
        self.assertTrue(employee.active)
        self.assertFalse(employee.departure_ids)

    def test_baja_desde_la_fila_pasa_a_la_nomina_inactiva(self):
        employee = self._employee("Persona de prueba para baja")
        colleague = self._employee("Persona de prueba activa")
        other_company = self._employee("Persona de otra empresa", company=self.company_b, active=False)
        action = employee.action_register_roster_departure()
        departure_model = self.env["hr.employee.departure"].with_context(**action["context"])
        form = Form(departure_model, view=action["views"][0][0])
        self.assertEqual(form.employee_id, employee)
        form.date = fields.Date.context_today(employee)
        form.reason_id = self.env.ref("hr.departure_resigned")
        departure = form.save()
        self.assertEqual(departure.state, "done")
        self.assertFalse(employee.active)

        active_action = self.env.ref("hr.open_view_employee_list_my")
        inactive_action = self.env.ref("hr_crucianelli.hr_employee_inactive_roster_action")
        self.assertEqual(inactive_action.views[0][1], "list")
        menu = self.env.ref("hr_crucianelli.hr_employee_inactive_roster_menu")
        self.assertEqual(menu.action, inactive_action)
        company_context = {"allowed_company_ids": self.company_a.ids}
        fixtures = ("id", "in", (employee | colleague | other_company).ids)
        active = self.Employee.search([*safe_eval(active_action.domain, company_context), fixtures])
        inactive = self.Employee.with_context(**safe_eval(inactive_action.context)).search([
            *safe_eval(inactive_action.domain, company_context), fixtures,
        ])
        self.assertEqual(active, colleague)
        self.assertEqual(inactive, employee)
        self.assertEqual(inactive.action_edit_roster()["res_id"], employee.id)

    def test_puesto_muestra_ocupantes_activos_y_vigentes(self):
        department = self.env["hr.department"].create({"name": "Sector de prueba"})
        job = self.env["hr.job"].create({"name": "Puesto de prueba", "department_id": department.id})
        primary = self._employee("Titular de prueba", job_id=job.id)
        secondary = self._employee("Asignación actual de prueba")
        former = self._employee("Asignación anterior de prueba")
        inactive = self._employee("Persona inactiva de prueba", job_id=job.id)
        inactive.action_archive()
        other_company = self._employee("Persona de otra empresa", company=self.company_b, job_id=job.id)
        today = fields.Date.context_today(self.Employee)
        self.env["hr.employee.job.assignment"].create([
            {"employee_id": secondary.id, "job_id": job.id, "date_start": today, "date_end": today},
            {
                "employee_id": former.id, "job_id": job.id,
                "date_start": today - timedelta(days=2), "date_end": today - timedelta(days=1),
            },
        ])
        action = job.with_context(allowed_company_ids=[self.company_a.id]).action_open_roster_occupants()
        actual = self.Employee.with_context(active_test=False).search([
            *action["domain"], ("id", "in", (primary | secondary | former | inactive | other_company).ids),
        ])
        self.assertCountEqual(actual.ids, (primary | secondary).ids)

    def test_usuario_que_no_es_de_rrhh_lee_la_ficha_publica(self):
        """El legajo está en el perfil público: sin eso, recorrer empleados fallaba para quien no es de RR. HH."""
        empleados = self._employee("Uno", legajo=11) | self._employee("Dos", legajo=12)
        interno = new_test_user(self.env, login="interno_sin_rrhh", groups="base.group_user")
        vistos = self.Employee.with_user(interno).browse(empleados.ids)
        self.assertEqual([(e.name, e.legajo) for e in vistos.filtered("active")], [("Uno", 11), ("Dos", 12)])
        with self.assertRaises(AccessError):
            vistos.read(["cuil"])
        with self.assertRaises(AccessError):
            vistos[0].action_edit_roster()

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

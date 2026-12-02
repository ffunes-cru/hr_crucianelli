"""@file
Tests del rol Responsable de sector: ve y edita sólo los puestos secundarios de sus sectores, no
puede sacarlos de su sector, no borra, y RR. HH. ve todo. Reproduce los criterios de aceptación del
acceso sectorial de la app (docs/sector-access-rollout.md de gestion-rrhh).
"""
from datetime import date

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSectorAccess(TransactionCase):
    """Reglas de registro por sector sobre `hr.employee.job.assignment`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Department = cls.env["hr.department"]
        cls.produccion = Department.create({"name": "Producción"})
        cls.soldadura = Department.create({"name": "Soldadura", "parent_id": cls.produccion.id})
        cls.calidad = Department.create({"name": "Calidad"})
        Job = cls.env["hr.job"]
        cls.soldador = Job.create({"name": "Soldador", "department_id": cls.soldadura.id})
        cls.inspector = Job.create({"name": "Inspector", "department_id": cls.calidad.id})
        cls.auditor = Job.create({"name": "Auditor", "department_id": cls.calidad.id})
        cls.employee = cls.env["hr.employee"].create({"name": "Uno"})
        Assignment = cls.env["hr.employee.job.assignment"]
        cls.asignacion_produccion = Assignment.create({
            "employee_id": cls.employee.id, "job_id": cls.soldador.id, "date_start": date(2026, 1, 1)})
        cls.asignacion_calidad = Assignment.create({
            "employee_id": cls.employee.id, "job_id": cls.inspector.id, "date_start": date(2026, 1, 1)})

        cls.responsable = new_test_user(
            cls.env, login="responsable_produccion", groups="hr_crucianelli.group_sector_manager")
        cls.responsable.hr_sector_ids = cls.produccion
        cls.rrhh = new_test_user(cls.env, login="rrhh_oficial", groups="hr.group_hr_user")
        cls.sin_sectores = new_test_user(
            cls.env, login="responsable_sin_sectores", groups="hr_crucianelli.group_sector_manager")

    def _visibles(self, user):
        return self.env["hr.employee.job.assignment"].with_user(user).search([("employee_id", "=", self.employee.id)])

    def test_ve_su_sector_y_subsectores(self):
        """Producción incluye Soldadura (subsector); Calidad no se ve."""
        self.assertEqual(self._visibles(self.responsable), self.asignacion_produccion)
        with self.assertRaises(AccessError):
            self.asignacion_calidad.with_user(self.responsable).read(["job_id"])

    def test_sector_con_gente_de_dos_empresas(self):
        """El sector es del grupo: el responsable ve a su gente de las empresas que tiene permitidas."""
        otra = self.env["res.company"].create({"name": "Empresa B"})
        self.assertFalse(self.soldador.company_id, "un puesto nuevo también es del grupo")
        de_otra = self.env["hr.employee"].create({"name": "Dos", "company_id": otra.id})
        asignacion = self.env["hr.employee.job.assignment"].create({
            "employee_id": de_otra.id, "job_id": self.soldador.id, "date_start": date(2026, 1, 1)})
        Assignment = self.env["hr.employee.job.assignment"].with_user(self.responsable)
        dominio = [("department_id", "=", self.soldadura.id)]
        self.assertEqual(Assignment.search(dominio), self.asignacion_produccion)
        self.responsable.company_ids |= otra
        todas = self.responsable.company_ids.ids
        self.assertEqual(
            Assignment.with_context(allowed_company_ids=todas).search(dominio),
            self.asignacion_produccion | asignacion)

    def test_sin_sectores_no_ve_nada(self):
        self.assertFalse(self._visibles(self.sin_sectores))

    def test_rrhh_ve_todo(self):
        self.assertEqual(self._visibles(self.rrhh), self.asignacion_produccion | self.asignacion_calidad)

    def test_rrhh_y_responsable_ve_todo(self):
        """Las reglas de grupo se suman: RR. HH. que además es responsable no queda limitado."""
        self.rrhh.group_ids |= self.env.ref("hr_crucianelli.group_sector_manager")
        self.rrhh.hr_sector_ids = self.calidad
        self.assertEqual(self._visibles(self.rrhh), self.asignacion_produccion | self.asignacion_calidad)

    def test_crea_en_su_sector_y_no_en_otro(self):
        Assignment = self.env["hr.employee.job.assignment"].with_user(self.responsable)
        nueva = Assignment.create({
            "employee_id": self.employee.id, "job_id": self.soldador.id, "date_start": date(2025, 1, 1),
            "date_end": date(2025, 6, 30)})
        self.assertEqual(nueva.department_id, self.soldadura)
        with self.assertRaises(AccessError):
            Assignment.create({
                "employee_id": self.employee.id, "job_id": self.inspector.id, "date_start": date(2025, 1, 1),
                "date_end": date(2025, 6, 30)})

    def test_no_saca_una_asignacion_de_su_sector(self):
        """Cambiar el sector o el puesto a uno de otro sector se rechaza (canKeepSectorOnUpdate)."""
        mia = self.asignacion_produccion.with_user(self.responsable)
        with self.assertRaises(AccessError):
            mia.department_id = self.calidad
        with self.assertRaises(AccessError):
            mia.job_id = self.auditor
        mia.date_end = date(2026, 12, 31)
        self.assertEqual(self.asignacion_produccion.date_end, date(2026, 12, 31))

    def test_no_borra(self):
        with self.assertRaises(AccessError):
            self.asignacion_produccion.with_user(self.responsable).unlink()

    def test_quitar_un_sector_corta_el_acceso(self):
        """El caché de reglas se invalida al cambiar los sectores, sin reiniciar."""
        self.assertTrue(self._visibles(self.responsable))
        self.responsable.hr_sector_ids = self.calidad
        self.assertEqual(self._visibles(self.responsable), self.asignacion_calidad)

import base64

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestRosterImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a, cls.company_b = cls.env["res.company"].create([
            {"name": "Empresa de prueba A"}, {"name": "FERTEC S.A."},
        ])
        cls.employee_a, cls.employee_b = cls.env["hr.employee"].create([
            {"name": "Ficha ficticia A", "company_id": cls.company_a.id, "legajo": 77},
            {"name": "Ficha ficticia B", "company_id": cls.company_b.id, "legajo": 77},
        ])
        cls.department = cls.env["hr.department"].create({
            "name": "Sector de prueba", "company_id": cls.company_b.id,
        })
        cls.manager = new_test_user(
            cls.env, login="admin_importar_nomina", groups="hr.group_hr_manager",
            company_id=cls.company_a.id, company_ids=[Command.set((cls.company_a | cls.company_b).ids)],
        )
        cls.wizards = cls.env["hr.roster.import"].with_user(cls.manager).with_context(
            allowed_company_ids=[cls.company_a.id, cls.company_b.id],
        )

    def _upload(self, *rows, wizards=None):
        csv = "\ufeffLegajo;Colaborador;Estado;Empresa;Sector;Correo;Fecha Ingreso;CUIL;DNI;Fecha Nacimiento\n"
        return (wizards if wizards is not None else self.wizards).create({
            "csv_file": base64.b64encode((csv + "\n".join(rows)).encode()),
            "filename": "nomina_ficticia.csv",
        })

    def test_archivo_app_preview_y_confirmacion_sin_duplicar(self):
        wizard = self._upload(
            "77;Ficha ficticia A;ACTIVO;Empresa de prueba A;;a@example.invalid;;;;",
            "F0077;Ficha ficticia B;ACTIVO;FERTEC S.A.;Sector de prueba;b@example.invalid;12/05/2024;;;17/10/1992",
        )
        with self.assertRaisesRegex(UserError, "Generá una vista previa"):
            wizard.action_apply()
        action = wizard.action_preview()
        self.assertEqual(action["res_id"], wizard.id)
        self.assertIn("2 para actualizar", wizard.preview)
        self.assertIn("b@example.invalid", wizard.preview)
        self.assertFalse(self.employee_a.work_email)
        self.assertFalse(self.employee_b.department_id)
        wizard.action_apply()
        self.assertEqual(self.employee_a.work_email, "a@example.invalid")
        self.assertEqual(self.employee_b.work_email, "b@example.invalid")
        self.assertEqual(self.employee_b.department_id, self.department)
        self.assertEqual(self.employee_b.birthday.isoformat(), "1992-10-17")
        self.assertEqual(self.employee_b.contract_date_start.isoformat(), "2024-05-12")
        retry = self._upload("F77;Ficha ficticia B;ACTIVO;FERTEC S.A.;;b@example.invalid;;;;")
        retry.action_preview()
        self.assertFalse(retry.has_updates)
        self.assertIn("1 sin cambios", retry.preview)

    def test_omisiones_no_crean_ni_archivan(self):
        self.employee_a.identification_id = "12345000"
        wizard = self._upload(
            "77;Persona ficticia;ACTIVO;Empresa de prueba A;;;;;98765000;",
            "F77;Ficha ficticia B;ACTIVO;FERTEC S.A.;;b@example.invalid;;;;",
            "0077;Ficha ficticia B;ACTIVO;FERTEC S.A.;;otro@example.invalid;;;;",
            "80;Ficticia no registrada;ACTIVO;Empresa de prueba A;;;;;;",
            "77;Ficha ficticia A;INACTIVO;Empresa de prueba A;;;;;;",
            "F80;Ficha ficticia;ACTIVO;Empresa de prueba A;;;;;;",
        )
        wizard.action_preview()
        for explanation in (
            "difiere de la ficha", "repetidos en el CSV", "Sin ficha activa", "Estado distinto", "legajo inválido",
        ):
            self.assertIn(explanation, wizard.preview)
        self.assertFalse(wizard.has_updates)
        self.assertTrue(self.employee_a.active)
        self.assertFalse(self.employee_b.work_email)
        self.assertFalse(self.env["hr.employee"].search([
            ("company_id", "in", (self.company_a | self.company_b).ids), ("legajo", "=", 80),
        ]))

    def test_solo_empresas_habilitadas_y_rol_autorizado(self):
        row = "F77;Ficha ficticia B;ACTIVO;FERTEC S.A.;;b@example.invalid;;;;"
        limited = self.wizards.with_context(allowed_company_ids=self.company_a.ids)
        multi_company = self._upload(row)
        multi_company.action_preview()
        with self.assertRaises(AccessError):
            limited.browse(multi_company.id).check_access("read")
        wizard = self._upload(row, wizards=limited)
        wizard.action_preview()
        self.assertIn("Empresa sin correspondencia", wizard.preview)
        self.assertFalse(wizard.has_updates)
        officer = new_test_user(self.env, login="usuario_sin_importar_nomina", groups="hr.group_hr_user")
        restricted = self.wizards.with_user(officer).with_context(allowed_company_ids=officer.company_ids.ids)
        with self.assertRaises(AccessError):
            self._upload(row, wizards=restricted)

    def test_cambios_concurrentes_exigen_otra_vista_previa(self):
        wizard = self._upload(
            "77;Ficha ficticia A;ACTIVO;Empresa de prueba A;;a@example.invalid;;;;",
            "F77;Ficha ficticia B;ACTIVO;FERTEC S.A.;;b@example.invalid;;;;",
        )
        wizard.action_preview()
        self.employee_b.work_email = "edicion@example.invalid"
        with self.assertRaisesRegex(UserError, "Los datos cambiaron"):
            wizard.action_apply()
        self.assertFalse(self.employee_a.work_email)
        self.assertEqual(self.employee_b.work_email, "edicion@example.invalid")
        wizard.action_back()
        wizard.action_preview()
        self.assertIn("edicion@example.invalid", wizard.preview)

    def test_html_de_archivo_se_muestra_como_texto(self):
        wizard = self._upload("77;<em>Ficha ficticia</em>;ACTIVO;Empresa de prueba A;;;;;;")
        wizard.action_preview()
        self.assertIn("&lt;em&gt;Ficha ficticia&lt;/em&gt;", wizard.preview)
        self.assertNotIn("<em>Ficha ficticia</em>", wizard.preview)

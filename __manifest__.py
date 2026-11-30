{
    "name": "Gestión de Personas Crucianelli",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Employees",
    "summary": "Padrón de personal del grupo: legajo y CUIL únicos por empresa",
    "author": "Franco Funes",
    "license": "AGPL-3",
    "depends": [
        "hr",
    ],
    "data": [
        "security/hr_crucianelli_security.xml",
        "security/ir.model.access.csv",
        "views/hr_employee_views.xml",
        "views/hr_employee_job_assignment_views.xml",
        "views/res_users_views.xml",
    ],
    "application": False,
    "installable": True,
}

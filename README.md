# Gestión de Personas Crucianelli (`hr_crucianelli`)

Módulo base de RR. HH. para Odoo 19 Community. Reemplaza de a poco la app de Gestión de Personas
(React + Firebase) con módulos nativos de Odoo, de OCA y de Adhoc, más desarrollos propios.

## Qué hace hoy

- **Legajo** (`hr.employee.legajo`): entero, único entre los empleados activos de cada empresa. Cada
  empresa del grupo numera por su cuenta, así que el mismo número puede existir en otra empresa. Un
  egresado archivado no bloquea su legajo.
- **CUIL** (`hr.employee.cuil`): se valida el dígito verificador y se guarda sin guiones. Es único por
  empresa, porque la misma persona puede trabajar en dos empresas del grupo. Lo ve RR. HH.
  (`hr.group_hr_user`).

Los dos campos los carga RR. HH. y los lee la liquidación (`payroll_arg`), que depende de este módulo.

## Próximos pasos

Sectores adicionales, puestos secundarios con fechas, los 8 roles con sus reglas de acceso por sector
y los módulos de OCA del padrón.

## Tests

```sh
.venv/bin/python odoo-bin -d <base_de_prueba> --addons-path=addons,odoo/addons \
    -i hr_crucianelli --test-tags=/hr_crucianelli --stop-after-init
```

## Licencia

AGPL-3.0. Ver `LICENSE`.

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

- **Sectores:** el principal es el departamento estándar (fechado en la versión del empleado). Se
  agregan los **sectores adicionales** (de la misma empresa) y la marca **Integra Dirección**.
- **Puestos secundarios** (`hr.employee.job.assignment`): el principal es el puesto estándar; los
  secundarios tienen puesto, sector, desde y hasta. No se superponen para el mismo puesto. Menú
  *Empleados > Puestos secundarios* y pestaña en la ficha.

## Roles

Los 8 roles de la app se arman con grupos que ya existen; el único nuevo es *Responsable de sector*.
Cada rol llega con la fase que trae sus pantallas.

| Rol en la app | Grupo en Odoo | Fase |
|---|---|---|
| Administrador | *Empleados: Administrador* (`hr.group_hr_manager`) | 1 |
| Gestión RRHH | *Empleados: Oficial* (`hr.group_hr_user`) | 1 |
| Responsable de Sector y Jefatura de Sector | *Gestión de Personas: Responsable de sector* (`hr_crucianelli.group_sector_manager`) + *Sectores autorizados* en el usuario | 1 |
| Empleado | Usuario interno, o usuario portal si sólo hace cursos | 1 / 4 |
| Gestión de Novedades | *Ausencias: Oficial* (`hr_holidays`), con acceso sólo a su empresa | 2 |
| Analista de Nómina | Grupos de nómina de `payroll_arg` (implican *Empleados: Administrador*, decisión D14) | liquidación |
| Coordinador de Capacitación | *eLearning: Oficial* y el grupo de `hr_course` | 4 |

**Responsable de sector.** En la app, responsable y jefatura se comportaban igual: veían y editaban los
datos de los sectores que RR. HH. les habilitaba. Acá:

- Los sectores se cargan en el usuario (pestaña *Sectores autorizados*). Un sector incluye sus
  subsectores. Quitar un sector corta el acceso en el momento.
- Ve, crea y edita los puestos secundarios de sus sectores; no los borra ni los puede pasar a otro
  sector. Perfiles, evaluaciones y polivalencia van a usar la misma regla.
- De las personas ve lo mismo que cualquier usuario interno: nombre y puesto (`hr.employee.public`).
- RR. HH. ve todo aunque además tenga el rol.

## Próximos pasos

Módulos de OCA del padrón (edad, documentos y exámenes médicos del legajo, `auditlog`) y el script de
migración del padrón desde Firebase.

## Tests

```sh
.venv/bin/python odoo-bin -d <base_de_prueba> --addons-path=addons,odoo/addons \
    -i hr_crucianelli --test-tags=/hr_crucianelli --stop-after-init
```

## Licencia

AGPL-3.0. Ver `LICENSE`.

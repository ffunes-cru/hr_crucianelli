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
  agregan los **sectores adicionales** y la marca **Integra Dirección**. Un sector nuevo nace **sin
  empresa**: es del grupo y junta gente de varias empresas. Con una empresa, solo acepta gente de esa. Los
  puestos, igual.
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

## Egresos

Odoo archiva al empleado en el momento de registrar la baja. Acá cada baja es un **egreso**
(`hr.employee.departure`) con estado:

- **Programada:** se carga con fecha futura. La persona sigue activa y su ficha muestra el aviso "Baja
  programada". Una tarea diaria la hace **efectiva** cuando llega la fecha, con el asistente estándar de Odoo
  (archiva la ficha, pone motivo, fecha y fin de contrato). Mientras está programada se puede cambiar la fecha
  (reprogramar), hacerla efectiva hoy o anularla.
- **Efectiva:** la baja ya se aplicó. Anularla reincorpora a la persona.
- **Anulada.**

Se carga desde la ficha (*Acción › Archivar*: con fecha futura queda programada) o desde *Empleados › Egresos*.
Toda baja deja su egreso con el legajo, sector y puesto que la persona tenía.

Cada **motivo de egreso** tiene su **tipo de rotación** (voluntaria, involuntaria o neutral), que se puede
corregir en un egreso puntual. Los motivos de la app quedaron unificados: Renuncia, Despido, Despido con causa,
Abandono de trabajo, Fin de contrato, Jubilación, Mutuo acuerdo, Fallecimiento y Otro.

**Indicador de rotación** (*Empleados › Informes › Indicador de rotación*): egresos efectivos del período /
dotación promedio × 100, total, voluntaria e involuntaria, por empresa y sector. *Análisis de egresos* los
muestra por mes, motivo, tipo y sector.

Los egresos sólo los ve RR. HH. (`hr.group_hr_user`), de sus empresas.

## Migración desde Gestión de Personas

La [guía de migración](scripts/migracion/README.md) describe la exportación desde Firestore, las
equivalencias y el importador de padrón, puestos secundarios, vacaciones, novedades y egresos. El
importador simula la carga por defecto y genera un informe de los casos que requieren revisión.

## Tests

Usá Odoo 19 Community y una base PostgreSQL de prueba. El CI usa PostgreSQL 16. Desde el checkout
de Odoo, si `hr_crucianelli` está clonado como carpeta hermana, agregá su directorio padre a la
ruta de addons:

```sh
.venv/bin/python odoo-bin -d rrhh_pruebas --addons-path=addons,.. \
    -i hr_crucianelli --test-tags=/hr_crucianelli --without-demo=True --stop-after-init
```

Para pruebas de integración con vacaciones, fichadas o capacitaciones, los repositorios
`hr_crucianelli_holidays`, `hr_crucianelli_attendance` y `hr_crucianelli_training` detallan en su CI
los módulos de OCA y los paquetes de Python que necesitan.

## Documentación

La guía de uso para RR. HH. y la referencia del código están en <https://ffunes-cru.github.io/hr_crucianelli/>.
Los documentos son los Markdown de `docs/`; el sitio se arma con [Sphinx](https://www.sphinx-doc.org/) y se
publica con cada push a `main`. Para armarlo en local (necesita Graphviz):

```sh
uv run --no-project --with-requirements docs/requirements.txt sphinx-build -W --keep-going docs docs/_build/html
```

## Licencia

AGPL-3.0. Ver `LICENSE`.

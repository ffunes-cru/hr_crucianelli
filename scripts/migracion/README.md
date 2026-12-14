# Migración desde la app de Gestión de Personas (Firestore)

`exportar_firestore.py` tiene dos órdenes:

| Orden | Qué saca | Se puede compartir |
|---|---|---|
| `esquema` | Resumen: colecciones, campos, tipos, formatos, valores de catálogo y controles en cantidades | Sí |
| `datos` | Cada colección completa en un JSON | **No**: tiene datos personales |

## Acceso

Hace falta una credencial de sólo lectura del proyecto de Firebase, con el rol *Cloud Datastore Viewer*.
Cualquiera de las dos formas sirve:

- `gcloud auth application-default login`, con una cuenta que tenga acceso al proyecto.
- Una clave de cuenta de servicio, con la variable `GOOGLE_APPLICATION_CREDENTIALS` apuntando al archivo.
  La clave no va al repositorio y se borra al terminar la migración.

El proyecto y la base están en `firebase-applet-config.json` de la app (`projectId` y
`firestoreDatabaseId`). La base de la app no es la `(default)`.

## Uso

```sh
# 1. Esquema, directo desde Firestore. No guarda datos en disco.
uv run --no-project --with google-cloud-firestore python exportar_firestore.py esquema \
    --proyecto <projectId> --base <firestoreDatabaseId> --salida ~/migracion-rrhh-esquema.txt

# 2. Datos, a una carpeta fuera de cualquier repositorio (queda con permisos sólo para el usuario).
uv run --no-project --with google-cloud-firestore python exportar_firestore.py datos \
    --proyecto <projectId> --base <firestoreDatabaseId> --salida ~/migracion-rrhh-datos

# El esquema también sale de una carpeta ya exportada, sin conectarse:
python3 exportar_firestore.py esquema --desde ~/migracion-rrhh-datos
```

## Cuota de lecturas

Cada documento leído cuenta para la cuota diaria de Firestore: 50.000 en el plan gratuito, **compartida con
la app**. Si se agota, la app deja de leer hasta que se renueva (medianoche de la hora del Pacífico, las 5 de
la mañana en Argentina). La base tiene unos 23.000 documentos, así que:

- `esquema` directo contra Firestore lee todo: no correrlo más de una vez por día. Con los datos ya bajados,
  usar `esquema --desde <carpeta>`, que no lee de Firestore.
- `datos` baja sólo las colecciones que usa el importador (unas 17.500 lecturas, 15.600 de ellas de polivalencia). `--colecciones a b` elige
  otras y `--todas` baja todo.
- `datos` guarda cada colección al terminarla y no vuelve a leer las que ya están en la carpeta
  (`--rehacer` las lee de nuevo).

## Qué muestra el esquema y qué no

- De cada campo: en cuántos documentos está y con qué tipo.
- **Valores**, sólo de los campos de catálogo (`tipo`, `empresa`, `sector`, `unidad`, `estado`,
  `estadoAprobacion`, `macroArea`, `activo`, `rol`). Si un campo tiene más de 60 valores distintos, alguno
  largo o con `@`, se informa sólo la cantidad.
- **Formato**, no valor, de legajo, CUIL, DNI y fechas (`20-…` se ve como `99-99999999-9`).
- Cantidad por **año** de las fechas de ingreso, egreso y novedades. La de nacimiento no.
- Nunca: nombres, observaciones, identificadores de documento, ni nombres de campo que sean un mail o un
  número.

Conviene leer el resumen antes de compartirlo: si un campo de catálogo se usó como texto libre, puede traer
algo que no corresponde.

Los adjuntos de Storage (certificados) no se exportan.

## Importar en Odoo

`importar_odoo.py` corre dentro de `odoo shell` y lee la carpeta de `datos` y un archivo de equivalencias
(`equivalencias.ejemplo.json` muestra el formato; el real queda fuera del repositorio, junto a los datos).

```sh
MIGRACION_DATOS=~/migracion-rrhh-datos MIGRACION_EQUIVALENCIAS=~/migracion-rrhh-equivalencias.json \
    odoo shell -d <base> --no-http --log-level=warn < importar_odoo.py
```

- **Simulación por defecto**: hace todo, muestra el informe y deshace. Con `MIGRACION_APLICAR=1` guarda.
  `MIGRACION_INFORME=<archivo>` deja el informe en un archivo.
- **Se puede repetir**: cada registro queda atado al identificador del documento de la app. Al volver a
  correr, el padrón se actualiza y las novedades, asignaciones y egresos que ya están no se duplican.
- **El informe** nombra cada caso por empresa, legajo y documento (`employees/<id>`), nunca por nombre. Cuando
  Odoo rechaza un registro, su mensaje nombra al empleado: el informe lo reemplaza por «la persona». Igual
  conviene leerlo antes de compartirlo.

Orden: sectores y puestos (se crean a medida que aparecen), empleados, puestos secundarios, asignaciones y
saldos de vacaciones, novedades, egresos.

### Equivalencias

| Clave | Para qué |
|---|---|
| `empresas` | Nombre en la app → nombre de la empresa en Odoo. La empresa tiene que existir |
| `prefijos_legajo` | Letra que la app le pone al legajo de cada empresa; en Odoo queda el número |
| `sectores` | Une nombres distintos del mismo sector. El que no está se crea con su nombre |
| `tipos_novedad` | Tipo de la app → código de Odoo. `null`: no se migra (las que salen del reloj) |
| `motivos_egreso` | Motivo de la app → motivo de Odoo. El que no existe se crea |
| `vacaciones_años` | Años de los que se generan las asignaciones LCT antes de cargar las vacaciones |
| `egresos_sin_empleado` | `omitir` (por defecto); `externo`: ficha de externo (tipo Contratista, sin legajo, fuera de la dotación y la rotación) con su egreso; `crear`: ficha con su legajo, como empleado |
| `fechas_con_barras` | `preguntar` (por defecto) o `dia_mes` para aceptar todas como día/mes |
| `correcciones` | Por documento: campos que reemplazan a los de la app, u `"omitir"` |

### Qué no se carga y se informa

- Empleado con fecha de ingreso ambigua (con barras, día y mes hasta 12), con un prefijo de legajo que no es
  el de su empresa o de una empresa que no está en Odoo. Sus novedades tampoco se cargan.
- CUIL inválido o fecha de nacimiento ambigua: la ficha se carga sin ese dato.
- Novedad con fin anterior al inicio, superpuesta con otra de la misma persona (el informe dice con cuál), o
  en horas sobre un tipo que se carga por día. Si es la misma novedad repetida (mismo tipo y fechas), se cuenta
  como repetida y no va a la lista para revisar.
- Egreso de alguien que no está en el padrón de la app, salvo con `egresos_sin_empleado: externo` o `crear`. Si la persona
  está en el padrón pero su ficha no se cargó, el informe lo dice así y no se le crea otra ficha.

Las asignaciones cargadas desde el portal de sectores apuntan a `sector_portal_people` y no al empleado: el
importador lo encuentra por la empresa y el legajo de esa colección, que `datos` baja con las demás. Si la
misma asignación ya está (la app la tenía dos veces), se cuenta como repetida. Si su puesto ya no está entre
los perfiles de la app, se carga con un puesto archivado "Puesto que ya no está en la app", para no perder la
historia; RR. HH. le puede poner el nombre real.

Las novedades en horas no tienen horario en la app: se cargan desde las 8:00 y lo aclara la descripción.
Todos los perfiles de la app se cargan como puestos, también los que hoy no ocupa nadie. Con el módulo de la fase 5
(`hr_crucianelli_skills`) instalado, cada puesto recibe además su perfil: código, área, misión, descripción,
características, aspectos ergonómicos, responsabilidades, tareas y requisitos. Si el puesto ya tiene perfil en Odoo
no se pisa. Del perfil no se cargan todavía las competencias requeridas (paso 7 de la fase 5), a quién reporta el
puesto (organigramas, fase 6) ni los ocupantes externos.

Con el mismo módulo se carga la polivalencia F09-07:

- Las **funciones** (`skills`), con su sector, puesto, categoría, nivel objetivo y cobertura mínima. Las inactivas
  quedan archivadas.
- Las **calificaciones** (`registros_polivalencia`), con su **historial** (`historial_polivalencia`): una calificación
  por cada cambio de nivel, que vale desde su fecha hasta el día anterior al cambio siguiente, con quién evaluó, la
  observación y el origen. La vigente es la de la app.
- La persona sale del legajo: la letra es la de la empresa (`prefijos_legajo`) y sin letra es la empresa que no
  tiene prefijo. Un legajo que no es un número (externos cargados por nombre) se informa sin copiarlo.
- Una segunda calificación de la misma persona en la misma función se cuenta como repetida.

Bajar estas tres colecciones son unas 15.600 lecturas de Firestore: `datos` solo baja las que todavía no están en la
carpeta.

Usuarios, capacitaciones, equipos, evaluaciones, organigramas y adjuntos no se migran todavía.

# Cargar puestos secundarios

Un puesto secundario es otro puesto que la persona cubre por un período, además del principal. Lo cargan
RR. HH. y el Responsable de sector, este solo en sus sectores.

El puesto principal es el campo *Puesto* de la ficha.

En la nómina, usá **Puestos** en la fila de la persona. Podés corregir el puesto principal de su versión vigente
y agregar o cerrar puestos secundarios con **Desde** y **Hasta**. Para registrar un cambio de puesto principal
con fecha de vigencia propia, abrí el **Legajo digital** y creá una versión desde la línea de tiempo de la ficha.

Desde **Empleados → Puestos** (o **Perfiles de puestos**, si está instalado el módulo de perfiles), abrí el
puesto y elegí **Personas asignadas**. La lista incluye personal activo con ese puesto principal o secundario vigente,
según las empresas habilitadas en Odoo.

## Cargar desde la ficha

1. Entrar a **Empleados** y abrir la ficha de la persona.
2. Abrir la pestaña **Puestos secundarios**.
3. Agregar una línea y completar **Puesto**, **Sector**, **Desde** y **Hasta**.
4. Guardar.

Si **Hasta** queda vacío, el puesto sigue vigente sin fecha de fin.

## Cargar desde la lista

1. Entrar a **Empleados ‣ Puestos secundarios**.
2. Agregar una línea y completar **Empleado**, **Puesto**, **Sector**, **Desde** y **Hasta**.
3. Guardar.

La lista abre con el filtro **Vigentes**. Se puede agrupar por **Sector** o por **Puesto**.

:::{note}
El mismo puesto no se puede cargar dos veces a la misma persona con fechas que se pisan.
:::

# Cargar el legajo y el CUIL

El legajo y el CUIL identifican a cada persona dentro de su empresa. Los carga RR. HH. una sola vez en la ficha;
la liquidación los lee de ahí. Odoo ya trae nombre, foto, jefe, horario y contrato.

## Cargar los datos

1. Entrar a **Empleados** y abrir la ficha de la persona.
2. Completar **N° de Legajo**.
3. Completar **CUIL**.
4. Guardar.

| Dato | Regla |
|---|---|
| **N° de Legajo** | Número entero, único entre los empleados activos de cada empresa. Cada empresa numera por su cuenta |
| **CUIL** | Se valida el dígito verificador y se guarda sin guiones. Único por empresa. Solo lo ve RR. HH. |

Si el legajo ya está en uso en esa empresa, Odoo no deja guardar.

:::{note}
Una persona archivada (egresada) no bloquea su legajo: se puede reusar.
:::

## Una persona en dos empresas

La misma persona puede estar en dos empresas del grupo, con una ficha en cada una. Cada ficha lleva el legajo
de su empresa.

## Buscar por legajo

En la lista de empleados, escribir el número de legajo en la barra de búsqueda. La lista muestra el legajo en
una columna.

## Consultar la nómina

En **Empleados**, usá **Nómina activa** para ver al personal activo y **Nómina inactiva** para consultar las fichas
archivadas. En ambas listas podés filtrar por empresa, sector o puesto. La lista muestra el legajo, colaborador, correo laboral,
empresa, sector, puesto y estado. El acceso a DNI, CUIL y fecha de ingreso conserva los permisos de la ficha.
Abrí **Legajo digital** para ver la ficha de la persona. Si un dato está vacío en la ficha, aparece vacío en la lista.

## Dar de alta o editar desde la nómina

- **Alta manual** abre un formulario para cargar los datos personales y laborales, con sus puestos.
- **Editar**, en la fila de cada persona, abre el mismo formulario con sus datos. Para cargar información adicional, abrí **Legajo digital**.
- **Puestos** permite corregir el puesto principal y cargar o cerrar asignaciones secundarias.
- **Registrar baja** abre el egreso con la persona seleccionada. Completá la fecha y el motivo y guardá. Si la fecha es hoy o anterior, la ficha pasa a **Nómina inactiva**. Si es futura, la persona sigue activa hasta esa fecha. Consultá el historial en **Empleados → Egresos**.

Para actualizar fichas en lote con el importador de Odoo, exportá primero con la opción **Quiero actualizar
datos (exportación compatible con importación)**. Conservá la columna **ID externo** y usá **Probar** antes de importar.

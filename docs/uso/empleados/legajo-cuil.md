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

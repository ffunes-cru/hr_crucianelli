# Padrón

La ficha de cada persona está en **Empleados**. Odoo ya trae nombre, foto, jefe, horario y contrato; esta
página explica lo que se agregó.

## Legajo y CUIL

| Dato | Regla |
|---|---|
| **N° de Legajo** | Número entero, único entre los empleados activos de cada empresa. Cada empresa numera por su cuenta |
| **CUIL** | Se valida el dígito verificador y se guarda sin guiones. Único por empresa. Solo lo ve RR. HH. |

- Si el legajo ya está en uso en esa empresa, Odoo no deja guardar.
- Una persona archivada (egresada) no bloquea su legajo: se puede reusar.
- La misma persona puede estar en dos empresas del grupo, con una ficha en cada una.
- Los dos datos se cargan una sola vez acá; la liquidación los lee de la ficha.

## Sectores

- El **sector principal** es el campo *Departamento* de la ficha.
- **Sectores adicionales** suma otros sectores en los que la persona también trabaja.
- Un sector es **del grupo**: no tiene empresa y puede tener gente de varias. Si un sector es propio de una sola
  empresa, se le carga la empresa y solo acepta gente de esa. Con los puestos pasa lo mismo.
- **Integra Dirección** marca a quienes forman parte de la dirección.

Los sectores se administran en **Empleados › Departamentos**. Un sector puede tener sectores hijos.

## Puestos secundarios

El puesto principal es el campo *Puesto* de la ficha. Los puestos secundarios se cargan en la pestaña
**Puestos secundarios** de la ficha, o en **Empleados › Puestos secundarios**.

Cada uno tiene puesto, sector, fecha desde y fecha hasta. El mismo puesto no se puede cargar dos veces con
fechas que se pisan.

## Responsable de sector

Un Responsable de sector ve solo lo de sus sectores. RR. HH. se los asigna en su usuario, en la pestaña
**Sectores autorizados**.

- Un sector incluye a sus sectores hijos.
- Quitarle un sector le corta el acceso en el momento.
- De las personas ve nombre y puesto, sin datos privados ni CUIL.
- Si en sus sectores hay gente de varias empresas, su usuario necesita esas empresas en **Empresas permitidas**
  y tenerlas tildadas en el selector de empresas: Odoo solo muestra la gente de las empresas activas.

## Personas que no fichan

Quien no ficha (por ejemplo, Dirección o los mensualizados) lleva tildado **No controlar fichadas** en su
ficha. Así no se le generan ausencias ni irregularidades. Ver [Control de fichadas](fichadas.md).

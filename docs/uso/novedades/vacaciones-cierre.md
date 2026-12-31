# Cargar el cierre de fábrica

Carga de una vez las vacaciones de todos para que **terminen el mismo día**. Odoo calcula desde cuándo sale cada uno,
según los días que le corresponden. Lo hace RR. HH.

## Cargar el cierre

1. Entrar a **Novedades ‣ Saldos de vacaciones**, hacer clic en **Cierre de fábrica** y después en **Nuevo**.
2. Escribir un nombre y el **Último día**. El año de las vacaciones se propone solo.
3. Si alguien no entra en el cierre, elegirlo en **Sectores excluidos** o en **Personas excluidas**.
4. Hacer clic en **Calcular** y revisar la lista. Todavía no se cargó nada.
5. Hacer clic en **Cargar vacaciones**. Quedan aprobadas.

![Lista de personas con el primer y el último día de cada una](../../_static/img/cierre-calculado.png)

:::{tip}
El botón **Cargadas** abre esas vacaciones. Ahí se tildan todas para [registrar el aviso](vacaciones-aviso.md).
:::

## Las personas para revisar

Solo se carga a quien tiene **todos** los días del año disponibles. Los demás quedan en **Para revisar**, con el motivo,
para resolverlos a mano.

![Personas para revisar, con el motivo de cada una](../../_static/img/cierre-revisar.png)

| Motivo | Qué hacer |
|---|---|
| No tiene asignadas las vacaciones | [Asignarlas](vacaciones-asignar.md) y volver a calcular |
| Le quedan menos días, o ninguno | [Cargar a mano](vacaciones-cargar.md) los que se decidan |
| Tiene días de años anteriores | Decidir cuáles se toma y cargarlos a mano |
| Ya tiene otra novedad en esas fechas | Ver si se corrige una de las dos |
| Tiene una baja programada | Se resuelve con la baja |

## Cambiar un cierre ya cargado

1. Abrir el cierre y cambiar el último día o las exclusiones.
2. Hacer clic en **Calcular**. La lista dice a quién le **cambia la fecha** y a quién se le **quita**.
3. Hacer clic en **Cargar vacaciones**.

Lo que se corrigió o se rechazó a mano no se toca. Si cambia el primer día, hay que avisar de nuevo.

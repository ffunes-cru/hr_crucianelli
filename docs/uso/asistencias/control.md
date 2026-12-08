# Control de fichadas

El control de fichadas toma las fichadas del reloj, arma la asistencia de cada persona y la compara contra su
horario. Está en **Asistencias ‣ Control de fichadas**.

## A quién se controla

Solo se controla a quien tiene legajo y no tiene tildado *No controlar fichadas*.

Quien no ficha (por ejemplo, Dirección o los mensualizados) lleva tildado **No controlar fichadas** en su
ficha. Así no se le generan ausencias ni irregularidades. Los horarios flexibles no se controlan.

## Las pantallas

| Menú | Qué muestra |
|---|---|
| **Por regularizar** | Los días con irregularidades que todavía nadie resolvió. Es la pantalla de trabajo diario |
| **Todos los días** | Todos los días de control, con filtros por estado y por tipo de irregularidad |
| **Análisis de irregularidades** | Tabla para cruzar irregularidades por sector, persona y fecha |
| **Fichadas por resolver** | Fichadas que el sistema no pudo aplicar solo |
| **Fichadas del reloj** | Todas las fichadas tal como llegaron |

## Qué irregularidades detecta

| Irregularidad | Cuándo aparece |
|---|---|
| Ausencia | Día laborable sin fichadas, sin feriado ni novedad aprobada |
| Llegada tarde | Entrada después del horario, pasada la tolerancia |
| Salida anticipada | Salida antes del horario, pasada la tolerancia |
| Salida intermedia | Salió y volvió a entrar dentro del turno. El almuerzo no cuenta |
| Falta la entrada o la salida | El reloj registró una sola de las dos |
| Fichada en día no laborable | Trabajó un día que su horario no prevé |

Las horas extra no son una irregularidad. Las ausencias se generan cuando termina el turno, mirando hasta 3
días hacia atrás.

## Volver a evaluar un día

**Volver a evaluar** recalcula un día a pedido.

:::{important}
Si después de regularizar alguien corrige una asistencia y las irregularidades cambian, la regularización se
deshace y queda anotado en el historial del día.
:::

## Analizar las irregularidades

**Asistencias ‣ Control de fichadas ‣ Análisis de irregularidades** es una tabla dinámica: se cruzan tipo de
irregularidad, sector, persona y fecha, contando días o sumando minutos.

:::{seealso}
- [Regularizar una ausencia](ausencias.md)
- [Regularizar una llegada tarde o una salida](tardanzas.md)
- [Corregir fichadas](fichadas.md)
:::

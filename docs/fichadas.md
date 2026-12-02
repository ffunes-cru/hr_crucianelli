# Control de fichadas

Está en **Asistencias › Control de fichadas**. Toma las fichadas del reloj, arma la asistencia de cada
persona y la compara contra su horario.

Solo se controla a quien tiene legajo y no tiene tildado *No controlar fichadas*.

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

Las horas extra no son una irregularidad.

## Regularizar una ausencia

Una ausencia siempre queda respaldada por una novedad.

1. Abrí el día desde **Por regularizar**.
2. Escribí la **Descripción**: qué pasó. Es obligatoria.
3. Si está justificada, elegí la **Calificación** (el tipo de novedad: enfermedad, licencia especial,
   suspensión) y apretá **Justificada**. El sistema crea la novedad aprobada.
4. Si no está justificada, apretá **No justificada**. El sistema crea la *Falta injustificada*.

El día muestra la novedad en el campo **Novedad**.

| Situación | Qué pasa |
|---|---|
| La novedad ya estaba cargada y aprobada | La ausencia ni aparece |
| La novedad estaba cargada pero sin aprobar | Al regularizar se toma esa novedad y se aprueba. No se duplica |
| La novedad se carga después (llega el certificado) | Al aprobarla, la ausencia se cierra sola |
| Alguien rechaza o borra la novedad | El día vuelve a *Por regularizar* |

!!! tip "Si llega el certificado después de marcarla no justificada"
    Abrí el día y apretá **Deshacer**: se anula la falta injustificada. Después elegí la calificación
    correcta y apretá **Justificada**.

## Regularizar una llegada tarde o una salida

1. Abrí el día.
2. Elegí el **Motivo** (olvido de fichada, permiso autorizado, trabajo fuera de planta, etc.).
3. Si ese tiempo se paga igual, tildá **Se paga**.
4. Apretá **Justificada**, o **No justificada** si no corresponde.

Si la persona tenía un permiso por horas aprobado que cubre ese rato (por ejemplo, un permiso médico), la
tardanza no aparece.

Algunos motivos **cuentan como tardanza** aunque la persona haya llegado a horario, como el olvido de la
tarjeta. El filtro **Cuentan como tardanza** junta esos días con las llegadas tarde.

## Corregir una fichada que falta

1. Abrí el día y, en la pestaña **Asistencias**, abrí la asistencia marcada en rojo.
2. Cargá la hora que falta y guardá.

El día se vuelve a evaluar solo y la marca de fichada faltante se quita.

## Fichadas por resolver

| Estado | Qué significa | Qué hacer |
|---|---|---|
| Sin vincular | El legajo de la fichada no existe en Odoo | Cargar el legajo en la ficha de la persona y apretar **Reintentar vinculación** |
| A revisar | La fichada llegó fuera de orden, anterior a asistencias ya armadas | Revisarla y corregir la asistencia a mano |

## Para tener en cuenta

- Si después de regularizar alguien corrige una asistencia y las irregularidades cambian, la regularización
  se deshace y queda anotado en el historial del día.
- **Volver a evaluar** recalcula un día a pedido.
- Las ausencias se generan cuando termina el turno, mirando hasta 3 días hacia atrás.
- Los horarios flexibles no se controlan.

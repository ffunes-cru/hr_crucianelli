# Cargar una novedad

Una novedad es un registro con persona, tipo, fechas y descripción: vacaciones, una enfermedad, una licencia, una
falta. Se cargan todas en la aplicación **Novedades**, menú **Novedades**.

:::{note}
Las vacaciones se cargan igual, con algunas reglas propias: ver [Cargar vacaciones](vacaciones-cargar.md). Llegadas
tarde, salidas anticipadas y fichadas faltantes no son novedades: salen del reloj y se resuelven en el
[Control de fichadas](../asistencias/control.md).
:::

## Tipos de novedad

| Código | Novedad | Se carga en |
|---|---|---|
| VAC | Vacaciones LCT | Días corridos |
| ENF | Ausencia por enfermedad | Días |
| ART | Accidente laboral (ART) | Días |
| PERM_MED | Permiso médico | Horas |
| LIC_ESP | Licencia especial | Días |
| SUSP | Suspensión | Días |
| FALTA | Falta injustificada | Días |
| CAPAC | Capacitación | Horas |

- Piden certificado: ENF, ART y PERM_MED.
- Cuentan para el ausentismo: todos menos VAC y CAPAC.

RR. HH. puede crear tipos nuevos y cambiar estos. Ver
[Configurar las novedades y los feriados](../../administracion/novedades.md#tipos-de-novedad).

## Cargar una novedad

1. Entrar a **Novedades ‣ Novedades** y hacer clic en **Nuevo**.
2. Elegir el **Colaborador**, por nombre o legajo, y el **Tipo de novedad**.
3. Cargar las fechas (o las horas, si el tipo es por horas).
4. Escribir las **Observaciones**.
5. Si el tipo pide certificado, adjuntarlo en **Adjuntar archivo**.
6. Guardar, o **Guardar y nuevo** para cargar la siguiente: el formulario vuelve vacío.

La novedad queda aprobada al guardar: no hace falta que nadie la valide. Queda registrado quién la cargó
y cuándo.

Una novedad se puede cargar **antes** de la ausencia (aviso previo) o **después**. En los dos casos el control
de fichadas la toma. También se crea sola cuando se
[regulariza una ausencia](../asistencias/ausencias.md) desde fichadas.

:::{important}
Un tipo puede tener un tope de días por novedad. Si la novedad lo supera, Odoo no deja guardarla.
:::

## Buscar una novedad

La lista de **Novedades** muestra todo, vacaciones incluidas. A la izquierda se elige la **empresa**, el **tipo** y el
**sector**. Los filtros **Vacaciones** y **Todo menos vacaciones** están en la flecha de la barra de búsqueda.

Para ver quién tiene algo vigente en una fecha está **Novedades ‣ Novedades por día**, que también filtra por tipo.

## Cargar varias novedades a la vez

Desde la lista de novedades, el engranaje al lado del título tiene **Importar registros**: permite subir un Excel o CSV con varias novedades
a la vez.

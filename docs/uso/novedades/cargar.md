# Cargar una novedad

Una novedad es un registro con persona, tipo, fechas y descripción: una enfermedad, una licencia, una falta.
Se cargan en la aplicación **Novedades**, menú **Novedades**.

:::{note}
Las vacaciones tienen su propio menú: ver [Cargar vacaciones](vacaciones-cargar.md). Llegadas tarde, salidas
anticipadas y fichadas faltantes no son novedades: salen del reloj y se resuelven en el
[Control de fichadas](../asistencias/control.md).
:::

## Tipos de novedad

| Código | Novedad | Se carga en |
|---|---|---|
| ENF | Ausencia por enfermedad | Días |
| ART | Accidente laboral (ART) | Días |
| PERM_MED | Permiso médico | Horas |
| LIC_ESP | Licencia especial | Días |
| SUSP | Suspensión | Días |
| FALTA | Falta injustificada | Días |
| CAPAC | Capacitación | Horas |

- Piden certificado: ENF, ART y PERM_MED.
- Cuentan para el ausentismo: todos menos CAPAC.
- Las vacaciones son otro tipo más (*Vacaciones LCT*), pero se manejan desde su menú.

RR. HH. puede crear tipos nuevos y cambiar estos. Ver
[Configurar las novedades y los feriados](../../administracion/novedades.md#tipos-de-novedad).

## Cargar una novedad

1. Entrar a **Novedades ‣ Novedades** y hacer clic en **Nuevo**.
2. Elegir el **Empleado** y el **Tipo de permiso**.
3. Cargar las fechas (o las horas, si el tipo es por horas).
4. Escribir la **Descripción**.
5. Si el tipo pide certificado, adjuntarlo en **Adjuntar archivo**.
6. Guardar.

La novedad queda aprobada al guardar: no hace falta que nadie la valide. Queda registrado quién la cargó
y cuándo.

Una novedad se puede cargar **antes** de la ausencia (aviso previo) o **después**. En los dos casos el control
de fichadas la toma. También se crea sola cuando se
[regulariza una ausencia](../asistencias/ausencias.md) desde fichadas.

:::{important}
Un tipo puede tener un tope de días por novedad. Si la novedad lo supera, Odoo no deja guardarla.
:::

## Cargar varias novedades a la vez

Desde la lista de novedades, **Acción ‣ Importar registros** permite subir un Excel o CSV con varias novedades
a la vez.

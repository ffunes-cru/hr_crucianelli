# Novedades

Las novedades se cargan en la aplicación **Novedades**, menú **Novedades**. Cada novedad es un registro con
persona, tipo, fechas y descripción. Las vacaciones tienen su propio menú: ver [Vacaciones](vacaciones.md).

Llegadas tarde, salidas anticipadas y fichadas faltantes no son novedades: salen del reloj y se resuelven en
el [Control de fichadas](fichadas.md).

## Tipos de novedad

| Código | Novedad | Se carga en | Pide certificado | Cuenta para el ausentismo |
|---|---|---|---|---|
| ENF | Ausencia por enfermedad | Días | Sí | Sí |
| ART | Accidente laboral (ART) | Días | Sí | Sí |
| PERM_MED | Permiso médico | Horas | Sí | Sí |
| LIC_ESP | Licencia especial | Días | No | Sí |
| SUSP | Suspensión | Días | No | Sí |
| FALTA | Falta injustificada | Días | No | Sí |
| CAPAC | Capacitación | Horas | No | No |

Las vacaciones son otro tipo más (*Vacaciones LCT*), pero se manejan desde su menú. RR. HH. puede crear tipos nuevos y cambiar estos. Ver [Configuración](configuracion.md#tipos-de-novedad).

## Cargar una novedad

1. Entrá a **Novedades › Novedades** y apretá **Nuevo**.
2. Elegí el **Empleado** y el **Tipo de permiso**.
3. Cargá las fechas (o las horas, si el tipo es por horas).
4. Escribí la **Descripción**.
5. Si el tipo pide certificado, adjuntalo en **Adjuntar archivo**.
6. Guardá.

La novedad queda **aprobada al guardar**: no hace falta que nadie la valide. Queda registrado quién la cargó
y cuándo.

Una novedad se puede cargar **antes** de la ausencia (aviso previo) o **después**. En los dos casos el control
de fichadas la toma. También se crea sola cuando se regulariza una ausencia desde fichadas.

## Certificados

Cada tipo que pide certificado tiene un plazo para presentarlo (48 horas por defecto, desde el inicio de la
ausencia).

- Pasado el plazo sin ningún archivo adjunto, la novedad muestra un aviso.
- El filtro **Certificado vencido** lista todas las que están en esa situación.
- Es solo un aviso: la novedad sigue vigente hasta que RR. HH. decida.

Si el certificado no llega, el botón **Pasar a injustificada** rechaza la novedad y crea una *Falta
injustificada* por las mismas fechas. Si llega tarde, alcanza con adjuntarlo: el aviso desaparece.

## Tope de días

Un tipo puede tener un tope de días por novedad. Si la novedad lo supera, Odoo no deja guardarla.

## Carga masiva

Desde la lista de novedades, **Acción › Importar registros** permite subir un Excel o CSV con varias novedades
a la vez.

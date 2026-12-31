# Registrar el aviso de vacaciones

Las vacaciones se avisan con al menos **45 días** de anticipación (artículo 154 de la LCT). En cada una se registra
qué día se avisó y Odoo calcula si fue en término. Odoo no le manda el aviso a la persona.

## Avisar a varias personas

1. Entrar a **Novedades ‣ Novedades**. El filtro **Vacaciones sin aviso** deja solo las que
   faltan.
2. Tildar las que se avisaron. Arriba aparece el botón **Registrar aviso**, que solo sale con vacaciones.
3. Hacer clic en **Registrar aviso**, elegir el día y hacer clic en **Registrar**.

![Dos vacaciones tildadas y el botón Registrar aviso](../../_static/img/vacaciones-aviso.png)

Antes de registrar, Odoo dice cuántas quedan con menos de 45 días.

## Avisar a una sola

Abrir las vacaciones y completar **Avisado el**. Mientras está vacío, **Avisar hasta** muestra el último día para
hacerlo en término.

## Cómo se lee

| Aviso | Qué significa |
|---|---|
| En término | Se avisó con 45 días o más |
| Menos de 45 días | Se avisó, pero tarde |
| Sin aviso | Todavía no se registró |

:::{important}
Si después cambia el primer día de las vacaciones, el aviso se borra, porque era por otra fecha. Hay que avisar de
nuevo. El aviso anterior queda en el historial.
:::

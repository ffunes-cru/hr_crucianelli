# Qué probar

Pruebas cortas para confirmar que cada cosa funciona como la necesita RR. HH. Se pueden hacer en cualquier orden y de
a pocas. Si es la primera vez en Odoo, leer antes [Primeros pasos](primeros-pasos.md).

## Antes de empezar

- Hacer las pruebas con una **persona inventada**, creada para eso. Lo que se carga queda guardado.
- Lo importante es que **se pueda trabajar**: que esté el dato, que la cuenta dé bien y que cada uno vea lo que le
  toca. Los colores y la disposición se ajustan después, todo junto.
- La columna «Tiene que pasar» dice cuándo la prueba salió bien. Si pasa otra cosa,
  [avisar](#cómo-avisar-que-algo-no-anda).

## RR. HH.: el día a día

| | Probar | Tiene que pasar | Guía |
|---|---|---|---|
| 1 | Crear una persona con legajo, CUIL y fecha de ingreso | Queda guardada. Con un legajo repetido o un CUIL mal escrito no deja guardar | [Ver](uso/empleados/legajo-cuil.md) |
| 2 | Cargar una novedad y seguir con otra usando **Guardar y nuevo** | La primera queda **Aprobada** y el formulario vuelve vacío | [Ver](uso/novedades/cargar.md) |
| 3 | Cargar vacaciones desde **Novedades**, eligiendo el tipo **Vacaciones LCT** | Quedan **Aprobadas** y el saldo baja esos días | [Ver](uso/novedades/vacaciones-cargar.md) |
| 4 | Cambiar las fechas de esas vacaciones | El saldo se corrige solo | [Ver](uso/novedades/vacaciones-saldos.md) |
| 5 | En la misma lista, tildar varias vacaciones y hacer clic en **Registrar aviso** | Cada una dice si fue en término o con menos de 45 días | [Ver](uso/novedades/vacaciones-aviso.md) |
| 6 | Abrir el cronograma y pasar de mes | Se ve quién falta cada día y cuántos por sector | [Ver](uso/novedades/vacaciones-cronograma.md) |
| 7 | Registrar una baja con fecha futura desde la lista de empleados | La persona sigue activa, con el aviso en su ficha | [Ver](uso/empleados/egresos-cargar.md) |
| 8 | Anular esa baja | El aviso desaparece | [Ver](uso/empleados/egresos-modificar.md) |
| 9 | Abrir un puesto y hacer clic en **Personas asignadas** | Están quienes lo tienen como principal o como secundario vigente | [Ver](uso/empleados/puestos-secundarios.md) |

## RR. HH.: cierre de fábrica

Usar **personas inventadas** y excluir a todos los demás sectores.

| | Probar | Tiene que pasar | Guía |
|---|---|---|---|
| 25 | Crear un cierre y hacer clic en **Calcular** | Todos terminan el mismo día y el primero depende de sus días. No se cargó nada | [Ver](uso/novedades/vacaciones-cierre.md) |
| 26 | Hacer clic en **Cargar vacaciones** | Quedan **Aprobadas** y el saldo en 0. Quien ya se había tomado días está en **Para revisar** | [Ver](uso/novedades/vacaciones-cierre.md) |
| 27 | Cambiar el último día, calcular y cargar de nuevo | Se corren las fechas, sin duplicar | [Ver](uso/novedades/vacaciones-cierre.md) |

## RR. HH.: fichadas

| | Probar | Tiene que pasar | Guía |
|---|---|---|---|
| 10 | Cargar la hora que falta en un día con una sola fichada | El día deja de estar por regularizar y **No fichó** queda tildado | [Ver](uso/asistencias/fichadas.md) |
| 11 | Crear una asistencia a mano y tildar **No fichó** | La persona suma una vez en la consulta | [Ver](uso/asistencias/no-ficho.md) |
| 12 | Abrir **Novedades y fichadas** y elegir un mes | Cuántas veces no fichó, llegó tarde o tuvo una novedad cada persona | [Ver](uso/asistencias/no-ficho.md) |
| 13 | Regularizar una ausencia como justificada y otra como no justificada | Cada una crea su novedad | [Ver](uso/asistencias/ausencias.md) |

## Capacitaciones

Hacen falta dos usuarios: el **Coordinador de Capacitación** y alguien de **Dirección**.

| | Quién | Probar | Tiene que pasar | Guía |
|---|---|---|---|---|
| 14 | Coordinador | Armar un programa con dos cursos y pedir la aprobación | A Dirección le aparece una actividad | [Ver](uso/capacitaciones/programa.md) |
| 15 | Coordinador | Empezar un curso antes de que lo aprueben | Odoo no deja | [Ver](uso/capacitaciones/programa.md) |
| 16 | Dirección | Aprobar el programa | Los cursos quedan aprobados, con quién y cuándo | [Ver](uso/capacitaciones/programa.md) |
| 17 | Coordinador | Cambiar la fecha de un curso | Pide el motivo y lo guarda | [Ver](uso/capacitaciones/programa.md) |
| 18 | Coordinador | Dictar un curso de punta a punta, con asistencia y resultados | Queda **Finalizado** | [Ver](uso/capacitaciones/dictar.md) |
| 19 | Responsable de sector | Medir la eficacia de ese curso | El resultado aparece en el curso y RR. HH. lo puede cerrar | [Ver](uso/capacitaciones/eficacia.md) |

## Polivalencia

| | Quién | Probar | Tiene que pasar | Guía |
|---|---|---|---|---|
| 20 | RR. HH. | Armar un equipo con gente de dos sectores y un responsable | Cada persona sigue en su sector | [Ver](uso/polivalencia/equipos.md) |
| 21 | RR. HH. | Cambiar un nivel en la matriz | Cambia la celda y el total de abajo | [Ver](uso/polivalencia/matriz.md) |
| 22 | Responsable de equipo | Abrir la matriz con su usuario | Ve solo a su equipo y no se puede calificar a sí mismo | [Ver](uso/polivalencia/matriz.md) |

## Que cada uno vea lo suyo

| | Quién | Probar | Tiene que pasar |
|---|---|---|---|
| 23 | RR. HH. sin rol de Administrador | Abrir la ficha de una persona | Ve legajo, CUIL y fecha de ingreso, y **no ve el sueldo** |
| 24 | Responsable de sector | Entrar a **Empleados** | Ve nombres y puestos, sin CUIL, y el control de fichadas de sus sectores |

## Cómo avisar que algo no anda

Con estos datos se puede repetir el problema:

1. El **número de la prueba** o el menú donde pasó.
2. Con qué **rol** se entró.
3. Qué se hizo, qué se esperaba y qué pasó. Si Odoo mostró un mensaje, copiarlo.

:::{warning}
No poner nombres, legajos, CUIL ni certificados en el aviso, tampoco en las capturas: los pedidos de GitHub son
**públicos**. Si el problema solo pasa con una persona real, decirlo sin nombrarla.
:::

## Lo que todavía no está

- Cargar vacaciones a un grupo con fechas fijas, por fuera del cierre de fábrica.
- Traspaso de capacitaciones, evaluaciones y organigramas de la aplicación anterior.

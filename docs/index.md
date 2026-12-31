# Gestión de Personas en Odoo

Guía de uso para RR. HH., Dirección y los responsables.

- **¿Primera vez en Odoo?** Empezar por [Primeros pasos](primeros-pasos.md).
- **¿Van a probarlo?** La lista está en [Qué probar](que-probar.md).

## ¿Qué necesito hacer?

| Quiero… | Ir a |
|---|---|
| Dar de alta a una persona o buscar su legajo | [Legajo, CUIL y fecha de ingreso](uso/empleados/legajo-cuil.md) |
| Registrar una baja | [Registrar una baja](uso/empleados/egresos-cargar.md) |
| Cargar una enfermedad, licencia o falta | [Cargar una novedad](uso/novedades/cargar.md) |
| Cargar vacaciones | [Cargar vacaciones](uso/novedades/vacaciones-cargar.md) |
| Cargar las vacaciones del cierre de fábrica | [Cierre de fábrica](uso/novedades/vacaciones-cierre.md) |
| Saber cuántos días le quedan a alguien | [Saldos de vacaciones](uso/novedades/vacaciones-saldos.md) |
| Ver quién está de vacaciones | [Cronograma de vacaciones](uso/novedades/vacaciones-cronograma.md) |
| Registrar que se avisaron las vacaciones | [Aviso de vacaciones](uso/novedades/vacaciones-aviso.md) |
| Resolver una ausencia o una llegada tarde | [Ausencias](uso/asistencias/ausencias.md) y [llegadas tarde](uso/asistencias/tardanzas.md) |
| Corregir una fichada, o ver cuántas veces alguien no fichó | [Corregir](uso/asistencias/fichadas.md) y [no fichó](uso/asistencias/no-ficho.md) |
| Armar el programa anual de cursos | [Programa anual](uso/capacitaciones/programa.md) |
| Dictar un curso y medir si sirvió | [Dictar](uso/capacitaciones/dictar.md) y [eficacia](uso/capacitaciones/eficacia.md) |
| Ver o cambiar la polivalencia | [Matriz F09-07](uso/polivalencia/matriz.md) y [equipos](uso/polivalencia/equipos.md) |

## Cómo se conectan

1. El **reloj** manda las fichadas a Asistencias.
2. Cada día se compara lo fichado contra el horario de la persona. Lo que no cierra es una **irregularidad**.
3. Una **ausencia** se regulariza con una **novedad**: la que ya estaba cargada, o una nueva que se crea al
   regularizar.
4. Los **indicadores** y la liquidación leen las novedades y las horas fichadas.

## Quién hace qué

| Rol | Qué puede hacer |
|---|---|
| Administrador | Todo, en todas las empresas, incluidos los sueldos y la configuración |
| Gestión RR. HH. | Fichas con legajo, CUIL y fecha de ingreso, sin el sueldo; egresos, novedades y regularización de fichadas |
| Gestión de novedades | Cargar novedades y vacaciones de su empresa |
| Coordinador de Capacitación | Armar el programa anual, dictar los cursos y cargar los resultados |
| Dirección | Aprobar el programa anual y los cursos que se agregan |
| Responsable de equipo | Ver y calificar a los integrantes de su equipo |
| Responsable de sector | Ver a la gente de sus sectores y su control de fichadas, sin datos privados. Editar los puestos secundarios de sus sectores |

Cada usuario ve solo las empresas a las que tiene acceso. Arriba a la derecha se elige con qué empresas se
trabaja en ese momento.

```{toctree}
:hidden:
:caption: Para empezar

primeros-pasos
que-probar
```

```{toctree}
:hidden:
:caption: 'Uso: Empleados'

uso/empleados/legajo-cuil
uso/empleados/sectores
uso/empleados/puestos-secundarios
uso/empleados/egresos-cargar
uso/empleados/egresos-modificar
```

```{toctree}
:hidden:
:caption: 'Uso: Asistencias'

uso/asistencias/control
uso/asistencias/ausencias
uso/asistencias/tardanzas
uso/asistencias/fichadas
uso/asistencias/no-ficho
```

```{toctree}
:hidden:
:caption: 'Uso: Novedades'

uso/novedades/cargar
uso/novedades/certificados
uso/novedades/vacaciones-asignar
uso/novedades/vacaciones-cargar
uso/novedades/vacaciones-cierre
uso/novedades/vacaciones-saldos
uso/novedades/vacaciones-aviso
uso/novedades/vacaciones-cronograma
```

```{toctree}
:hidden:
:caption: 'Uso: Capacitaciones'

uso/capacitaciones/programa
uso/capacitaciones/dictar
uso/capacitaciones/eficacia
```

```{toctree}
:hidden:
:caption: 'Uso: Polivalencia'

uso/polivalencia/equipos
uso/polivalencia/matriz
```

```{toctree}
:hidden:
:caption: 'Uso: Indicadores'

uso/indicadores/ausentismo
uso/indicadores/rotacion
```

```{toctree}
:hidden:
:caption: Administración

administracion/responsables-sector
administracion/novedades
administracion/fichadas
administracion/motivos-salida
```

```{toctree}
:hidden:
:caption: Desarrollo

codigo/index
```

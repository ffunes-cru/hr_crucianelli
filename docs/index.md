# Gestión de Personas en Odoo

Guía de uso para RR. HH. Explica cómo hacer cada tarea en Odoo, en el orden en que aparecen en el día a día.

:::{note}
Los menús están escritos como se ven en pantalla, en castellano.
:::

## Qué hay en cada aplicación

| Aplicación | Para qué se usa | Página |
|---|---|---|
| **Empleados** | Ficha de cada persona, sectores, puestos y egresos | [Padrón](padron.md), [Egresos](egresos.md) |
| **Asistencias** | Fichadas del reloj y control de irregularidades | [Control de fichadas](fichadas.md) |
| **Novedades** | Novedades (enfermedad, licencias, faltas) y vacaciones, cada una en su menú | [Novedades](novedades.md), [Vacaciones](vacaciones.md) |

## Cómo se conectan

1. El **reloj** manda las fichadas a Asistencias.
2. Cada día se compara lo fichado contra el horario de la persona. Lo que no cierra es una **irregularidad**.
3. Una **ausencia** se regulariza con una **novedad**: la que ya estaba cargada, o una nueva que se crea al
   regularizar.
4. Los **indicadores** y la liquidación leen las novedades y las horas fichadas.

## Quién hace qué

| Rol | Qué puede hacer |
|---|---|
| Administrador | Todo, en todas las empresas, incluida la configuración |
| Gestión RR. HH. | Fichas completas con legajo y CUIL, egresos, novedades y regularización de fichadas |
| Gestión de novedades | Cargar novedades y vacaciones de su empresa |
| Responsable de sector | Ver a la gente de sus sectores y su control de fichadas, sin datos privados. Editar los puestos secundarios de sus sectores |

Cada usuario ve solo las empresas a las que tiene acceso. Arriba a la derecha se elige con qué empresas se
trabaja en ese momento.

## Búsquedas que sirven en todas las listas

- En la barra de búsqueda se puede escribir el **número de legajo**.
- **Filtros** acota la lista; **Agrupar por** la ordena por sector, estado, tipo o fecha.
- Una búsqueda que se usa seguido se guarda con **Favoritos › Guardar búsqueda actual**.

```{toctree}
:hidden:
:caption: Guía de RR. HH.

padron
fichadas
novedades
vacaciones
egresos
indicadores
```

```{toctree}
:hidden:
:caption: Administración

configuracion
```

```{toctree}
:hidden:
:caption: Desarrollo

codigo/index
```

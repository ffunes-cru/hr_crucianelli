# Actualizar fichas con el CSV de la app

1. En la app, abrí **Nómina de Personal**, seleccioná las empresas que querés revisar y elegí **Exportar CSV**.
2. En Odoo, habilitá esas empresas y abrí **Empleados**. En la vista de lista, elegí **Importar nómina** con el perfil de administrador de RR. HH.
3. Subí el CSV y elegí **Ver vista previa**. Revisá los valores anteriores y nuevos, y el motivo de cada omisión.
4. Elegí **Aplicar cambios** para confirmar las actualizaciones que muestra la vista previa.

La clave es **empresa + legajo**. El prefijo **F** de los legajos de FERTEC se traduce al número de Odoo.
El CSV puede actualizar colaborador, sector, correo, fecha de ingreso, DNI, CUIL y fecha de nacimiento.
Las celdas vacías conservan el valor de Odoo. Si el DNI o CUIL difiere de un dato que la ficha ya tiene cargado,
revisá esa ficha antes de actualizarla. Las filas duplicadas, las filas sin ficha activa y las que tienen un
estado distinto de Activo se muestran como omitidas. Los puestos se gestionan desde **Puestos** y las bajas
desde **Egresos**. Si alguien modifica un dato revisado antes de confirmar, generá otra vista previa.

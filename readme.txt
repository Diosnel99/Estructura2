# Todo el proceso completo
python main.py

# Solo bi_compra_venta automático (últimos 7 días)
python main.py --proceso compra_venta

# Solo bi_compra_venta manual
python main.py --proceso compra_venta --modo manual --fecha_desde 2024-01-01 --fecha_hasta 2024-01-31

# Solo tablas completas
python main.py --proceso tablas

# Solo una tabla específica
python main.py --proceso tablas --tabla bi_productos

# Solo archivos Excel
python main.py --proceso excel


-------------------------------asientos------------------------------
# Recargar últimos 30 días (por defecto)
python main.py --proceso asientos

# Recargar últimos 7 días
python main.py --proceso asientos --dias 7

# Recargar rango específico
python main.py --proceso asientos --modo manual --fecha_desde 2025-01-01 --fecha_hasta 2025-01-31


------------------------------Excels----------------------------------
# Archivo en carpeta Excel configurada
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --solo-ddl

# Archivo en otra ubicación
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --ruta "C:\ruta\completa\archivo.xlsx" --solo-ddl

# Crear tabla (te pregunta confirmación)
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla"

# Crear tabla Y cargar datos inmediatamente:
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --cargar-datos

# Por nombre de hoja
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --hoja "Datos"

# Por índice (0 = primera hoja, 1 = segunda, etc.)
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --hoja 0

# Saltar primera fila
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --skiprows 1

# Saltar primeras 2 filas
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --skiprows 2

# Sin columnas de auditoría
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --sin-auditoria

# Especificar schema diferente
python crear_tabla_desde_excel.py "archivo.xlsx" "nombre_tabla" --schema dw

#funciona
python crear_tabla_desde_excel.py "Esqueleto contable.xlsx" "esqueleto_contable" --ruta "\\192.168.30.58\Compartir Archivos\Esqueleto contable.xlsx" --hoja "esqueleto" --cargar-datos
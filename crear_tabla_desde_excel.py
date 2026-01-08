# =================================================================
# crear_tabla_desde_excel.py - Crear tabla PostgreSQL desde Excel
# =================================================================

import pandas as pd
import psycopg2
import os
import argparse
from datetime import datetime
from config import POSTGRES_CONFIG, EXCEL_FOLDER, STG_SCHEMA

def inferir_tipo_postgres(serie):
    """Infiere el tipo de dato de PostgreSQL a partir de una serie de pandas"""
    dtype = serie.dtype
    
    # Eliminar valores nulos para análisis
    serie_limpia = serie.dropna()
    
    if len(serie_limpia) == 0:
        return "TEXT"
    
    if dtype == 'int64':
        # Verificar si los valores superan el rango de INTEGER
        max_val = serie_limpia.max()
        min_val = serie_limpia.min()
        
        # Rango de INTEGER en PostgreSQL: -2147483648 a 2147483647
        if min_val >= -2147483648 and max_val <= 2147483647:
            return "INTEGER"
        else:
            return "BIGINT"
    elif dtype == 'float64':
        return "NUMERIC"
    elif dtype == 'bool':
        return "BOOLEAN"
    elif dtype == 'datetime64[ns]':
        return "TIMESTAMP"
    elif pd.api.types.is_datetime64_any_dtype(dtype):
        return "DATE"
    else:
        # Para strings, verificar longitud máxima
        max_len = serie_limpia.astype(str).str.len().max()
        if max_len > 255:
            return "TEXT"
        else:
            return "TEXT"

def generar_ddl(df, nombre_tabla, schema='stg', agregar_auditoria=True):
    """Genera el DDL para crear la tabla en PostgreSQL"""
    columnas = []
    
    for col in df.columns:
        tipo_pg = inferir_tipo_postgres(df[col])
        # Limpiar nombre de columna (quitar espacios, caracteres especiales)
        col_limpio = col.strip().replace(' ', '_').replace('-', '_')
        columnas.append(f'    "{col_limpio}" {tipo_pg}')
    
    # Agregar columnas de auditoría si se solicita
    if agregar_auditoria:
        columnas.append('    src_filename TEXT NOT NULL')
        columnas.append('    src_rownum INTEGER NOT NULL')
        columnas.append('    load_ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP')
    
    # Calcular fecha fuera del f-string para evitar problemas con backslashes
    fecha_actual = datetime.now()
    fecha_str = fecha_actual.strftime('%Y-%m-%d %H:%M:%S')
    
    # Unir columnas fuera del f-string
    columnas_sql = ',\n'.join(columnas)
    
    ddl = f"""
-- Tabla generada automáticamente desde Excel
-- Fecha: {fecha_str}

CREATE TABLE {schema}.{nombre_tabla} (
{columnas_sql}
);

-- Índice en timestamp de carga
CREATE INDEX idx_{nombre_tabla}_load_ts ON {schema}.{nombre_tabla}(load_ts);
"""
    
    return ddl

def crear_tabla(ddl):
    """Ejecuta el DDL en PostgreSQL"""
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        cursor = conn.cursor()
        cursor.execute(ddl)
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"ERROR creando tabla: {e}")
        return False

def mapear_columnas(df_original):
    """Crea un mapeo entre nombres originales y nombres limpios"""
    mapeo = {}
    for col in df_original.columns:
        col_limpio = col.strip().replace(' ', '_').replace('-', '_')
        mapeo[col] = col_limpio
    return mapeo

def main():
    parser = argparse.ArgumentParser(description='Crear tabla PostgreSQL desde archivo Excel')
    parser.add_argument('archivo', type=str, help='Nombre del archivo Excel')
    parser.add_argument('nombre_tabla', type=str, help='Nombre de la tabla a crear (sin prefijo xlsx_)')
    parser.add_argument('--ruta', type=str, help='Ruta completa al archivo (si no está en carpeta Excel)')
    parser.add_argument('--hoja', type=str, default=0, help='Nombre o índice de hoja (default: primera hoja)')
    parser.add_argument('--skiprows', type=int, default=0, help='Filas a saltar al inicio')
    parser.add_argument('--schema', type=str, default='stg', help='Schema donde crear la tabla (default: stg)')
    parser.add_argument('--sin-auditoria', action='store_true', help='No agregar columnas de auditoría')
    parser.add_argument('--solo-ddl', action='store_true', help='Solo generar DDL sin crear tabla')
    parser.add_argument('--cargar-datos', action='store_true', help='Cargar datos después de crear tabla')
    
    args = parser.parse_args()
    
    # Construir path completo
    if args.ruta:
        # Si se especifica ruta, usarla directamente
        archivo_path = args.ruta
    else:
        # Si no, buscar en carpeta Excel configurada
        archivo_path = os.path.join(EXCEL_FOLDER, args.archivo)
    
    if not os.path.exists(archivo_path):
        print(f"ERROR: Archivo no encontrado: {archivo_path}")
        return
    
    print(f"\n{'='*60}")
    print(f"CREAR TABLA DESDE EXCEL")
    print(f"{'='*60}")
    print(f"Archivo: {args.archivo}")
    print(f"Tabla: {args.schema}.xlsx_{args.nombre_tabla}")
    print(f"Hoja: {args.hoja}")
    print(f"{'='*60}\n")
    
    try:
        # Leer Excel
        print("1. Leyendo archivo Excel...")
        
        hoja = args.hoja
        try:
            hoja = int(hoja)
        except:
            pass  # Si no es número, usar como nombre de hoja
        
        df = pd.read_excel(archivo_path, sheet_name=hoja, skiprows=args.skiprows)
        
        # Limpiar columnas "Unnamed"
        unnamed_cols = [col for col in df.columns if 'Unnamed:' in str(col)]
        if unnamed_cols:
            df = df.drop(columns=unnamed_cols)
            print(f"   - Columnas 'Unnamed' eliminadas: {len(unnamed_cols)}")
        
        # Eliminar filas completamente vacías
        df_original = df.copy()
        df = df.dropna(how='all')
        
        print(f"   OK - {len(df)} filas, {len(df.columns)} columnas")
        print(f"   Columnas: {list(df.columns)}")
        
        # Generar DDL
        print("\n2. Generando DDL...")
        nombre_tabla_completo = f"xlsx_{args.nombre_tabla}"
        ddl = generar_ddl(df, nombre_tabla_completo, args.schema, not args.sin_auditoria)
        
        print("\n" + "="*60)
        print("DDL GENERADO:")
        print("="*60)
        print(ddl)
        print("="*60)
        
        # Guardar DDL en archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        ddl_filename = f"ddl_{nombre_tabla_completo}_{timestamp}.sql"
        with open(ddl_filename, 'w', encoding='utf-8') as f:
            f.write(ddl)
        print(f"\nDDL guardado en: {ddl_filename}")
        
        if args.solo_ddl:
            print("\nModo solo-ddl: No se creó la tabla.")
            print("Ejecuta el DDL manualmente en PostgreSQL cuando estés listo.")
            return
        
        # Crear tabla
        print("\n3. Creando tabla en PostgreSQL...")
        respuesta = input("   ¿Crear la tabla ahora? (s/n): ").lower().strip()
        
        if respuesta == 's':
            if crear_tabla(ddl):
                print("   OK - Tabla creada exitosamente")
                
                # Cargar datos si se solicita
                if args.cargar_datos:
                    print("\n4. Cargando datos...")
                    from etl_excel import ETLExcel
                    
                    # Crear configuración temporal
                    config = {
                        'archivo': args.archivo,
                        'hoja': args.hoja,
                        'skiprows': args.skiprows,
                        'usecols': None,
                        'columnas_esperadas': None,
                        'detectar_columnas_vacias': True
                    }
                    
                    etl = ETLExcel()
                    # Agregar configuración temporal
                    etl.config_archivos[nombre_tabla_completo] = config
                    
                    # ESTABLECER CONEXIÓN ANTES DE PROCESAR
                    if not etl.connect_postgres():
                        print("   ERROR - No se pudo conectar a PostgreSQL")
                        return
                    
                    if etl.procesar_archivo_excel(nombre_tabla_completo):
                        print("   OK - Datos cargados exitosamente")
                    else:
                        print("   ERROR - Falló la carga de datos")
                    
                    # CERRAR CONEXIONES
                    etl.close_connections()
            else:
                print("   ERROR - No se pudo crear la tabla")
        else:
            print("   Tabla no creada. Puedes ejecutar el DDL manualmente.")
        
        # Mostrar mapeo de columnas
        mapeo = mapear_columnas(df_original)
        print("\n" + "="*60)
        print("MAPEO DE COLUMNAS (Original -> PostgreSQL):")
        print("="*60)
        for orig, limpio in mapeo.items():
            if orig != limpio:
                print(f"  {orig} -> {limpio}")
        
        # Generar configuración para etl_excel.py
        print("\n" + "="*60)
        print("CONFIGURACION PARA etl_excel.py:")
        print("="*60)
        
        config_dict = {
            'archivo': args.archivo,
            'hoja': args.hoja,
            'skiprows': args.skiprows,
            'usecols': None,
            'columnas_esperadas': list(mapeo.values()),
            'detectar_columnas_vacias': True
        }
        
        print(f"'{nombre_tabla_completo}': {{")
        for key, value in config_dict.items():
            if isinstance(value, str):
                print(f"    '{key}': '{value}',")
            else:
                print(f"    '{key}': {value},")
        print("},")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
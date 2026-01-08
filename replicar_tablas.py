import pyodbc
import psycopg2

# ===== CREDENCIALES =====
SQL_SERVER = {
    'server': '192.168.30.8,1402',
    'database': 'pegasus',
    'username': 'consulta',
    'password': '123consulta',
    'driver': '{ODBC Driver 17 for SQL Server}'
}

POSTGRES = {
    'host': '10.168.100.36',
    'port': '5432',
    'database': 'postgres',
    'user': 'postgres',
    'password': 'admin123'
}

# Esquema destino en PostgreSQL (puedes cambiarlo)
ESQUEMA_DESTINO = 'stg'

# ===== TABLAS A REPLICAR =====
# Si la lista está vacía [], replica TODAS las tablas/vistas
# Si tiene nombres, replica solo esas tablas/vistas
TABLAS_A_REPLICAR = [
    'vi_pcv',

]

# ===== TIPO DE OBJETO A REPLICAR =====
# 'TABLES' = Solo tablas
# 'VIEWS' = Solo vistas
# 'BOTH' = Tablas y vistas
TIPO_OBJETO = 'VIEWS'

# ===== FUNCIONES =====
def conectar_sql_server():
    conn_str = f"DRIVER={SQL_SERVER['driver']};SERVER={SQL_SERVER['server']};DATABASE={SQL_SERVER['database']};UID={SQL_SERVER['username']};PWD={SQL_SERVER['password']}"
    return pyodbc.connect(conn_str)

def conectar_postgres():
    return psycopg2.connect(**POSTGRES)

def obtener_tablas_sql_server(cursor):
    """Obtiene todas las tablas/vistas según configuración"""
    if TIPO_OBJETO == 'TABLES':
        tipo_where = "TABLE_TYPE = 'BASE TABLE'"
        tipo_texto = "tablas"
    elif TIPO_OBJETO == 'VIEWS':
        tipo_where = "TABLE_TYPE = 'VIEW'"
        tipo_texto = "vistas"
    else:  # BOTH
        tipo_where = "TABLE_TYPE IN ('BASE TABLE', 'VIEW')"
        tipo_texto = "tablas y vistas"
    
    cursor.execute(f"""
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE {tipo_where}
        AND TABLE_SCHEMA = 'dbo'
        ORDER BY TABLE_NAME
    """)
    return [row[0] for row in cursor.fetchall()], tipo_texto

def obtener_columnas_sql_server(cursor, tabla):
    """Obtiene las columnas de una tabla con sus tipos de datos"""
    cursor.execute(f"""
        SELECT 
            COLUMN_NAME,
            DATA_TYPE,
            CHARACTER_MAXIMUM_LENGTH,
            IS_NULLABLE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = '{tabla}'
        ORDER BY ORDINAL_POSITION
    """)
    return cursor.fetchall()

def mapear_tipo_dato(tipo_sql, longitud):
    """Mapea tipos de SQL Server a PostgreSQL"""
    mapeo = {
        'int': 'INTEGER',
        'bigint': 'BIGINT',
        'smallint': 'SMALLINT',
        'tinyint': 'SMALLINT',
        'bit': 'BOOLEAN',
        'decimal': 'DECIMAL',
        'numeric': 'NUMERIC',
        'money': 'NUMERIC(19,4)',
        'smallmoney': 'NUMERIC(10,4)',
        'float': 'DOUBLE PRECISION',
        'real': 'REAL',
        'datetime': 'TIMESTAMP',
        'datetime2': 'TIMESTAMP',
        'smalldatetime': 'TIMESTAMP',
        'date': 'DATE',
        'time': 'TIME',
        'char': f'CHAR({longitud})' if longitud else 'CHAR(1)',
        'varchar': f'VARCHAR({longitud})' if longitud and longitud > 0 else 'VARCHAR(255)',
        'nvarchar': f'VARCHAR({longitud})' if longitud and longitud > 0 else 'VARCHAR(255)',
        'nchar': f'CHAR({longitud})' if longitud else 'CHAR(1)',
        'text': 'TEXT',
        'ntext': 'TEXT',
        'image': 'BYTEA',
        'varbinary': 'BYTEA',
        'uniqueidentifier': 'UUID'
    }
    return mapeo.get(tipo_sql.lower(), 'TEXT')

def crear_tabla_postgres(cursor_pg, nombre_tabla, columnas):
    """Crea la tabla en PostgreSQL"""
    # Verificar si el esquema existe, si no, crearlo
    cursor_pg.execute(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA_DESTINO}")
    
    # Eliminar tabla si existe
    cursor_pg.execute(f"DROP TABLE IF EXISTS {ESQUEMA_DESTINO}.{nombre_tabla} CASCADE")
    
    # Construir definición de columnas
    columnas_def = []
    for col in columnas:
        nombre_col = col[0]
        tipo_sql = col[1]
        longitud = col[2]
        nullable = col[3]
        
        tipo_pg = mapear_tipo_dato(tipo_sql, longitud)
        null_str = 'NULL' if nullable == 'YES' else 'NOT NULL'
        
        # Usar comillas dobles para preservar capitalización
        columnas_def.append(f'    "{nombre_col}" {tipo_pg} {null_str}')
    
    # Crear tabla
    columnas_str = ',\n'.join(columnas_def)
    create_sql = f"""
    CREATE TABLE {ESQUEMA_DESTINO}.{nombre_tabla} (
{columnas_str}
    )
    """
    
    cursor_pg.execute(create_sql)
    print(f"✓ Tabla {nombre_tabla} creada ({len(columnas)} columnas)")

# ===== PROCESO PRINCIPAL =====
def replicar_estructura():
    print("=" * 60)
    print("REPLICACIÓN DE ESTRUCTURA SQL SERVER → POSTGRESQL")
    print("=" * 60)
    
    # Conectar a ambas bases
    print("\n1. Conectando a SQL Server...")
    conn_sql = conectar_sql_server()
    cursor_sql = conn_sql.cursor()
    print("   ✓ Conectado")
    
    print("\n2. Conectando a PostgreSQL...")
    conn_pg = conectar_postgres()
    cursor_pg = conn_pg.cursor()
    print("   ✓ Conectado")
    
    # Obtener tablas
    print(f"\n3. Obteniendo {TIPO_OBJETO.lower()} de SQL Server...")
    todas_tablas, tipo_texto = obtener_tablas_sql_server(cursor_sql)
    
    # Filtrar según TABLAS_A_REPLICAR
    if TABLAS_A_REPLICAR:
        tablas = [t for t in todas_tablas if t in TABLAS_A_REPLICAR]
        print(f"   ✓ {len(tablas)} {tipo_texto} seleccionadas (de {len(todas_tablas)} disponibles)")
        
        # Verificar si hay tablas que no existen
        tablas_no_encontradas = [t for t in TABLAS_A_REPLICAR if t not in todas_tablas]
        if tablas_no_encontradas:
            print(f"   ⚠ {tipo_texto.capitalize()} no encontradas: {', '.join(tablas_no_encontradas)}")
    else:
        tablas = todas_tablas
        print(f"   ✓ {len(tablas)} {tipo_texto} encontradas (TODAS)")
    
    # Replicar cada tabla
    print(f"\n4. Creando tablas en PostgreSQL (esquema: {ESQUEMA_DESTINO})...")
    errores = []
    
    for tabla in tablas:
        try:
            columnas = obtener_columnas_sql_server(cursor_sql, tabla)
            crear_tabla_postgres(cursor_pg, tabla, columnas)
        except Exception as e:
            errores.append((tabla, str(e)))
            print(f"✗ Error en tabla {tabla}: {e}")
    
    # Commit y cerrar
    conn_pg.commit()
    cursor_sql.close()
    cursor_pg.close()
    conn_sql.close()
    conn_pg.close()
    
    # Resumen
    print("\n" + "=" * 60)
    print(f"RESUMEN: {len(tablas) - len(errores)}/{len(tablas)} {tipo_texto} creadas exitosamente")
    if errores:
        print(f"\nErrores en {len(errores)} {tipo_texto}:")
        for tabla, error in errores:
            print(f"  - {tabla}: {error}")
    print("=" * 60)

if __name__ == "__main__":
    replicar_estructura()
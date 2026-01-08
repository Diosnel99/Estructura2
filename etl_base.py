import pyodbc
import psycopg2
import pandas as pd
from datetime import datetime
import logging
from sqlalchemy import create_engine
from config import SQL_SERVER_CONFIG, POSTGRES_CONFIG, STG_SCHEMA, get_log_filename

class ETLBase:
    def __init__(self, script_name):
        self.script_name = script_name
        self.setup_logging()
        self.sql_server_conn = None
        self.postgres_conn = None
        self.postgres_engine = None
        
    def setup_logging(self):
        """Configura logging simple capturando toda la salida de consola"""
        log_file = get_log_filename(self.script_name)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(self.script_name)
        
    def connect_sql_server(self):
        """Conecta a SQL Server"""
        try:
            conn_str = (
                f"DRIVER={SQL_SERVER_CONFIG['driver']};"
                f"SERVER={SQL_SERVER_CONFIG['server']};"
                f"DATABASE={SQL_SERVER_CONFIG['database']};"
                f"UID={SQL_SERVER_CONFIG['username']};"
                f"PWD={SQL_SERVER_CONFIG['password']};"
            )
            self.sql_server_conn = pyodbc.connect(conn_str)
            self.logger.info("OK - Conexion a SQL Server exitosa")
            return True
        except Exception as e:
            self.logger.error(f"ERROR - Error conectando a SQL Server: {e}")
            return False
            
    def connect_postgres(self):
        """Conecta a PostgreSQL"""
        try:
            self.postgres_conn = psycopg2.connect(**POSTGRES_CONFIG)
            self.postgres_conn.autocommit = True
            self.logger.info("OK - Conexion a PostgreSQL exitosa")
            return True
        except Exception as e:
            self.logger.error(f"ERROR - Error conectando a PostgreSQL: {e}")
            return False
            
    def get_postgres_engine(self):
        """Obtiene engine de SQLAlchemy para PostgreSQL"""
        if not self.postgres_engine:
            connection_string = (
                f"postgresql+psycopg2://{POSTGRES_CONFIG['user']}:{POSTGRES_CONFIG['password']}"
                f"@{POSTGRES_CONFIG['host']}:{POSTGRES_CONFIG['port']}/{POSTGRES_CONFIG['database']}"
            )
            self.postgres_engine = create_engine(connection_string)
        return self.postgres_engine
            
    def execute_postgres_query(self, query, params=None):
        """Ejecuta query en PostgreSQL"""
        try:
            cursor = self.postgres_conn.cursor()
            cursor.execute(query, params)
            cursor.close()
            return True
        except Exception as e:
            self.logger.error(f"ERROR - Error ejecutando query: {e}")
            return False
            
    def get_sql_server_data(self, query):
        """Obtiene datos de SQL Server como DataFrame"""
        try:
            df = pd.read_sql(query, self.sql_server_conn)
            return df
        except Exception as e:
            self.logger.error(f"ERROR - Error obteniendo datos de SQL Server: {e}")
            return None
            
    def insert_dataframe_to_postgres(self, df, table_name, schema=STG_SCHEMA):
        """Inserta DataFrame a PostgreSQL usando SQLAlchemy con engine temporal"""
        try:
            if df is None or df.empty:
                self.logger.info(f"OK - No hay datos para insertar en {schema}.{table_name}")
                return True
            
            # Crear engine temporal sin pool (se crea y destruye cada vez)
            from sqlalchemy import create_engine
            from sqlalchemy.pool import NullPool
            
            connection_string = (
                f"postgresql+psycopg2://{POSTGRES_CONFIG['user']}:{POSTGRES_CONFIG['password']}"
                f"@{POSTGRES_CONFIG['host']}:{POSTGRES_CONFIG['port']}/{POSTGRES_CONFIG['database']}"
            )
            temp_engine = create_engine(connection_string, poolclass=NullPool)
            
            chunk_size = min(50000, len(df))
            
            df.to_sql(
                name=table_name,
                con=temp_engine,
                schema=schema,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=chunk_size
            )
            
            # Dispose inmediatamente
            temp_engine.dispose()
            
            self.logger.info(f"OK - Insertados {len(df)} registros en {schema}.{table_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"ERROR - Error insertando en {table_name}: {e}")
            try:
                temp_engine.dispose()
            except:
                pass
            return False


    def close_connections(self):
        """Cierra todas las conexiones"""
        if self.sql_server_conn:
            try:
                self.sql_server_conn.close()
            except:
                pass
        if self.postgres_conn:
            try:
                self.postgres_conn.close()
            except:
                pass
        if self.postgres_engine:
            try:
                self.postgres_engine.dispose()
                self.postgres_engine = None  # Resetear para forzar creación nueva
            except:
                pass
        self.logger.info("OK - Conexiones cerradas")
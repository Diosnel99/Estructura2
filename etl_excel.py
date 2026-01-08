# =================================================================
# etl_excel.py - Para tablas de archivos Excel
# =================================================================

from etl_base import ETLBase
from config import EXCEL_FOLDER, STG_SCHEMA
import pandas as pd
import os

# En etl_excel.py - modificar la configuración

class ETLExcel(ETLBase):
    def __init__(self):
        super().__init__("excel")
        
        # Configuración detallada por archivo Excel
        self.config_archivos = {
            'xlsx_bd_correccion_ofertas': {
                'archivo': 'bd_correcion_ofertas.xlsx',
                'hoja': 'OFERTASNORMALES',  # o None para la primera hoja
                'skiprows': 0,     # filas a saltar al inicio
                'usecols': 'A',   # None para todas, o lista ['A', 'B', 'C'] o [0, 1, 2]
                'columnas_esperadas': ['nro_promo'],  # opcional: validar estructura
                'detectar_columnas_vacias': True  # eliminar columnas completamente vacías
            },
            'xlsx_formato_ofertas': {
                'archivo': 'FormatoOfertas.xlsx',
                'hoja': 'carga_ofertas',   # nombre específico de hoja
                'skiprows': 0,     # saltar encabezados
                'usecols': 'A:G',  # solo columnas A a E
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            },
            'xlsx_esqueleto_contable': {
                'archivo': 'Esqueleto contable.xlsx',
                'hoja': 'esqueleto',         # primera hoja (por índice)
                'skiprows': 0,
                'usecols': None,  # primeras 4 columnas
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            },
            'xlsx_bd_plancuentas_balance': {
                'archivo': 'Esqueleto contable.xlsx',
                'hoja': 'bd_plancuentas_balance',         # primera hoja (por índice)
                'skiprows': 0,
                'usecols': None,  # primeras 4 columnas
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            },
            'xlsx_ctas_agregar': {
                'archivo': 'Esqueleto contable.xlsx',
                'hoja': 'ctas_agregar',         # primera hoja (por índice)
                'skiprows': 0,
                'usecols': None,  # primeras 4 columnas
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            },
            'xlsx_exc_conso': {
                'archivo': 'Esqueleto contable.xlsx',
                'hoja': 'exc',         # primera hoja (por índice)
                'skiprows': 0,
                'usecols': None,  # primeras 4 columnas
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            },
            #  'xlsx_medicion_productos_quiebre': {
            #     'archivo': 'medicion_productos_quiebre.xlsx',
            #     'hoja': 'Hoja1',         # primera hoja (por índice)
            #     'skiprows': 0,
            #     'usecols': None,  # primeras 4 columnas
            #     'columnas_esperadas': None,
            #     'detectar_columnas_vacias': True
            # },
            'xlsx_exc_matriz': {
                'archivo': 'Esqueleto contable.xlsx',
                'hoja': 'exc_matriz',         # primera hoja (por índice)
                'skiprows': 0,
                'usecols': None,  # primeras 4 columnas
                'columnas_esperadas': None,
                'detectar_columnas_vacias': True
            }
           
        }
        
    def limpiar_dataframe(self, df, config):
        """Limpia el DataFrame según la configuración"""
        df_limpio = df.copy()
        
        # Eliminar columnas "Unnamed" generadas por pandas
        unnamed_cols = [col for col in df_limpio.columns if 'Unnamed:' in str(col)]
        if unnamed_cols:
            df_limpio = df_limpio.drop(columns=unnamed_cols)
            self.logger.info(f"Columnas 'Unnamed' eliminadas: {unnamed_cols}")
        
        # Detectar y eliminar columnas completamente vacías
        if config.get('detectar_columnas_vacias', True):
            columnas_vacias = df_limpio.columns[df_limpio.isnull().all()].tolist()
            if columnas_vacias:
                df_limpio = df_limpio.drop(columns=columnas_vacias)
                self.logger.info(f"Columnas vacías eliminadas: {columnas_vacias}")
        
        # Eliminar filas completamente vacías
        df_limpio = df_limpio.dropna(how='all')
        
        # Validar columnas esperadas (opcional)
        if config.get('columnas_esperadas'):
            columnas_faltantes = set(config['columnas_esperadas']) - set(df_limpio.columns)
            if columnas_faltantes:
                self.logger.warning(f"Columnas esperadas faltantes: {columnas_faltantes}")
        
        return df_limpio
        
    def procesar_archivo_excel(self, tabla_name):
        """Procesa un archivo Excel con configuración específica"""
        if tabla_name not in self.config_archivos:
            self.logger.error(f"No hay configuración para tabla: {tabla_name}")
            return False
            
        config = self.config_archivos[tabla_name]
        archivo_path = os.path.join(EXCEL_FOLDER, config['archivo'])
        
        if not os.path.exists(archivo_path):
            self.logger.warning(f"Archivo no encontrado: {archivo_path}")
            return True
            
        try:
            self.logger.info(f"Procesando {config['archivo']} - Hoja: {config.get('hoja', 'default')}")
            
            # Leer Excel con configuración específica
            read_params = {
                'sheet_name': config.get('hoja', 0),
                'skiprows': config.get('skiprows', 0),
            }
            
            if config.get('usecols'):
                read_params['usecols'] = config['usecols']
            
            df = pd.read_excel(archivo_path, **read_params)
            
            if len(df) == 0:
                self.logger.info(f"OK - Archivo {config['archivo']} está vacío")
                return True
            
            # Limpiar DataFrame
            df_limpio = self.limpiar_dataframe(df, config)
            
            if df_limpio.empty or len(df_limpio.columns) == 0:
                self.logger.info(f"OK - No hay datos válidos en {config['archivo']}")
                return True
            
            # AGREGAR: Columnas de auditoría obligatorias
            df_limpio['src_filename'] = config['archivo']
            df_limpio['src_rownum'] = range(1, len(df_limpio) + 1)  # Numeración de filas
            df_limpio['load_ts'] = pd.Timestamp.now()
            
            self.logger.info(f"Datos procesados: {len(df_limpio)} filas, {len(df_limpio.columns)} columnas")
            self.logger.info(f"Columnas finales: {list(df_limpio.columns)}")
            
            # Truncar tabla destino
            truncate_query = f"TRUNCATE TABLE {STG_SCHEMA}.{tabla_name}"
            if not self.execute_postgres_query(truncate_query):
                return False
                
            # Insertar datos
            return self.insert_dataframe_to_postgres(df_limpio, tabla_name)
            
        except Exception as e:
            self.logger.error(f"ERROR - Error procesando {config['archivo']}: {e}")
            return False
            
    def ejecutar_carga_excel(self):
        """Ejecuta carga de todos los archivos Excel configurados"""
        self.logger.info("=== INICIANDO CARGA ARCHIVOS EXCEL ===")
        
        if not self.connect_postgres():
            return False
            
        errores = []
        
        for tabla_name in self.config_archivos.keys():
            if not self.procesar_archivo_excel(tabla_name):
                errores.append(tabla_name)
                
        self.close_connections()
        
        if len(errores) == 0:
            self.logger.info("=== CARGA EXCEL COMPLETADA EXITOSAMENTE ===")
            return True
        else:
            self.logger.error(f"=== ERRORES EN TABLAS: {', '.join(errores)} ===")
            return False

if __name__ == "__main__":
    etl = ETLExcel()
    etl.ejecutar_carga_excel()

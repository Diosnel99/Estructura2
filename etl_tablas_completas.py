# =================================================================
# etl_tablas_completas.py - Para todas las demás tablas
# =================================================================

from etl_base import ETLBase
from datetime import datetime
from config import STG_SCHEMA
import argparse 

class ETLTablasCompletas(ETLBase):
    def __init__(self):
        super().__init__("tablas_completas")
        
        # Definir qué tablas van con qué método
        self.tablas_sobrescritura = [
            'bi_depositos', 'bi_productos', 'bi_productos_compuestos', 
            'bi_proveedores', 'bi_sucursales', 'bi_tipo_documentos', 
            'bi_vendedores', 'v_promo_mayorista', 'vi_promos_det_cupon', 
            'vi_agenda_pago', 'vi_centro_costo', 'vi_funcionarios', 'vi_plan_cuentas', 
            'view_powerbi_asientos','vi_pcv'
        ]
        
        self.tablas_historial = [
            'bi_stock', 'vi_cuentas_cobrar', 'vi_cuentas_pagar', 
            'view_powerbi_stock_valorizado'
        ]
        
    def cargar_tabla_sobrescritura(self, tabla_name):
        """Carga tabla con sobrescritura completa"""
        self.logger.info(f"Procesando tabla: {tabla_name}")
        
        # Truncar tabla
        truncate_query = f"TRUNCATE TABLE {STG_SCHEMA}.{tabla_name}"
        if not self.execute_postgres_query(truncate_query):
            return False
            
        # Obtener datos de SQL Server
        select_query = f"SELECT * FROM {tabla_name}"
        df = self.get_sql_server_data(select_query)
        
        if df is not None and len(df) > 0:
            return self.insert_dataframe_to_postgres(df, tabla_name)
        elif df is not None:
            self.logger.info(f"OK - Tabla {tabla_name} procesada (0 registros)")
            return True
        else:
            return False
            
    def cargar_tabla_historial(self, tabla_name):
        """Carga tabla manteniendo historial"""
        self.logger.info(f"Procesando tabla con historial: {tabla_name}")
        
        # Obtener datos de SQL Server
        select_query = f"SELECT * FROM {tabla_name}"
        df = self.get_sql_server_data(select_query)
        
        if df is not None and len(df) > 0:
            # Agregar fecha_carga
            df['fecha_carga'] = datetime.now()
            return self.insert_dataframe_to_postgres(df, tabla_name)
        elif df is not None:
            self.logger.info(f"✓ Tabla {tabla_name} procesada (0 registros)")
            return True
        else:
            return False
            
    def ejecutar_carga_completa(self):
        """Ejecuta carga de todas las tablas"""
        self.logger.info("=== INICIANDO CARGA TABLAS COMPLETAS ===")
        
        if not self.connect_sql_server() or not self.connect_postgres():
            return False
            
        errores = []
        
        # Procesar tablas de sobrescritura
        for tabla in self.tablas_sobrescritura:
            if not self.cargar_tabla_sobrescritura(tabla):
                errores.append(tabla)
                
        # Procesar tablas con historial
        for tabla in self.tablas_historial:
            if not self.cargar_tabla_historial(tabla):
                errores.append(tabla)
                
        self.close_connections()
        
        if len(errores) == 0:
            self.logger.info("=== CARGA TABLAS COMPLETAS EXITOSA ===")
            return True
        else:
            self.logger.error(f"=== ERRORES EN TABLAS: {', '.join(errores)} ===")
            return False
            
    def ejecutar_tabla_individual(self, tabla_name):
        """Ejecuta carga de una tabla específica"""
        self.logger.info(f"=== CARGANDO TABLA INDIVIDUAL: {tabla_name} ===")
        
        if not self.connect_sql_server() or not self.connect_postgres():
            return False
            
        success = False
        if tabla_name in self.tablas_sobrescritura:
            success = self.cargar_tabla_sobrescritura(tabla_name)
        elif tabla_name in self.tablas_historial:
            success = self.cargar_tabla_historial(tabla_name)
        else:
            self.logger.error(f"Tabla {tabla_name} no encontrada en configuración")
            
        self.close_connections()
        return success

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='ETL para tablas completas')
    parser.add_argument('--tabla', type=str, help='Nombre de tabla específica a procesar')
    
    args = parser.parse_args()
    
    etl = ETLTablasCompletas()
    
    if args.tabla:
        etl.ejecutar_tabla_individual(args.tabla)
    else:
        etl.ejecutar_carga_completa()

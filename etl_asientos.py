# =================================================================
# etl_asientos.py - Script específico para view_powerbi_asientos
# =================================================================

from etl_base import ETLBase
from datetime import datetime, timedelta
from config import STG_SCHEMA
import argparse

class ETLAsientos(ETLBase):
    def __init__(self):
        super().__init__("asientos")
        
    def get_ultima_fecha_cargada(self):
        """Obtiene la última fecha cargada en la tabla"""
        # CAMBIAR 'fecha' por el nombre real del campo de fecha
        query = f"SELECT MAX(fecha) FROM {STG_SCHEMA}.view_powerbi_asientos"
        try:
            cursor = self.postgres_conn.cursor()
            cursor.execute(query)
            result = cursor.fetchone()[0]
            cursor.close()
            
            if result:
                return result
            else:
                return datetime(1900, 1, 1).date()
        except:
            return datetime(1900, 1, 1).date()
            
    def borrar_datos_fecha_range(self, fecha_desde, fecha_hasta):
        """Borra datos en el rango de fechas especificado"""
        # CAMBIAR 'fecha' por el nombre real del campo de fecha
        delete_query = f"""
        DELETE FROM {STG_SCHEMA}.view_powerbi_asientos 
        WHERE fecha BETWEEN %s AND %s
        """
        
        if self.execute_postgres_query(delete_query, (fecha_desde, fecha_hasta)):
            self.logger.info(f"OK - Datos borrados desde {fecha_desde} hasta {fecha_hasta}")
            return True
        return False
        
    def cargar_datos_fecha_range(self, fecha_desde, fecha_hasta):
        """Carga datos de SQL Server en el rango de fechas especificado"""
        # CAMBIAR 'fecha' por el nombre real del campo de fecha
        select_query = f"""
        SELECT * FROM view_powerbi_asientos 
        WHERE fecha BETWEEN '{fecha_desde}' AND '{fecha_hasta}'
        """
        
        self.logger.info(f"Obteniendo datos desde {fecha_desde} hasta {fecha_hasta}")
        df = self.get_sql_server_data(select_query)
        
        if df is not None and len(df) > 0:
            if self.insert_dataframe_to_postgres(df, "view_powerbi_asientos"):
                self.logger.info(f"OK - Carga exitosa: {len(df)} registros")
                return True
        elif df is not None and len(df) == 0:
            self.logger.info("OK - No hay datos nuevos en el rango especificado")
            return True
        else:
            self.logger.error("ERROR - Error obteniendo datos de SQL Server")
            return False
            
    def ejecutar_carga_automatica(self, dias=30):
        """Ejecuta carga automática (últimos X días, por defecto 30)"""
        self.logger.info(f"=== INICIANDO CARGA AUTOMATICA (últimos {dias} días) ===")
        
        if not self.connect_sql_server() or not self.connect_postgres():
            return False
            
        # Obtener última fecha y calcular rango
        ultima_fecha = self.get_ultima_fecha_cargada()
        fecha_desde = ultima_fecha - timedelta(days=dias)
        fecha_hasta = datetime.now().date()
        
        self.logger.info(f"Rango automático: {fecha_desde} a {fecha_hasta}")
        
        # Borrar y cargar
        success = (self.borrar_datos_fecha_range(fecha_desde, fecha_hasta) and 
                  self.cargar_datos_fecha_range(fecha_desde, fecha_hasta))
        
        self.close_connections()
        
        if success:
            self.logger.info("=== CARGA AUTOMATICA COMPLETADA EXITOSAMENTE ===")
        else:
            self.logger.error("=== CARGA AUTOMATICA FALLO ===")
            
        return success
        
    def ejecutar_carga_manual(self, fecha_desde, fecha_hasta):
        """Ejecuta carga manual con rango específico"""
        self.logger.info("=== INICIANDO CARGA MANUAL ===")
        self.logger.info(f"Rango: {fecha_desde} a {fecha_hasta}")
        
        if not self.connect_sql_server() or not self.connect_postgres():
            return False
            
        # Borrar y cargar
        success = (self.borrar_datos_fecha_range(fecha_desde, fecha_hasta) and 
                  self.cargar_datos_fecha_range(fecha_desde, fecha_hasta))
        
        self.close_connections()
        
        if success:
            self.logger.info("=== CARGA MANUAL COMPLETADA EXITOSAMENTE ===")
        else:
            self.logger.error("=== CARGA MANUAL FALLO ===")
            
        return success

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='ETL para tabla view_powerbi_asientos')
    parser.add_argument('--modo', choices=['auto', 'manual'], default='auto',
                        help='Modo de ejecución: auto (últimos X días) o manual (rango específico)')
    parser.add_argument('--dias', type=int, default=30,
                        help='Días a recargar en modo automático (por defecto 30)')
    parser.add_argument('--fecha_desde', type=str, help='Fecha desde (YYYY-MM-DD)')
    parser.add_argument('--fecha_hasta', type=str, help='Fecha hasta (YYYY-MM-DD)')
    
    args = parser.parse_args()
    
    etl = ETLAsientos()
    
    if args.modo == 'auto':
        etl.ejecutar_carga_automatica(args.dias)
    else:
        if not args.fecha_desde or not args.fecha_hasta:
            print("Para modo manual debe especificar --fecha_desde y --fecha_hasta")
        else:
            from datetime import datetime
            fecha_desde = datetime.strptime(args.fecha_desde, '%Y-%m-%d').date()
            fecha_hasta = datetime.strptime(args.fecha_hasta, '%Y-%m-%d').date()
            etl.ejecutar_carga_manual(fecha_desde, fecha_hasta)
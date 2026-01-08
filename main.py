# =================================================================
# main.py - Orquestador principal
# =================================================================

from etl_compra_venta import ETLCompraVenta
from etl_tablas_completas import ETLTablasCompletas
from etl_excel import ETLExcel
from etl_asientos import ETLAsientos
import argparse
from datetime import datetime

def ejecutar_todo():
    """Ejecuta todo el proceso ETL completo"""
    print("=== INICIANDO PROCESO ETL COMPLETO ===")
    
    resultados = []
    
    # 1. Carga automática de bi_compra_venta
    print("\n1. Procesando bi_compra_venta...")
    etl_cv = ETLCompraVenta()
    success_cv = etl_cv.ejecutar_carga_automatica()
    resultados.append(("bi_compra_venta", success_cv))
    
    # 2. Carga de tablas completas
    print("\n2. Procesando tablas completas...")
    etl_tc = ETLTablasCompletas()
    success_tc = etl_tc.ejecutar_carga_completa()
    resultados.append(("tablas_completas", success_tc))
    
    # 3. Carga de archivos Excel
    print("\n3. Procesando archivos Excel...")
    etl_ex = ETLExcel()
    success_ex = etl_ex.ejecutar_carga_excel()
    resultados.append(("archivos_excel", success_ex))
    
    # Resumen final
    print("\n" + "="*50)
    print("RESUMEN FINAL:")
    print("="*50)
    
    todo_exitoso = True
    for proceso, exitoso in resultados:
        status = "OK - EXITOSO" if exitoso else "ERROR - FALLO"
        print(f"{proceso:<20}: {status}")
        if not exitoso:
            todo_exitoso = False
            
    if todo_exitoso:
        print("\n*** PROCESO ETL COMPLETADO EXITOSAMENTE ***")
    else:
        print("\n*** PROCESO ETL COMPLETADO CON ERRORES ***")
        
    return todo_exitoso

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='ETL Data Warehouse - Orquestador Principal')
    parser.add_argument('--proceso', 
                        choices=['todo', 'compra_venta', 'asientos', 'tablas', 'excel'], 
                        default='todo',
                        help='Qué proceso ejecutar')
    
    # Argumentos específicos para compra_venta y asientos
    parser.add_argument('--modo', choices=['auto', 'manual'], default='auto')
    parser.add_argument('--fecha_desde', type=str, help='Fecha desde para carga manual (YYYY-MM-DD)')
    parser.add_argument('--fecha_hasta', type=str, help='Fecha hasta para carga manual (YYYY-MM-DD)')
    parser.add_argument('--dias', type=int, default=30,
                        help='Días a recargar para asientos en modo automático (por defecto 30)')
    
    # Argumento para tabla específica
    parser.add_argument('--tabla', type=str, help='Tabla específica a procesar')
    
    args = parser.parse_args()
    
    if args.proceso == 'todo':
        ejecutar_todo()
        
    elif args.proceso == 'compra_venta':
        etl = ETLCompraVenta()
        if args.modo == 'auto':
            etl.ejecutar_carga_automatica()
        else:
            if args.fecha_desde and args.fecha_hasta:
                fecha_desde = datetime.strptime(args.fecha_desde, '%Y-%m-%d').date()
                fecha_hasta = datetime.strptime(args.fecha_hasta, '%Y-%m-%d').date()
                etl.ejecutar_carga_manual(fecha_desde, fecha_hasta)
            else:
                print("Para modo manual especificar --fecha_desde y --fecha_hasta")
    
    elif args.proceso == 'asientos':
        etl = ETLAsientos()
        if args.modo == 'auto':
            etl.ejecutar_carga_automatica(args.dias)
        else:
            if args.fecha_desde and args.fecha_hasta:
                fecha_desde = datetime.strptime(args.fecha_desde, '%Y-%m-%d').date()
                fecha_hasta = datetime.strptime(args.fecha_hasta, '%Y-%m-%d').date()
                etl.ejecutar_carga_manual(fecha_desde, fecha_hasta)
            else:
                print("Para modo manual especificar --fecha_desde y --fecha_hasta")
                
    elif args.proceso == 'tablas':
        etl = ETLTablasCompletas()
        if args.tabla:
            etl.ejecutar_tabla_individual(args.tabla)
        else:
            etl.ejecutar_carga_completa()
            
    elif args.proceso == 'excel':
        etl = ETLExcel()
        etl.ejecutar_carga_excel()
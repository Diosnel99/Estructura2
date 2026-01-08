# =================================================================
# config.py - Configuraciones centralizadas
# =================================================================

import os
from datetime import datetime

# Configuración SQL Server
SQL_SERVER_CONFIG = {
    'server': '192.168.30.8,1402',
    'database': 'pegasus',
    'username': 'consulta',
    'password': '123consulta',
    'driver': '{ODBC Driver 17 for SQL Server}',
}

# Configuración PostgreSQL
POSTGRES_CONFIG = {
    'host': '10.168.100.36',
    'port': '5432',
    'database': 'postgres',
    'user': 'postgres',
    'password': 'admin123',
}

# Configuración general
EXCEL_FOLDER = r"\\192.168.30.58\Compartir Archivos"
# EXCEL_FOLDER = r"C:\Users\luis.garay\Desktop"
LOG_FOLDER = "logs"
STG_SCHEMA = "stg"

# Crear carpeta de logs si no existe
os.makedirs(LOG_FOLDER, exist_ok=True)

def get_log_filename(script_name):
    """Genera nombre de archivo de log con timestamp"""
    timestamp = datetime.now().strftime("%Y%m%d")
    return os.path.join(LOG_FOLDER, f"{script_name}_{timestamp}.log")

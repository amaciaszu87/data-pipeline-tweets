"""
Configuración centralizada del proyecto de Data Pipeline de Twitter
"""
import os
from pathlib import Path

# Rutas base
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
RAW_DATA_DIR = PROJECT_ROOT / "raw_data"

# Crear directorios si no existen
for directory in [BRONZE_DIR, SILVER_DIR, GOLD_DIR, RAW_DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Configuración de archivos
BRONZE_PARQUET = BRONZE_DIR / "tweets_bronze.parquet"
SILVER_PARQUET = SILVER_DIR / "tweets_silver.parquet"
GOLD_PARQUET = GOLD_DIR / "tweets_gold.parquet"
QUARANTINE_PARQUET = SILVER_DIR / "tweets_quarantine.parquet"

# Configuración de validación
FUTURE_DATE_THRESHOLD_DAYS = 1  # Considerar futuro si está más de 1 día adelante
MIN_TEXT_LENGTH = 1
MAX_TEXT_LENGTH = 10000

# Campos críticos para validación
CRITICAL_FIELDS = ["id", "text", "date", "user"]
REQUIRED_FIELDS = ["id", "text", "date", "user"]

# Configuración de logging
LOG_LEVEL = "INFO"
LOG_FILE = PROJECT_ROOT / "logs" / "pipeline.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

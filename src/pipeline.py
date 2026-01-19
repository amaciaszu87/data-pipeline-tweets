"""
Pipeline principal de datos: Bronze → Silver → Gold
Implementa la arquitectura medallion para procesamiento de tweets
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime
import sys

# Agregar el directorio config al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.config import (
    BRONZE_PARQUET, SILVER_PARQUET, GOLD_PARQUET,
    QUARANTINE_PARQUET, LOG_FILE
)
from src.text_cleaner import TextCleaner
from src.data_validator import DataValidator

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TwitterDataPipeline:
    """Pipeline principal para procesamiento de datos de Twitter"""
    
    def __init__(self, raw_data_path: str):
        """
        Inicializa el pipeline
        
        Args:
            raw_data_path: Ruta a los datos crudos (directorio con archivos JSON)
        """
        self.raw_data_path = Path(raw_data_path)
        self.bronze_df = None
        self.silver_df = None
        self.gold_df = None
        self.quarantine_df = None
        self.validation_results = None
        
        logger.info(f"Pipeline inicializado con datos de: {self.raw_data_path}")
    
    # ==================== CAPA BRONZE ====================
    
    def load_json_files(self) -> pd.DataFrame:
        """
        Carga todos los archivos JSON del directorio de datos crudos
        Mantiene todos los registros, incluso los que tienen errores
        
        Returns:
            DataFrame con todos los tweets cargados
        """
        logger.info("Iniciando carga de datos (CAPA BRONZE)...")
        
        json_files = list(self.raw_data_path.glob("**/*.json"))
        logger.info(f"Encontrados {len(json_files)} archivos JSON")
        
        records = []
        errors = 0
        
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    records.append(data)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Error al leer {json_file}: {e}")
                errors += 1
        
        logger.info(f"Cargados {len(records)} registros exitosamente, {errors} errores ignorados")
        
        # Crear DataFrame normalizando datos anidados
        # Convierte JSON anidados → columnas planas
        df = pd.json_normalize(records)
        
        logger.info(f"DataFrame BRONZE creado: {df.shape[0]} filas, {df.shape[1]} columnas")
        logger.info(f"Columnas: {list(df.columns)}")
        
        self.bronze_df = df
        return df
    
    def save_bronze(self) -> None:
        """Guarda la capa Bronze en formato Parquet"""
        if self.bronze_df is None:
            raise ValueError("Bronze DataFrame no está inicializado")
        
        self.bronze_df.to_parquet(BRONZE_PARQUET, index=False)
        logger.info(f"Capa BRONZE guardada en: {BRONZE_PARQUET}")
    
    # ==================== CAPA SILVER ====================
    
    def transform_to_silver(self) -> pd.DataFrame:
        """
        Transforma los datos a la capa Silver
        - Limpia el texto (elimina menciones, emojis, enlaces)
        - Crea campo clean_text
        - Aplica validaciones de calidad
        
        Returns:
            DataFrame de la capa Silver
        """
        logger.info("Iniciando transformación a CAPA SILVER...")
        
        if self.bronze_df is None:
            raise ValueError("Bronze DataFrame no está inicializado")
        
        df = self.bronze_df.copy()
        
        # 1. Crear campo clean_text
        logger.info("Limpiando texto...")
        df['clean_text'] = df['text'].apply(TextCleaner.clean_text)
        
        # 2. Crear campos adicionales para análisis
        df['has_links'] = df['text'].apply(TextCleaner.has_links)
        df['has_media'] = df['media'].apply(TextCleaner.has_media)
        df['text_length'] = df['text'].fillna("").astype(str).str.len()
        df['clean_text_length'] = df['clean_text'].astype(str).str.len()
        
        # 3. Normalizar tipos de datos
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df['user.followers'] = pd.to_numeric(df['user.followers'], errors='coerce')
        df['user.friends'] = pd.to_numeric(df['user.friends'], errors='coerce')
        
        logger.info(f"Capa SILVER creada: {df.shape[0]} filas, {df.shape[1]} columnas")
        
        self.silver_df = df
        return df
    
    def validate_data(self) -> Dict[str, Any]:
        """
        Ejecuta tests de validación y calidad en la capa Silver
        
        Returns:
            Diccionario con resultados de validación
        """
        logger.info("Ejecutando validaciones de calidad...")
        
        if self.silver_df is None:
            raise ValueError("Silver DataFrame no está inicializado")
        
        validator = DataValidator(self.silver_df)
        results = validator.run_all_validations()
        
        self.validation_results = results
        self.quarantine_df = validator.failed_records.copy()
        
        # Log de resultados
        logger.info(f"Validación completada:")
        logger.info(f"  - Tests totales: {results['total_tests']}")
        logger.info(f"  - Tests pasados: {results['tests_passed']}")
        logger.info(f"  - Tests fallidos: {results['tests_failed']}")
        logger.info(f"  - Registros válidos: {results['valid_records']} ({results['valid_percentage']}%)")
        logger.info(f"  - Registros inválidos: {results['invalid_records']}")
        
        return results
    
    def save_silver(self) -> None:
        """Guarda la capa Silver en formato Parquet"""
        if self.silver_df is None:
            raise ValueError("Silver DataFrame no está inicializado")
        
        # Guardar solo registros válidos
        valid_df = self.silver_df[~self.silver_df.index.isin(self.quarantine_df.index)]
        valid_df.to_parquet(SILVER_PARQUET, index=False)
        logger.info(f"Capa SILVER guardada en: {SILVER_PARQUET}")
        
        # Guardar registros en cuarentena
        if len(self.quarantine_df) > 0:
            self.quarantine_df.to_parquet(QUARANTINE_PARQUET, index=False)
            logger.info(f"Registros en CUARENTENA guardados en: {QUARANTINE_PARQUET}")
    
    # ==================== CAPA GOLD ====================
    
    def create_gold_layer(self) -> pd.DataFrame:
        """
        Crea la capa Gold con datos limpios y consistentes
        Incluye agregaciones y métricas
        
        Returns:
            DataFrame de la capa Gold
        """
        logger.info("Creando CAPA GOLD...")
        
        if self.silver_df is None:
            raise ValueError("Silver DataFrame no está inicializado")
        
        # Usar solo registros válidos
        valid_df = self.silver_df[~self.silver_df.index.isin(self.quarantine_df.index)].copy()
        
        # Seleccionar y renombrar columnas principales
        gold_columns = {
            'id': 'tweet_id',
            'text': 'original_text',
            'clean_text': 'clean_text',
            'date': 'tweet_date',
            'sentiment': 'sentiment',
            'user.id': 'user_id',
            'user.username': 'username',
            'user.name': 'user_name',
            'user.followers': 'followers_count',
            'user.friends': 'friends_count',
            'user.location.country': 'country',
            'feed.name': 'feed_name',
            'has_links': 'has_links',
            'has_media': 'has_media',
            'text_length': 'original_text_length',
            'clean_text_length': 'clean_text_length'
        }
        
        # Crear DataFrame de Gold con columnas seleccionadas
        gold_df = valid_df[[col for col in gold_columns.keys() if col in valid_df.columns]].copy()
        gold_df.columns = [gold_columns[col] for col in gold_df.columns]
        
        # Llenar valores nulos
        gold_df['country'] = gold_df['country'].fillna('UNKNOWN')
        gold_df['sentiment'] = gold_df['sentiment'].fillna('UNKNOWN')
        
        logger.info(f"Capa GOLD creada: {gold_df.shape[0]} filas, {gold_df.shape[1]} columnas")
        
        self.gold_df = gold_df
        return gold_df
    
    def compute_metrics(self) -> Dict[str, Any]:
        """
        Calcula métricas y agregados sobre los datos de Gold
        
        Returns:
            Diccionario con todas las métricas calculadas
        """
        logger.info("Calculando métricas...")
        
        if self.gold_df is None:
            raise ValueError("Gold DataFrame no está inicializado")
        
        df = self.gold_df
        metrics = {}
        
        # 1. Número total de tweets por usuario
        tweets_per_user = df.groupby('username').size().reset_index(name='tweet_count')
        metrics['tweets_per_user'] = tweets_per_user.sort_values('tweet_count', ascending=False)
        logger.info(f"  - Usuarios únicos: {len(tweets_per_user)}")
        logger.info(f"  - Top usuario: {tweets_per_user.iloc[0]['username']} ({tweets_per_user.iloc[0]['tweet_count']} tweets)")
        
        # 2. Número de tweets por país
        tweets_per_country = df.groupby('country').size().reset_index(name='tweet_count')
        metrics['tweets_per_country'] = tweets_per_country.sort_values('tweet_count', ascending=False)
        logger.info(f"  - Países únicos: {len(tweets_per_country)}")
        
        # 3. Proporción de sentimientos
        sentiment_dist = df['sentiment'].value_counts().reset_index()
        sentiment_dist.columns = ['sentiment', 'count']
        sentiment_dist['percentage'] = (sentiment_dist['count'] / len(df) * 100).round(2)
        metrics['sentiment_distribution'] = sentiment_dist
        logger.info(f"  - Sentimientos: {dict(zip(sentiment_dist['sentiment'], sentiment_dist['percentage']))}")
        
        # 4. Tweets con links o media
        tweets_with_links = df['has_links'].sum()
        tweets_with_media = df['has_media'].sum()
        metrics['content_with_links'] = {
            'count': int(tweets_with_links),
            'percentage': round((tweets_with_links / len(df)) * 100, 2)
        }
        metrics['content_with_media'] = {
            'count': int(tweets_with_media),
            'percentage': round((tweets_with_media / len(df)) * 100, 2)
        }
        logger.info(f"  - Tweets con links: {tweets_with_links} ({metrics['content_with_links']['percentage']}%)")
        logger.info(f"  - Tweets con media: {tweets_with_media} ({metrics['content_with_media']['percentage']}%)")
        
        # 5. Cantidad de tweets duplicados por texto
        duplicate_texts = df['original_text'].value_counts()
        duplicate_texts = duplicate_texts[duplicate_texts > 1]
        metrics['duplicate_texts'] = {
            'total_duplicates': len(duplicate_texts),
            'total_duplicate_tweets': int(duplicate_texts.sum()),
            'most_common': duplicate_texts.head(5).to_dict() if len(duplicate_texts) > 0 else {}
        }
        logger.info(f"  - Textos duplicados: {metrics['duplicate_texts']['total_duplicates']}")
        
        # 6. Tamaño promedio del texto
        metrics['text_statistics'] = {
            'avg_original_length': round(df['original_text_length'].mean(), 2),
            'avg_clean_length': round(df['clean_text_length'].mean(), 2),
            'min_length': int(df['original_text_length'].min()),
            'max_length': int(df['original_text_length'].max()),
            'median_length': int(df['original_text_length'].median())
        }
        logger.info(f"  - Longitud promedio: {metrics['text_statistics']['avg_original_length']} caracteres")
        
        # 7. Usuarios con mayor número de tweets con sentimiento negativo
        negative_tweets = df[df['sentiment'] == 'NEGATIVE']
        negative_per_user = negative_tweets.groupby('username').size().reset_index(name='negative_count')
        metrics['top_negative_users'] = negative_per_user.sort_values('negative_count', ascending=False).head(10)
        logger.info(f"  - Usuarios con tweets negativos: {len(negative_per_user)}")
        
        return metrics
    
    def save_gold(self) -> None:
        """Guarda la capa Gold en formato Parquet"""
        if self.gold_df is None:
            raise ValueError("Gold DataFrame no está inicializado")
        
        self.gold_df.to_parquet(GOLD_PARQUET, index=False)
        logger.info(f"Capa GOLD guardada en: {GOLD_PARQUET}")
    
    # ==================== EJECUCIÓN COMPLETA ====================
    
    def run_full_pipeline(self) -> Dict[str, Any]:
        """
        Ejecuta el pipeline completo: Bronze → Silver → Gold
        
        Returns:
            Diccionario con resultados y métricas
        """
        logger.info("=" * 80)
        logger.info("INICIANDO PIPELINE COMPLETO DE DATOS")
        logger.info("=" * 80)
        
        try:
            # BRONZE: Cargar datos crudos
            self.load_json_files()
            self.save_bronze()
            
            # SILVER: Transformar y validar
            self.transform_to_silver()
            validation_results = self.validate_data()
            self.save_silver()
            
            # GOLD: Crear capa final y calcular métricas
            self.create_gold_layer()
            metrics = self.compute_metrics()
            self.save_gold()
            
            logger.info("=" * 80)
            logger.info("PIPELINE COMPLETADO EXITOSAMENTE")
            logger.info("=" * 80)
            
            return {
                "status": "SUCCESS",
                "bronze_records": len(self.bronze_df),
                "silver_records": len(self.silver_df),
                "gold_records": len(self.gold_df),
                "quarantine_records": len(self.quarantine_df),
                "validation_results": validation_results,
                "metrics": metrics
            }
        
        except Exception as e:
            logger.error(f"Error en el pipeline: {e}", exc_info=True)
            return {
                "status": "FAILED",
                "error": str(e)
            }

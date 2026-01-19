#!/usr/bin/env python3
"""
Script principal para ejecutar el pipeline de datos de Twitter
Uso: python main.py <ruta_datos_crudos>
"""
import sys
import json
from pathlib import Path
import logging

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent))

from src.pipeline import TwitterDataPipeline

def print_results(results: dict) -> None:
    """Imprime los resultados del pipeline de forma legible"""
    print("\n" + "=" * 80)
    print("RESULTADOS DEL PIPELINE")
    print("=" * 80)
    
    if results["status"] == "FAILED":
        print(f"❌ Error: {results['error']}")
        return
    
    print(f"✅ Estado: {results['status']}")
    print(f"\n📊 Registros procesados:")
    print(f"  - Bronze (crudos): {results['bronze_records']:,}")
    print(f"  - Silver (válidos): {results['silver_records']:,}")
    print(f"  - Gold (limpios): {results['gold_records']:,}")
    print(f"  - Cuarentena (inválidos): {results['quarantine_records']:,}")
    
    # Resultados de validación
    val_results = results['validation_results']
    print(f"\n✓ Validación de calidad:")
    print(f"  - Tests ejecutados: {val_results['total_tests']}")
    print(f"  - Tests pasados: {val_results['tests_passed']}")
    print(f"  - Tests fallidos: {val_results['tests_failed']}")
    print(f"  - Registros válidos: {val_results['valid_records']} ({val_results['valid_percentage']}%)")
    print(f"  - Registros inválidos: {val_results['invalid_records']}")
    
    print(f"\n📋 Detalles de tests:")
    for test in val_results['test_results']:
        status = "✓ PASS" if test['passed'] else "✗ FAIL"
        print(f"  {status} - {test['test']}: {test['description']}")
        if not test['passed']:
            if 'null_count' in test:
                print(f"         → {test['null_count']} valores nulos ({test['null_percentage']}%)")
            if 'duplicate_count' in test:
                print(f"         → {test['duplicate_count']} duplicados ({test['duplicate_percentage']}%)")
            if 'future_date_count' in test:
                print(f"         → {test['future_date_count']} fechas futuras ({test['future_date_percentage']}%)")
            if 'invalid_length_count' in test:
                print(f"         → {test['invalid_length_count']} textos inválidos ({test['invalid_percentage']}%)")
    
    # Métricas
    metrics = results['metrics']
    print(f"\n📈 Métricas calculadas:")
    
    print(f"\n  1. Tweets por usuario (Top 5):")
    for _, row in metrics['tweets_per_user'].head(5).iterrows():
        print(f"     - {row['username']}: {row['tweet_count']} tweets")
    
    print(f"\n  2. Tweets por país (Top 5):")
    for _, row in metrics['tweets_per_country'].head(5).iterrows():
        print(f"     - {row['country']}: {row['tweet_count']} tweets")
    
    print(f"\n  3. Distribución de sentimientos:")
    for _, row in metrics['sentiment_distribution'].iterrows():
        print(f"     - {row['sentiment']}: {row['count']} ({row['percentage']}%)")
    
    print(f"\n  4. Contenido multimedia:")
    print(f"     - Con links: {metrics['content_with_links']['count']} ({metrics['content_with_links']['percentage']}%)")
    print(f"     - Con media: {metrics['content_with_media']['count']} ({metrics['content_with_media']['percentage']}%)")
    
    print(f"\n  5. Textos duplicados:")
    print(f"     - Total de textos únicos duplicados: {metrics['duplicate_texts']['total_duplicates']}")
    print(f"     - Total de tweets duplicados: {metrics['duplicate_texts']['total_duplicate_tweets']}")
    
    print(f"\n  6. Estadísticas de texto:")
    stats = metrics['text_statistics']
    print(f"     - Longitud promedio (original): {stats['avg_original_length']} caracteres")
    print(f"     - Longitud promedio (limpio): {stats['avg_clean_length']} caracteres")
    print(f"     - Rango: {stats['min_length']} - {stats['max_length']} caracteres")
    print(f"     - Mediana: {stats['median_length']} caracteres")
    
    print(f"\n  7. Usuarios con mayor sentimiento negativo (Top 5):")
    for _, row in metrics['top_negative_users'].head(5).iterrows():
        print(f"     - {row['username']}: {row['negative_count']} tweets negativos")
    
    print("\n" + "=" * 80)
    print("Archivos generados:")
    print(f"  - Bronze: data/bronze/tweets_bronze.parquet")
    print(f"  - Silver: data/silver/tweets_silver.parquet")
    print(f"  - Gold: data/gold/tweets_gold.parquet")
    print(f"  - Cuarentena: data/silver/tweets_quarantine.parquet")
    print(f"  - Logs: logs/pipeline.log")
    print("=" * 80 + "\n")

def main():
    """Función principal"""
    if len(sys.argv) < 2:
        print("Uso: python main.py <ruta_datos_crudos>")
        print("Ejemplo: python main.py /home/ubuntu/upload/Tweet")
        sys.exit(1)
    
    raw_data_path = sys.argv[1]
    
    if not Path(raw_data_path).exists():
        print(f"Error: La ruta {raw_data_path} no existe")
        sys.exit(1)
    
    # Crear y ejecutar pipeline
    pipeline = TwitterDataPipeline(raw_data_path)
    results = pipeline.run_full_pipeline()
    
    # Mostrar resultados
    print_results(results)
    
    # Guardar resultados en JSON
    results_file = Path(__file__).parent / "results.json"
    with open(results_file, 'w', encoding='utf-8') as f:
        # Convertir DataFrames a diccionarios para serialización
        results_serializable = results.copy()
        if 'metrics' in results_serializable:
            for key, value in results_serializable['metrics'].items():
                if hasattr(value, 'to_dict'):
                    results_serializable['metrics'][key] = value.to_dict(orient='records')
        
        json.dump(results_serializable, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"Resultados guardados en: {results_file}")

if __name__ == "__main__":
    main()

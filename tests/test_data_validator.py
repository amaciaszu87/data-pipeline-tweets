"""
Tests unitarios para el módulo de validación de datos
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from src.data_validator import DataValidator

def create_sample_dataframe():
    """Crea un DataFrame de prueba"""
    return pd.DataFrame({
        'id': ['1', '2', '3', '4', '5'],
        'text': ['Tweet 1', 'Tweet 2', 'Tweet 3', 'Tweet 4', 'Tweet 5'],
        'date': [
            datetime.utcnow() - timedelta(days=1),
            datetime.utcnow() - timedelta(days=2),
            datetime.utcnow() - timedelta(days=3),
            datetime.utcnow() + timedelta(days=5),  # Fecha futura
            datetime.utcnow() - timedelta(days=4),
        ]
    })

def test_not_null():
    """Test para validación NOT NULL"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    passed, result = validator.test_not_null('id', 'ID no nulo')
    
    assert passed == True
    assert result['test'] == 'NOT_NULL'
    assert result['null_count'] == 0

def test_not_null_with_nulls():
    """Test para validación NOT NULL con valores nulos"""
    df = create_sample_dataframe()
    df.loc[0, 'text'] = None
    validator = DataValidator(df)
    passed, result = validator.test_not_null('text', 'Text no nulo')
    
    assert passed == False
    assert result['null_count'] == 1

def test_unique():
    """Test para validación UNIQUE"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    passed, result = validator.test_unique('id', 'IDs únicos')
    
    assert passed == True
    assert result['test'] == 'UNIQUE'
    assert result['duplicate_count'] == 0

def test_unique_with_duplicates():
    """Test para validación UNIQUE con duplicados"""
    df = create_sample_dataframe()
    df.loc[5] = ['1', 'Tweet 6', datetime.utcnow()]  # ID duplicado
    validator = DataValidator(df)
    passed, result = validator.test_unique('id', 'IDs únicos')
    
    assert passed == False
    assert result['duplicate_count'] == 1

def test_no_future_dates():
    """Test para validación NO FUTURE DATES"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    passed, result = validator.test_no_future_dates('date', 'Sin fechas futuras')
    
    # Debe fallar porque hay una fecha futura
    assert passed == False
    assert result['future_date_count'] == 1

def test_no_duplicate_ids():
    """Test para validación NO DUPLICATE IDS"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    passed, result = validator.test_no_duplicate_ids('id', 'Sin IDs duplicados')
    
    assert passed == True
    assert result['duplicate_id_count'] == 0

def test_text_length():
    """Test para validación TEXT LENGTH"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    passed, result = validator.test_text_length('text', min_length=1, max_length=100)
    
    assert passed == True
    assert result['test'] == 'TEXT_LENGTH'

def test_run_all_validations():
    """Test para ejecutar todas las validaciones"""
    df = create_sample_dataframe()
    validator = DataValidator(df)
    results = validator.run_all_validations()
    
    assert 'total_tests' in results
    assert 'tests_passed' in results
    assert 'tests_failed' in results
    assert results['total_tests'] > 0
    assert len(results['test_results']) > 0

if __name__ == "__main__":
    # Ejecutar tests
    test_not_null()
    test_not_null_with_nulls()
    test_unique()
    test_unique_with_duplicates()
    test_no_future_dates()
    test_no_duplicate_ids()
    test_text_length()
    test_run_all_validations()
    print("✓ Todos los tests de DataValidator pasaron correctamente")

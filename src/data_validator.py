"""
Módulo de validación y tests de calidad de datos
Implementa tests genéricos y custom para validar reglas de negocio
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
from config.config import FUTURE_DATE_THRESHOLD_DAYS

class DataValidator:
    """Clase para validar y aplicar tests de calidad a los datos"""
    
    def __init__(self, df: pd.DataFrame):
        """
        Inicializa el validador
        
        Args:
            df: DataFrame a validar
        """
        self.df = df.copy()
        self.validation_results = {}
        self.failed_records = pd.DataFrame()
    
    def test_not_null(self, column: str, description: str = "") -> Tuple[bool, Dict[str, Any]]:
        """
        Test genérico: verifica que no haya valores nulos en una columna
        
        Args:
            column: Nombre de la columna a validar
            description: Descripción del test
            
        Returns:
            Tupla (passed: bool, result_dict: Dict)
        """
        null_count = self.df[column].isna().sum()
        passed = null_count == 0
        
        result = {
            "test": "NOT_NULL",
            "column": column,
            "description": description or f"No null values in {column}",
            "passed": passed,
            "null_count": int(null_count),
            "total_records": len(self.df),
            "null_percentage": round((null_count / len(self.df)) * 100, 2)
        }
        
        return passed, result
    
    def test_unique(self, column: str, description: str = "") -> Tuple[bool, Dict[str, Any]]:
        """
        Test genérico: verifica que los valores sean únicos en una columna
        
        Args:
            column: Nombre de la columna a validar
            description: Descripción del test
            
        Returns:
            Tupla (passed: bool, result_dict: Dict)
        """
        duplicates = self.df[column].duplicated().sum()
        passed = duplicates == 0
        
        result = {
            "test": "UNIQUE",
            "column": column,
            "description": description or f"Unique values in {column}",
            "passed": passed,
            "duplicate_count": int(duplicates),
            "total_records": len(self.df),
            "unique_values": int(self.df[column].nunique()),
            "duplicate_percentage": round((duplicates / len(self.df)) * 100, 2)
        }
        
        return passed, result
    
    def test_no_future_dates(self, column: str, description: str = "") -> Tuple[bool, Dict[str, Any]]:
        """
        Test custom: verifica que no haya fechas futuras (regla de negocio)
        
        Args:
            column: Nombre de la columna de fecha a validar
            description: Descripción del test
            
        Returns:
            Tupla (passed: bool, result_dict: Dict)
        """
        # Convertir a datetime si es necesario
        if self.df[column].dtype == 'object':
            dates = pd.to_datetime(self.df[column], errors='coerce')
        else:
            dates = self.df[column]
        
        # Definir umbral de fecha futura (con timezone awareness)
        from datetime import timezone
        now = pd.Timestamp.now(tz='UTC')
        threshold = now + timedelta(days=FUTURE_DATE_THRESHOLD_DAYS)
        
        # Contar fechas futuras (convertir a UTC si es necesario)
        if dates.dt.tz is None:
            dates = dates.dt.tz_localize('UTC')
        else:
            dates = dates.dt.tz_convert('UTC')
        
        future_dates = (dates > threshold).sum()
        passed = future_dates == 0
        
        result = {
            "test": "NO_FUTURE_DATES",
            "column": column,
            "description": description or f"No dates in the future (threshold: {FUTURE_DATE_THRESHOLD_DAYS} days)",
            "passed": passed,
            "future_date_count": int(future_dates),
            "total_records": len(self.df),
            "future_date_percentage": round((future_dates / len(self.df)) * 100, 2),
            "threshold_date": threshold.isoformat()
        }
        
        return passed, result
    
    def test_no_duplicate_ids(self, column: str = "id", description: str = "") -> Tuple[bool, Dict[str, Any]]:
        """
        Test custom: verifica que no haya IDs duplicados (regla de negocio crítica)
        
        Args:
            column: Nombre de la columna de ID
            description: Descripción del test
            
        Returns:
            Tupla (passed: bool, result_dict: Dict)
        """
        duplicates = self.df[column].duplicated().sum()
        passed = duplicates == 0
        
        result = {
            "test": "NO_DUPLICATE_IDS",
            "column": column,
            "description": description or "No duplicate IDs",
            "passed": passed,
            "duplicate_id_count": int(duplicates),
            "total_records": len(self.df),
            "duplicate_percentage": round((duplicates / len(self.df)) * 100, 2)
        }
        
        return passed, result
    
    def test_text_length(self, column: str, min_length: int = 1, max_length: int = 10000, 
                        description: str = "") -> Tuple[bool, Dict[str, Any]]:
        """
        Test custom: verifica que la longitud del texto esté dentro de rangos válidos
        
        Args:
            column: Nombre de la columna de texto
            min_length: Longitud mínima permitida
            max_length: Longitud máxima permitida
            description: Descripción del test
            
        Returns:
            Tupla (passed: bool, result_dict: Dict)
        """
        text_lengths = self.df[column].fillna("").astype(str).str.len()
        invalid = ((text_lengths < min_length) | (text_lengths > max_length)).sum()
        passed = invalid == 0
        
        result = {
            "test": "TEXT_LENGTH",
            "column": column,
            "description": description or f"Text length between {min_length} and {max_length}",
            "passed": passed,
            "invalid_length_count": int(invalid),
            "total_records": len(self.df),
            "invalid_percentage": round((invalid / len(self.df)) * 100, 2),
            "min_length": min_length,
            "max_length": max_length,
            "avg_length": round(text_lengths.mean(), 2),
            "min_actual": int(text_lengths.min()),
            "max_actual": int(text_lengths.max())
        }
        
        return passed, result
    
    def run_all_validations(self) -> Dict[str, Any]:
        """
        Ejecuta todos los tests de validación
        
        Returns:
            Diccionario con resultados de todos los tests
        """
        results = []
        failed_mask = pd.Series([False] * len(self.df), index=self.df.index)
        
        # Tests genéricos
        tests = [
            (self.test_not_null, ("id", "ID must not be null")),
            (self.test_not_null, ("text", "Text must not be null")),
            (self.test_not_null, ("date", "Date must not be null")),
            (self.test_unique, ("id", "IDs must be unique")),
            # Tests custom
            (self.test_no_duplicate_ids, ("id", "No duplicate IDs allowed")),
            (self.test_no_future_dates, ("date", "No future dates allowed")),
            (self.test_text_length, ("text", 1, 10000, "Text length must be between 1 and 10000 chars")),
        ]
        
        for test_func, args in tests:
            passed, result = test_func(*args)
            results.append(result)
            
            # Registrar qué registros fallaron
            if not passed:
                if result["test"] == "NOT_NULL":
                    failed_mask |= self.df[args[0]].isna()
                elif result["test"] == "UNIQUE" or result["test"] == "NO_DUPLICATE_IDS":
                    failed_mask |= self.df[args[0]].duplicated(keep=False)
                elif result["test"] == "NO_FUTURE_DATES":
                    dates = pd.to_datetime(self.df[args[0]], errors='coerce')
                    from datetime import timezone
                    now = pd.Timestamp.now(tz='UTC')
                    threshold = now + timedelta(days=FUTURE_DATE_THRESHOLD_DAYS)
                    if dates.dt.tz is None:
                        dates = dates.dt.tz_localize('UTC')
                    else:
                        dates = dates.dt.tz_convert('UTC')
                    failed_mask |= (dates > threshold)
                elif result["test"] == "TEXT_LENGTH":
                    text_lengths = self.df[args[0]].fillna("").astype(str).str.len()
                    failed_mask |= ((text_lengths < args[1]) | (text_lengths > args[2]))
        
        # Guardar registros que fallaron
        self.failed_records = self.df[failed_mask].copy()
        
        return {
            "total_tests": len(results),
            "tests_passed": sum(1 for r in results if r["passed"]),
            "tests_failed": sum(1 for r in results if not r["passed"]),
            "total_records": len(self.df),
            "valid_records": len(self.df) - len(self.failed_records),
            "invalid_records": len(self.failed_records),
            "valid_percentage": round(((len(self.df) - len(self.failed_records)) / len(self.df)) * 100, 2),
            "test_results": results
        }

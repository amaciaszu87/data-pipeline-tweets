"""
Tests unitarios para el módulo de limpieza de texto
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.text_cleaner import TextCleaner

def test_remove_urls():
    """Test para eliminar URLs"""
    text = "Hola mundo https://example.com y www.google.com"
    result = TextCleaner.remove_urls(text)
    assert "https://" not in result
    assert "www." not in result
    assert "Hola mundo" in result

def test_remove_mentions():
    """Test para eliminar menciones"""
    text = "Hola @usuario1 y @usuario2"
    result = TextCleaner.remove_mentions(text)
    assert "@usuario1" not in result
    assert "@usuario2" not in result
    assert "Hola" in result

def test_remove_emojis():
    """Test para eliminar emojis"""
    text = "Me encanta 😍 esto 🎉"
    result = TextCleaner.remove_emojis(text)
    assert "😍" not in result
    assert "🎉" not in result

def test_remove_extra_whitespace():
    """Test para eliminar espacios extra"""
    text = "Hola    mundo   \n\n  de   Python"
    result = TextCleaner.remove_extra_whitespace(text)
    assert "    " not in result
    assert result == "Hola mundo de Python"

def test_clean_text_complete():
    """Test para limpieza completa"""
    text = "Hola @usuario 😍 https://example.com   texto   con   espacios"
    result = TextCleaner.clean_text(text)
    assert "@usuario" not in result
    assert "😍" not in result
    assert "https://" not in result
    assert "   " not in result

def test_clean_text_null():
    """Test para manejo de valores nulos"""
    assert TextCleaner.clean_text(None) == ""
    assert TextCleaner.clean_text("") == ""

def test_has_links():
    """Test para detección de enlaces"""
    assert TextCleaner.has_links("Visita https://example.com") == True
    assert TextCleaner.has_links("Visita www.example.com") == True
    assert TextCleaner.has_links("Sin enlaces aquí") == False
    assert TextCleaner.has_links(None) == False

def test_has_media():
    """Test para detección de media"""
    assert TextCleaner.has_media("https://pbs.twimg.com/media/image.jpg") == True
    assert TextCleaner.has_media("") == False
    assert TextCleaner.has_media(None) == False

if __name__ == "__main__":
    # Ejecutar tests
    test_remove_urls()
    test_remove_mentions()
    test_remove_emojis()
    test_remove_extra_whitespace()
    test_clean_text_complete()
    test_clean_text_null()
    test_has_links()
    test_has_media()
    print("✓ Todos los tests de TextCleaner pasaron correctamente")

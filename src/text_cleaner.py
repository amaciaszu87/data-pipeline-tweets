"""
Módulo para limpiar y procesar texto de tweets
Elimina menciones, emojis, enlaces y normaliza el contenido
"""
import re
from typing import Optional

class TextCleaner:
    """Clase para limpiar y procesar texto de tweets"""
    
    @staticmethod
    def remove_urls(text: str) -> str:
        """
        Elimina URLs del texto
        
        Args:
            text: Texto a procesar
            
        Returns:
            Texto sin URLs
        """
        # Patrón para detectar URLs
        url_pattern = r'https?://\S+|www\.\S+|t\.me/\S+'
        return re.sub(url_pattern, '', text)
    
    @staticmethod
    def remove_mentions(text: str) -> str:
        """
        Elimina menciones (@usuario) del texto
        
        Args:
            text: Texto a procesar
            
        Returns:
            Texto sin menciones
        """
        mention_pattern = r'@\w+'
        return re.sub(mention_pattern, '', text)
    
    @staticmethod
    def remove_emojis(text: str) -> str:
        """
        Elimina emojis y caracteres especiales del texto
        
        Args:
            text: Texto a procesar
            
        Returns:
            Texto sin emojis
        """
        # Patrón para detectar emojis y caracteres especiales
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "\U0001f926-\U0001f937"
            "\U00010000-\U0010ffff"
            "\u2640-\u2642"
            "\u2600-\u2B55"
            "\u200d"
            "\u23cf"
            "\u23e9"
            "\u231a"
            "\ufe0f"  # dingbats
            "\u3030"
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.sub(r'', text)
    
    @staticmethod
    def remove_extra_whitespace(text: str) -> str:
        """
        Elimina espacios en blanco múltiples
        
        Args:
            text: Texto a procesar
            
        Returns:
            Texto con espacios normalizados
        """
        # Reemplazar múltiples espacios/saltos de línea con un único espacio
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Aplica todas las transformaciones de limpieza al texto
        
        Args:
            text: Texto a procesar
            
        Returns:
            Texto completamente limpio
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Aplicar transformaciones en orden
        text = TextCleaner.remove_urls(text)
        text = TextCleaner.remove_mentions(text)
        text = TextCleaner.remove_emojis(text)
        text = TextCleaner.remove_extra_whitespace(text)
        
        return text
    
    @staticmethod
    def has_links(text: Optional[str]) -> bool:
        """
        Verifica si el texto contiene enlaces
        
        Args:
            text: Texto a verificar
            
        Returns:
            True si contiene enlaces, False en caso contrario
        """
        if not text or not isinstance(text, str):
            return False
        
        url_pattern = r'https?://\S+|www\.\S+|t\.me/\S+'
        return bool(re.search(url_pattern, text))
    
    @staticmethod
    def has_media(media_field: Optional[str]) -> bool:
        """
        Verifica si hay media adjunta
        
        Args:
            media_field: Campo de media a verificar
            
        Returns:
            True si hay media, False en caso contrario
        """
        return bool(media_field and isinstance(media_field, str) and media_field.strip())

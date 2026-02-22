"""
Validatsiya funksiyalari
"""
import os
import re
from pathlib import Path
from typing import List, Tuple, Optional, Union
from PIL import Image
import logging

logger = logging.getLogger(__name__)

class ImageValidator:
    """Rasm fayllarini tekshirish"""
    
    SUPPORTED_FORMATS = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp', '.gif'}
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    MIN_FILE_SIZE = 1024  # 1KB
    MAX_DIMENSIONS = (5000, 5000)
    MIN_DIMENSIONS = (50, 50)
    
    @staticmethod
    def validate_file_path(file_path: str) -> Tuple[bool, str]:
        """
        Fayl yo'lini tekshirish
        
        Returns:
            (is_valid, error_message)
        """
        if not file_path:
            return False, "Fayl yo'li bo'sh"
        
        if not os.path.exists(file_path):
            return False, f"Fayl topilmadi: {file_path}"
        
        if not os.path.isfile(file_path):
            return False, f"Bu fayl emas: {file_path}"
        
        return True, ""
    
    @staticmethod
    def validate_file_extension(file_path: str) -> Tuple[bool, str]:
        """
        Fayl kengaytmasini tekshirish
        """
        ext = Path(file_path).suffix.lower()
        
        if ext not in ImageValidator.SUPPORTED_FORMATS:
            return False, f"Qo'llab-quvvatlanmaydigan format: {ext}. Qo'llab-quvvatlanadigan formatlar: {', '.join(ImageValidator.SUPPORTED_FORMATS)}"
        
        return True, ""
    
    @staticmethod
    def validate_file_size(file_path: str) -> Tuple[bool, str]:
        """
        Fayl hajmini tekshirish
        """
        try:
            size = os.path.getsize(file_path)
            
            if size < ImageValidator.MIN_FILE_SIZE:
                return False, f"Fayl juda kichik: {size} bayt (min: {ImageValidator.MIN_FILE_SIZE} bayt)"
            
            if size > ImageValidator.MAX_FILE_SIZE:
                return False, f"Fayl juda katta: {size} bayt (max: {ImageValidator.MAX_FILE_SIZE} bayt)"
            
            return True, ""
            
        except Exception as e:
            return False, f"Hajmni tekshirishda xatolik: {e}"
    
    @staticmethod
    def validate_image_content(file_path: str) -> Tuple[bool, str, Optional[Image.Image]]:
        """
        Rasm mazmunini tekshirish
        """
        try:
            image = Image.open(file_path)
            
            # Rasmni tekshirish (buzilganmi?)
            image.verify()
            
            # Qayta ochish (verify dan keyin)
            image = Image.open(file_path)
            
            # O'lchamlarni tekshirish
            width, height = image.size
            
            if width < ImageValidator.MIN_DIMENSIONS[0] or height < ImageValidator.MIN_DIMENSIONS[1]:
                return False, f"Rasm juda kichik: {width}x{height} (min: {ImageValidator.MIN_DIMENSIONS[0]}x{ImageValidator.MIN_DIMENSIONS[1]})", None
            
            if width > ImageValidator.MAX_DIMENSIONS[0] or height > ImageValidator.MAX_DIMENSIONS[1]:
                return False, f"Rasm juda katta: {width}x{height} (max: {ImageValidator.MAX_DIMENSIONS[0]}x{ImageValidator.MAX_DIMENSIONS[1]})", None
            
            # Rang rejimini tekshirish
            if image.mode not in ['1', 'L', 'RGB', 'RGBA']:
                return False, f"Qo'llab-quvvatlanmaydigan rang rejimi: {image.mode}", None
            
            return True, "", image
            
        except Exception as e:
            return False, f"Rasm mazmuni buzilgan: {e}", None
    
    @staticmethod
    def validate_image(file_path: str) -> Tuple[bool, str, Optional[Image.Image]]:
        """
        Rasmni to'liq tekshirish
        """
        # Fayl yo'li
        valid, msg = ImageValidator.validate_file_path(file_path)
        if not valid:
            return False, msg, None
        
        # Kengaytma
        valid, msg = ImageValidator.validate_file_extension(file_path)
        if not valid:
            return False, msg, None
        
        # Hajm
        valid, msg = ImageValidator.validate_file_size(file_path)
        if not valid:
            return False, msg, None
        
        # Mazmun
        return ImageValidator.validate_image_content(file_path)
    
    @staticmethod
    def is_valid_image(file_path: str) -> bool:
        """Fayl haqiqiy rasm ekanligini tekshirish"""
        valid, _, _ = ImageValidator.validate_image(file_path)
        return valid


class TextValidator:
    """Matn validatsiyasi"""
    
    @staticmethod
    def validate_anime_name(name: str) -> Tuple[bool, str]:
        """
        Anime nomini tekshirish
        """
        if not name:
            return False, "Anime nomi bo'sh"
        
        if len(name) < 2:
            return False, "Anime nomi juda qisqa (min: 2 belgi)"
        
        if len(name) > 200:
            return False, "Anime nomi juda uzun (max: 200 belgi)"
        
        # Maxsus belgilarni tekshirish
        invalid_chars = set('<>{}[]|\\^`')
        if any(char in name for char in invalid_chars):
            return False, f"Anime nomida maxsus belgilar bo'lishi mumkin emas: {invalid_chars}"
        
        return True, ""
    
    @staticmethod
    def validate_season(season: str) -> Tuple[bool, str]:
        """
        Fasl ma'lumotini tekshirish
        """
        if not season:
            return True, ""  # Bo'sh bo'lishi mumkin
        
        pattern = r'^Season\s+\d+$'
        if not re.match(pattern, season, re.IGNORECASE):
            return False, f"Noto'g'ri fasl formati: {season}. 'Season N' bo'lishi kerak"
        
        return True, ""
    
    @staticmethod
    def validate_episode(episode: str) -> Tuple[bool, str]:
        """
        Epizod ma'lumotini tekshirish
        """
        if not episode:
            return True, ""  # Bo'sh bo'lishi mumkin
        
        pattern = r'^Episode\s+\d+$'
        if not re.match(pattern, episode, re.IGNORECASE):
            return False, f"Noto'g'ri epizod formati: {episode}. 'Episode N' bo'lishi kerak"
        
        return True, ""
    
    @staticmethod
    def validate_year(year: int) -> Tuple[bool, str]:
        """
        Yilni tekshirish
        """
        if not year:
            return True, ""  # Bo'sh bo'lishi mumkin
        
        current_year = 2025
        if year < 1980 or year > current_year:
            return False, f"Noto'g'ri yil: {year} (1980-{current_year} oralig'ida bo'lishi kerak)"
        
        return True, ""


class DatabaseValidator:
    """Ma'lumotlar bazasi validatsiyasi"""
    
    @staticmethod
    def validate_table_name(table_name: str) -> Tuple[bool, str]:
        """
        Jadval nomini tekshirish
        """
        if not table_name:
            return False, "Jadval nomi bo'sh"
        
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            return False, f"Noto'g'ri jadval nomi: {table_name}"
        
        return True, ""
    
    @staticmethod
    def validate_column_name(column_name: str) -> Tuple[bool, str]:
        """
        Ustun nomini tekshirish
        """
        if not column_name:
            return False, "Ustun nomi bo'sh"
        
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', column_name):
            return False, f"Noto'g'ri ustun nomi: {column_name}"
        
        return True, ""
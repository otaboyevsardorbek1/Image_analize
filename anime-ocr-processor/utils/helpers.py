"""
Yordamchi funksiyalar
"""
import os
import json
import hashlib
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class FileHelper:
    """Fayllar bilan ishlash uchun yordamchi funksiyalar"""
    
    @staticmethod
    def get_file_hash(file_path: str) -> str:
        """Fayl hashini hisoblash (MD5)"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            logger.error(f"Hash hisoblashda xatolik: {e}")
            return ""
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        """Fayl hajmini olish (bayt)"""
        try:
            return os.path.getsize(file_path)
        except Exception as e:
            logger.error(f"Hajmni olishda xatolik: {e}")
            return 0
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """Fayl hajmini formatlash"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.2f} {size_names[i]}"
    
    @staticmethod
    def get_unique_filename(filename: str) -> str:
        """Unikal fayl nomi yaratish"""
        name, ext = os.path.splitext(filename)
        unique_id = uuid.uuid4().hex[:8]
        return f"{name}_{unique_id}{ext}"
    
    @staticmethod
    def ensure_directory(directory: str) -> bool:
        """Papka mavjudligini tekshirish va yaratish"""
        try:
            os.makedirs(directory, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Papka yaratishda xatolik: {e}")
            return False
    
    @staticmethod
    def safe_filename(filename: str) -> str:
        """Xavfsiz fayl nomi (maxsus belgilarni olib tashlash)"""
        # Maxsus belgilarni olib tashlash
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Bo'sh joylarni olib tashlash
        filename = filename.strip()
        
        # Uzunlikni cheklash
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:250] + ext
        
        return filename


class TextHelper:
    """Matn bilan ishlash uchun yordamchi funksiyalar"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Matnni tozalash"""
        if not text:
            return ""
        
        # Qatorlarni tozalash
        lines = []
        for line in text.split('\n'):
            line = line.strip()
            if line:
                lines.append(line)
        
        # Ortiqcha bo'sh joylarni olib tashlash
        cleaned = '\n'.join(lines)
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r'\t+', ' ', cleaned)
        
        return cleaned
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
        """Matnni qisqartirish"""
        if not text:
            return ""
        
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Matndan URL larni chiqarish"""
        import re
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+|www\.[^\s<>"{}|\\^`\[\]]+'
        return re.findall(url_pattern, text)
    
    @staticmethod
    def extract_emails(text: str) -> List[str]:
        """Matndan email larni chiqarish"""
        import re
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        return re.findall(email_pattern, text)
    
    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """Matndan @mention larni chiqarish"""
        import re
        mention_pattern = r'@([a-zA-Z0-9_]+)'
        return re.findall(mention_pattern, text)


class JsonHelper:
    """JSON bilan ishlash uchun yordamchi funksiyalar"""
    
    @staticmethod
    def save_json(data: Dict[str, Any], file_path: str) -> bool:
        """JSON faylga saqlash"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"JSON saqlashda xatolik: {e}")
            return False
    
    @staticmethod
    def load_json(file_path: str) -> Optional[Dict[str, Any]]:
        """JSON fayldan yuklash"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"JSON yuklashda xatolik: {e}")
            return None
    
    @staticmethod
    def merge_json(data1: Dict[str, Any], data2: Dict[str, Any]) -> Dict[str, Any]:
        """Ikkita JSON obyektni birlashtirish"""
        result = data1.copy()
        
        for key, value in data2.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = JsonHelper.merge_json(result[key], value)
            elif key in result and isinstance(result[key], list) and isinstance(value, list):
                result[key] = list(set(result[key] + value))
            else:
                result[key] = value
        
        return result


class TimeHelper:
    """Vaqt bilan ishlash uchun yordamchi funksiyalar"""
    
    @staticmethod
    def get_current_timestamp() -> str:
        """Joriy vaqtni ISO formatida olish"""
        return datetime.now().isoformat()
    
    @staticmethod
    def format_time(seconds: float) -> str:
        """Vaqtni formatlash (sekund -> HH:MM:SS)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"
    
    @staticmethod
    def parse_time(time_str: str) -> Optional[float]:
        """Vaqtni parse qilish (HH:MM:SS -> sekund)"""
        try:
            parts = time_str.split(':')
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            elif len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
            else:
                return float(time_str)
        except Exception as e:
            logger.error(f"Vaqtni parse qilishda xatolik: {e}")
            return None
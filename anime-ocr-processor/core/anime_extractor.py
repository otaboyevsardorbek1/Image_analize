"""
Anime ma'lumotlarini aniqlash va chiqarish
"""
import re
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class AnimeInfoExtractor:
    """Anime ma'lumotlarini avtomatik aniqlash"""
    
    # Anime nomlari patterns
    ANIME_PATTERNS = [
        # Asosiy patternlar
        r'Anime\s*[:\-]?\s*([^\n]+)',
        r'anime\s*name\s*[:\-]?\s*([^\n]+)',
        r'Anime\s*Name\s*[:\-]?\s*([^\n]+)',
        r'Anime\s*[:\-]\s*([^@\n]+)',
        r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:season|Season)\s+\d+',
        r'"([^"]+)"\s+(?:anime|manga|series)',
        r'「([^」]+)」',  # Yaponcha qavs
        r'『([^』]+)』',  # Yaponcha qavs
        r'《([^》]+)》',  # Xitoycha qavs
    ]
    
    # Fasl patterns
    SEASON_PATTERNS = [
        r'season\s*(\d+)',
        r'Season\s*(\d+)',
        r'S(\d+)',
        r'第\s*(\d+)\s*期',  # Yaponcha
        r'сезон\s*(\d+)',    # Ruscha
        r'sezon\s*(\d+)',    # Turkcha
        r'シーズン(\d+)',     # Yaponcha
    ]
    
    # Epizod patterns
    EPISODE_PATTERNS = [
        r'episode\s*(\d+)',
        r'Episode\s*(\d+)',
        r'Ep\s*(\d+)',
        r'E(\d+)',
        r'第\s*(\d+)\s*話',  # Yaponcha
        r'эпизод\s*(\d+)',   # Ruscha
        r'bölüm\s*(\d+)',    # Turkcha
        r'エピソード(\d+)',   # Yaponcha
    ]
    
    # Qahramon patterns
    CHARACTER_PATTERNS = [
        r'Character\s*[:\-]?\s*([^\n]+)',
        r'@([A-Za-z0-9_]+)',  # @Username
        r'キャラクター[:\-]?\s*([^\n]+)',  # Yaponcha
        r'персонаж[:\-]?\s*([^\n]+)',      # Ruscha
        r'karakter[:\-]?\s*([^\n]+)',       # Turkcha
    ]
    
    # Yil patterns
    YEAR_PATTERNS = [
        r'\b(19|20)\d{2}\b',  # 1999, 2023
        r'released?\s+in\s+(\d{4})',
        r'(\d{4})\s+anime',
    ]
    
    # Studiya patterns
    STUDIO_PATTERNS = [
        r'Studio\s*[:\-]?\s*([^\n]+)',
        r'by\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+studio',
    ]
    
    @staticmethod
    def extract_anime_name(text: str) -> List[str]:
        """Matndan anime nom(lar)ini chiqarish"""
        anime_names = []
        
        if not text:
            return anime_names
        
        # Patternlar orqali qidirish
        for pattern in AnimeInfoExtractor.ANIME_PATTERNS:
            try:
                matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    cleaned = match.strip(' :-\n\t.,"\'"')
                    if cleaned and len(cleaned) > 2 and cleaned not in anime_names:
                        # Takrorlanmasligi uchun
                        is_duplicate = False
                        for existing in anime_names:
                            if cleaned.lower() in existing.lower() or existing.lower() in cleaned.lower():
                                if len(cleaned) > len(existing):
                                    anime_names.remove(existing)
                                    anime_names.append(cleaned)
                                is_duplicate = True
                                break
                        
                        if not is_duplicate:
                            anime_names.append(cleaned)
            except Exception as e:
                logger.debug(f"Pattern xatosi: {e}")
        
        # Qatorlarni tahlil qilish
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            
            # "Anime:" formatini tekshirish
            if 'anime' in line_lower and ':' in line:
                parts = line.split(':', 1)
                if len(parts) > 1:
                    name = parts[1].strip()
                    if name and len(name) > 2:
                        if name not in anime_names:
                            anime_names.append(name)
            
            # "anime name" formatini tekshirish
            if 'anime name' in line_lower and ':' in line:
                parts = line.split(':', 1)
                if len(parts) > 1:
                    name = parts[1].strip()
                    if name and len(name) > 2:
                        if name not in anime_names:
                            anime_names.append(name)
        
        # Eng uzun nomni birinchi o'ringa qo'yish
        anime_names.sort(key=len, reverse=True)
        
        return anime_names[:5]  # Eng ko'pi bilan 5 ta nom
    
    @staticmethod
    def extract_season_info(text: str) -> Optional[str]:
        """Fasl ma'lumotlarini chiqarish"""
        if not text:
            return None
        
        for pattern in AnimeInfoExtractor.SEASON_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                season_num = match.group(1)
                return f"Season {season_num}"
        
        return None
    
    @staticmethod
    def extract_episode_info(text: str) -> Optional[str]:
        """Epizod ma'lumotlarini chiqarish"""
        if not text:
            return None
        
        for pattern in AnimeInfoExtractor.EPISODE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                episode_num = match.group(1)
                return f"Episode {episode_num}"
        
        return None
    
    @staticmethod
    def extract_characters(text: str) -> List[str]:
        """Qahramon nomlarini chiqarish"""
        characters = []
        
        if not text:
            return characters
        
        for pattern in AnimeInfoExtractor.CHARACTER_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                cleaned = match.strip()
                if cleaned and len(cleaned) > 2 and cleaned not in characters:
                    characters.append(cleaned)
        
        return characters[:10]  # Eng ko'pi bilan 10 ta
    
    @staticmethod
    def extract_year(text: str) -> Optional[int]:
        """Yil ma'lumotini chiqarish"""
        if not text:
            return None
        
        for pattern in AnimeInfoExtractor.YEAR_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    year = int(match.group(1))
                    if 1980 <= year <= 2030:  # Haqiqiy yil oralig'i
                        return year
                except:
                    pass
        
        return None
    
    @staticmethod
    def extract_studio(text: str) -> Optional[str]:
        """Studiya nomini chiqarish"""
        if not text:
            return None
        
        for pattern in AnimeInfoExtractor.STUDIO_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                studio = match.group(1).strip()
                if studio and len(studio) > 2:
                    return studio
        
        return None
    
    @staticmethod
    def calculate_confidence(text: str, extracted_names: List[str]) -> float:
        """Ishonch darajasini hisoblash"""
        confidence = 0.0
        
        if not text:
            return confidence
        
        text_lower = text.lower()
        
        # Anime kalit so'zlari mavjudligi
        anime_keywords = ['anime', 'manga', 'season', 'episode', 'character', 'title']
        for keyword in anime_keywords:
            if keyword in text_lower:
                confidence += 0.05
        
        # Anime nomi mavjudligi
        if extracted_names:
            confidence += 0.3
            
            # Nom uzunligi
            for name in extracted_names:
                if len(name) > 10:
                    confidence += 0.05
                if any(word in name.lower() for word in ['no', 'the', 'of', 'and']):
                    confidence += 0.02
        
        # @ belgisi (social media)
        if '@' in text:
            confidence += 0.03
        
        # Raqamlar mavjudligi (fasl/epizod)
        if re.search(r'\b\d+\b', text):
            confidence += 0.05
        
        # URL mavjudligi
        if 'http' in text_lower or 'www.' in text_lower:
            confidence += 0.02
        
        # Qatorlar soni
        lines = text.split('\n')
        if len(lines) > 3:
            confidence += 0.05
        
        # Yaponcha belgilar mavjudligi
        if any('\u3040' <= char <= '\u30FF' or '\u4E00' <= char <= '\u9FFF' for char in text):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    @staticmethod
    def extract_all_info(text: str) -> Dict[str, Any]:
        """
        Barcha ma'lumotlarni chiqarish
        
        Returns:
            {
                'anime_names': List[str],
                'main_anime': str,
                'season': Optional[str],
                'episode': Optional[str],
                'characters': List[str],
                'year': Optional[int],
                'studio': Optional[str],
                'confidence': float
            }
        """
        anime_names = AnimeInfoExtractor.extract_anime_name(text)
        
        return {
            'anime_names': anime_names,
            'main_anime': anime_names[0] if anime_names else None,
            'season': AnimeInfoExtractor.extract_season_info(text),
            'episode': AnimeInfoExtractor.extract_episode_info(text),
            'characters': AnimeInfoExtractor.extract_characters(text),
            'year': AnimeInfoExtractor.extract_year(text),
            'studio': AnimeInfoExtractor.extract_studio(text),
            'confidence': AnimeInfoExtractor.calculate_confidence(text, anime_names)
        }
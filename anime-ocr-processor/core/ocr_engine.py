"""
Ko'p tilli OCR tizimi
"""
import asyncio
import pytesseract
from PIL import Image
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class MultiLanguageOCR:
    """Ko'p tilli OCR tizimi"""
    
    SUPPORTED_LANGUAGES = {
        'en': 'eng',      # Inglizcha
        'ja': 'jpn',      # Yaponcha
        'ko': 'kor',      # Koreyscha
        'ru': 'rus',      # Ruscha
        'es': 'spa',      # Ispancha
        'tr': 'tur',      # Turkcha
        'ar': 'ara',      # Arabcha
        'zh': 'chi_sim',  # Xitoycha (soddalashtirilgan)
        'pt': 'por',      # Portugalcha
        'fr': 'fra',      # Fransuzcha
        'de': 'deu',      # Nemischa
        'it': 'ita',      # Italyancha
        'nl': 'nld',      # Gollandcha
        'pl': 'pol',      # Polyakcha
        'uk': 'ukr',      # Ukraincha
    }
    
    def __init__(self, tesseract_path: str = None, languages: List[str] = None):
        """
        OCR tizimini ishga tushirish
        
        Args:
            tesseract_path: Tesseract OCR yo'li
            languages: Qo'llab-quvvatlanadigan tillar
        """
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self.languages = languages or ['en', 'ja']
        self.detected_text_cache = {}
        
        logger.info(f"OCR tizimi ishga tushirildi. Tillar: {', '.join(self.languages)}")
    
    def detect_language(self, text: str) -> str:
        """Matn tilini aniqlash"""
        if not text.strip():
            return 'en'
        
        # Unicode bloklari bo'yicha aniqlash
        text_lower = text.lower()
        
        # Yaponcha (Hiragana, Katakana)
        jp_ranges = [
            (0x3040, 0x309F),  # Hiragana
            (0x30A0, 0x30FF),  # Katakana
            (0x4E00, 0x9FFF),  # Kanji
        ]
        
        # Koreyscha (Hangul)
        ko_ranges = [(0xAC00, 0xD7AF)]
        
        # Ruscha (Cyrillic)
        ru_ranges = [(0x0400, 0x04FF)]
        
        # Arabcha
        ar_ranges = [(0x0600, 0x06FF)]
        
        # Xitoycha (simplified)
        zh_ranges = [(0x4E00, 0x9FFF)]
        
        counts = {'en': 0, 'ja': 0, 'ko': 0, 'ru': 0, 'ar': 0, 'zh': 0}
        
        for char in text:
            code = ord(char)
            
            # Yaponcha
            for start, end in jp_ranges:
                if start <= code <= end:
                    counts['ja'] += 1
                    break
            
            # Koreyscha
            for start, end in ko_ranges:
                if start <= code <= end:
                    counts['ko'] += 1
                    break
            
            # Ruscha
            for start, end in ru_ranges:
                if start <= code <= end:
                    counts['ru'] += 1
                    break
            
            # Arabcha
            for start, end in ar_ranges:
                if start <= code <= end:
                    counts['ar'] += 1
                    break
            
            # Xitoycha
            for start, end in zh_ranges:
                if start <= code <= end:
                    counts['zh'] += 1
                    break
            
            # Inglizcha (ASCII)
            if 65 <= code <= 90 or 97 <= code <= 122:
                counts['en'] += 1
        
        # Eng ko'p uchragan tilni qaytarish
        max_lang = max(counts.items(), key=lambda x: x[1])
        return max_lang[0] if max_lang[1] > 0 else 'en'
    
    async def extract_text(self, image: Image.Image, lang: str = None) -> str:
        """
        Rasmdan matn chiqarish
        
        Args:
            image: PIL Image obyekti
            lang: Til kodi (agar None bo'lsa, avto aniqlash)
        
        Returns:
            Chiqarilgan matn
        """
        try:
            if lang and lang in self.SUPPORTED_LANGUAGES:
                tesseract_lang = self.SUPPORTED_LANGUAGES[lang]
            else:
                tesseract_lang = '+'.join([self.SUPPORTED_LANGUAGES[l] for l in self.languages if l in self.SUPPORTED_LANGUAGES])
            
            # OCR parametrlari
            config = '--psm 6 --oem 3 -c preserve_interword_spaces=1'
            
            # Asinxron OCR
            text = await asyncio.get_event_loop().run_in_executor(
                None,
                pytesseract.image_to_string,
                image,
                lang=tesseract_lang,
                config=config
            )
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"OCR xatosi: {e}")
            return ""
    
    async def extract_text_with_lang(self, image: Image.Image, 
                                    languages: List[str] = None) -> Dict[str, str]:
        """
        Turli tillarda matn chiqarish
        
        Args:
            image: PIL Image obyekti
            languages: Tillar ro'yxati
        
        Returns:
            Til -> matn lug'ati
        """
        if languages is None:
            languages = self.languages
        
        results = {}
        for lang in languages:
            if lang in self.SUPPORTED_LANGUAGES:
                try:
                    text = await self.extract_text(image, lang)
                    if text.strip():
                        results[lang] = text
                except Exception as e:
                    logger.warning(f"Til {lang} uchun OCR xatosi: {e}")
        
        return results
    
    def extract_text_sync(self, image: Image.Image, lang: str = None) -> str:
        """Sinxron OCR (test uchun)"""
        if lang and lang in self.SUPPORTED_LANGUAGES:
            tesseract_lang = self.SUPPORTED_LANGUAGES[lang]
        else:
            tesseract_lang = '+'.join([self.SUPPORTED_LANGUAGES[l] for l in self.languages if l in self.SUPPORTED_LANGUAGES])
        
        config = '--psm 6 --oem 3'
        return pytesseract.image_to_string(image, lang=tesseract_lang, config=config).strip()
import asyncio
import json
import os
import re
import cv2
import numpy as np
import aiohttp
import sqlite3
from typing import List, Dict, Any, Optional, AsyncIterator
from dataclasses import dataclass, asdict
from datetime import datetime
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import aiofiles
from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler
import hashlib
import warnings
from concurrent.futures import ThreadPoolExecutor
import pytz

# Log konfiguratsiyasi
log_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s')

# File handler
file_handler = RotatingFileHandler('anime_ocr_processor.log', maxBytes=10*1024*1024, backupCount=5)
file_handler.setFormatter(log_formatter)
file_handler.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(log_formatter)
console_handler.setLevel(logging.DEBUG)

# Root logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Xatoliklarni o'chirish
warnings.filterwarnings('ignore')

@dataclass
class AnimeInfo:
    """Anime ma'lumotlari strukturasi"""
    file_name: str
    extracted_text: str
    anime_name: Optional[str] = None
    anime_names: List[str] = None
    season_info: Optional[str] = None
    episode_info: Optional[str] = None
    character_names: List[str] = None
    confidence_score: float = 0.0
    processing_time: float = 0.0
    file_hash: str = None
    metadata: Dict[str, Any] = None
    detected_language: str = "en"
    timestamp: str = None
    
    def __post_init__(self):
        if self.anime_names is None:
            self.anime_names = []
        if self.character_names is None:
            self.character_names = []
        if self.metadata is None:
            self.metadata = {}
        if self.timestamp is None:
            self.timestamp = datetime.now(pytz.UTC).isoformat()
    
    def to_dict(self):
        return asdict(self)


class AdvancedImagePreprocessor:
    """Rasmni mukammal qayta ishlash klassi"""
    
    @staticmethod
    def auto_rotate(image: Image.Image) -> Image.Image:
        """Avtomatik aylantirish (OCR aniqlikni oshirish uchun)"""
        try:
            # OpenCV orqali aylantirish burchagini aniqlash
            open_cv_image = np.array(image)
            gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
            
            # Tekis chiziqlarni aniqlash
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
            
            if lines is not None:
                angles = []
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                    if abs(angle) < 45:  # Faqat kichik burchaklar
                        angles.append(angle)
                
                if angles:
                    median_angle = np.median(angles)
                    if abs(median_angle) > 0.5:  # Faqat sezilarli aylantirish
                        image = image.rotate(-median_angle, expand=True, resample=Image.BICUBIC)
                        
        except Exception as e:
            logger.warning(f"Aylantirishda xatolik: {e}")
        
        return image
    
    @staticmethod
    def remove_noise(image: Image.Image) -> Image.Image:
        """Shovqinni olib tashlash"""
        # Median filtr
        image = image.filter(ImageFilter.MedianFilter(size=3))
        
        # Gaussian blur (yengil)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.5))
        
        return image
    
    @staticmethod
    def enhance_text_contrast(image: Image.Image) -> Image.Image:
        """Matn kontrastini oshirish"""
        # CLAHE (Contrast Limited Adaptive Histogram Equalization) usuliga o'xshash
        open_cv_image = np.array(image)
        
        if len(open_cv_image.shape) == 2:
            # Oq-qora
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced = clahe.apply(open_cv_image)
        else:
            # Rangli
            lab = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            cl = clahe.apply(l)
            enhanced = cv2.merge((cl, a, b))
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            enhanced = Image.fromarray(enhanced).convert('L')
        
        return Image.fromarray(enhanced)
    
    @staticmethod
    def detect_text_regions(image: Image.Image) -> List[tuple]:
        """Matn bo'laklarini aniqlash"""
        open_cv_image = np.array(image)
        
        # Matn bloklarini aniqlash (EAST text detector o'rniga soddalashtirilgan)
        gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY) if len(open_cv_image.shape) == 3 else open_cv_image
        
        # Adaptiv threshold
        binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                      cv2.THRESH_BINARY, 11, 2)
        
        # Konturlarni topish
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 20 and h > 10:  # Kichik nuqtalarni chetlab o'tish
                regions.append((x, y, x+w, y+h))
        
        return regions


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
    }
    
    ANIME_KEYWORDS = {
        'en': ['anime', 'name', 'season', 'episode', 'character', 'manga', 'title', 'series'],
        'ja': ['アニメ', '名前', 'シーズン', 'エピソード', 'キャラクター', '漫画', 'タイトル'],
        'ru': ['аниме', 'название', 'сезон', 'серия', 'персонаж', 'манга'],
        'tr': ['anime', 'isim', 'sezon', 'bölüm', 'karakter', 'manga'],
        'es': ['anime', 'nombre', 'temporada', 'episodio', 'personaje', 'manga'],
    }
    
    def __init__(self, tesseract_path: str = None):
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self.detected_text_cache = {}
    
    def detect_language(self, text: str) -> str:
        """Matn tilini aniqlash"""
        if not text.strip():
            return 'en'
        
        # Oddiy til aniqlash (asosiy so'zlar orqali)
        text_lower = text.lower()
        
        # Inglizcha so'zlar
        en_words = ['anime', 'name', 'the', 'and', 'is', 'in', 'to']
        en_count = sum(1 for word in en_words if word in text_lower)
        
        # Yaponcha belgilar
        jp_chars = ['ア', 'イ', 'ウ', 'エ', 'オ', 'カ', 'キ', 'ク', 'ケ', 'コ']
        jp_count = sum(1 for char in jp_chars if char in text)
        
        # Koreyscha belgilar
        ko_chars = ['가', '나', '다', '라', '마', '바', '사', '아', '자', '차']
        ko_count = sum(1 for char in ko_chars if char in text)
        
        # Ruscha belgilar
        ru_chars = ['а', 'б', 'в', 'г', 'д', 'е', 'ё', 'ж', 'з', 'и']
        ru_count = sum(1 for char in ru_chars if char in text_lower)
        
        counts = {'en': en_count, 'ja': jp_count, 'ko': ko_count, 'ru': ru_count}
        return max(counts.items(), key=lambda x: x[1])[0]
    
    async def extract_text_with_lang(self, image: Image.Image, 
                                    languages: List[str] = None) -> Dict[str, str]:
        """Turli tillarda matn chiqarish"""
        if languages is None:
            languages = ['en', 'ja']
        
        results = {}
        for lang in languages:
            if lang in self.SUPPORTED_LANGUAGES:
                tesseract_lang = self.SUPPORTED_LANGUAGES[lang]
                
                try:
                    text = await asyncio.get_event_loop().run_in_executor(
                        None,
                        pytesseract.image_to_string,
                        image,
                        lang=tesseract_lang,
                        config='--psm 6 --oem 3 -c preserve_interword_spaces=1'
                    )
                    
                    if text.strip():
                        results[lang] = text
                        
                except Exception as e:
                    logger.warning(f"Til {lang} uchun OCR xatosi: {e}")
        
        return results


class AnimeInfoExtractor:
    """Anime ma'lumotlarini avtomatik aniqlash"""
    
    # Anime nomlari patterns
    ANIME_PATTERNS = [
        r'Anime\s*[:\-]?\s*([^\n]+)',  # Anime: Naruto
        r'anime\s*name\s*[:\-]?\s*([^\n]+)',  # anime name - One Piece
        r'Anime\s*Name\s*[:\-]?\s*([^\n]+)',  # Anime Name: Bleach
        r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:season|Season)\s+\d+',  # Attack on Titan Season 4
        r'Anime\s*[:\-]\s*([^@\n]+)',  # Anime - @user dan oldin
    ]
    
    # Character patterns
    CHARACTER_PATTERNS = [
        r'Character\s*[:\-]?\s*([^\n]+)',
        r'@([A-Za-z0-9_]+)',  # @Username
    ]
    
    @staticmethod
    def extract_anime_name(text: str) -> List[str]:
        """Matndan anime nom(lar)ini chiqarish"""
        anime_names = []
        
        # Patternlar orqali qidirish
        for pattern in AnimeInfoExtractor.ANIME_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                cleaned = match.strip(' :-\n\t.,')
                if cleaned and len(cleaned) > 2 and cleaned not in anime_names:
                    anime_names.append(cleaned)
        
        # Qatorlarni tahlil qilish
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            if 'anime' in line_lower and ':' in line:
                parts = line.split(':', 1)
                if len(parts) > 1:
                    name = parts[1].strip()
                    if name and name not in anime_names:
                        anime_names.append(name)
        
        return anime_names
    
    @staticmethod
    def extract_season_info(text: str) -> Optional[str]:
        """Fasl ma'lumotlarini chiqarish"""
        season_patterns = [
            r'season\s*(\d+)',
            r'Season\s*(\d+)',
            r'S(\d+)',
            r'第\s*(\d+)\s*期',  # Yaponcha
            r'сезон\s*(\d+)',  # Ruscha
        ]
        
        for pattern in season_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return f"Season {match.group(1)}"
        
        return None
    
    @staticmethod
    def extract_episode_info(text: str) -> Optional[str]:
        """Epizod ma'lumotlarini chiqarish"""
        episode_patterns = [
            r'episode\s*(\d+)',
            r'Episode\s*(\d+)',
            r'Ep\s*(\d+)',
            r'第\s*(\d+)\s*話',  # Yaponcha
            r'эпизод\s*(\d+)',  # Ruscha
        ]
        
        for pattern in episode_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return f"Episode {match.group(1)}"
        
        return None
    
    @staticmethod
    def calculate_confidence(text: str, extracted_names: List[str]) -> float:
        """Ishonch darajasini hisoblash"""
        confidence = 0.0
        
        # Anime kalit so'zlari mavjudligi
        anime_keywords = ['anime', 'manga', 'season', 'episode', 'character', 'title']
        for keyword in anime_keywords:
            if keyword.lower() in text.lower():
                confidence += 0.1
        
        # Anime nomi mavjudligi
        if extracted_names:
            confidence += 0.3
            
            # Nom uzunligi
            for name in extracted_names:
                if len(name) > 10:
                    confidence += 0.1
                if any(word in name.lower() for word in ['no', 'the', 'of', 'and']):
                    confidence += 0.05
        
        # @ belgisi (social media)
        if '@' in text:
            confidence += 0.05
        
        # Raqamlar mavjudligi (fasl/epizod)
        if re.search(r'\b\d+\b', text):
            confidence += 0.05
        
        return min(confidence, 1.0)


class DatabaseManager:
    """Ma'lumotlar bazasi boshqaruvi"""
    
    def __init__(self, db_path: str = "anime_ocr.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Ma'lumotlar bazasini ishga tushirish"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Asosiy jadval
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS anime_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                file_hash TEXT UNIQUE NOT NULL,
                extracted_text TEXT,
                anime_names TEXT,
                main_anime_name TEXT,
                season_info TEXT,
                episode_info TEXT,
                character_names TEXT,
                confidence_score REAL,
                detected_language TEXT,
                processing_time REAL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Statistikalar jadvali
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                total_images INTEGER DEFAULT 0,
                successful_ocr INTEGER DEFAULT 0,
                avg_confidence REAL DEFAULT 0,
                most_common_anime TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Indekslar
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_hash ON anime_images(file_hash)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_anime_name ON anime_images(main_anime_name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON anime_images(created_at)')
        
        conn.commit()
        conn.close()
    
    async def save_anime_info(self, anime_info: AnimeInfo):
        """Anime ma'lumotlarini saqlash"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO anime_images 
                (file_name, file_hash, extracted_text, anime_names, main_anime_name, 
                 season_info, episode_info, character_names, confidence_score, 
                 detected_language, processing_time, metadata, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (
                anime_info.file_name,
                anime_info.file_hash,
                anime_info.extracted_text,
                json.dumps(anime_info.anime_names),
                anime_info.anime_name if anime_info.anime_name else None,
                anime_info.season_info,
                anime_info.episode_info,
                json.dumps(anime_info.character_names),
                anime_info.confidence_score,
                anime_info.detected_language,
                anime_info.processing_time,
                json.dumps(anime_info.metadata)
            ))
            
            conn.commit()
            logger.info(f"Ma'lumotlar bazasiga saqlandi: {anime_info.file_name}")
            
        except Exception as e:
            logger.error(f"Ma'lumotlar bazasiga saqlashda xatolik: {e}")
            conn.rollback()
            
        finally:
            conn.close()
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Statistikani olish"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Umumiy statistika
            cursor.execute('SELECT COUNT(*) as total, AVG(confidence_score) as avg_conf FROM anime_images')
            total, avg_conf = cursor.fetchone()
            
            # Eng ko'p uchraydigan anime
            cursor.execute('''
                SELECT main_anime_name, COUNT(*) as count 
                FROM anime_images 
                WHERE main_anime_name IS NOT NULL 
                GROUP BY main_anime_name 
                ORDER BY count DESC 
                LIMIT 5
            ''')
            top_anime = cursor.fetchall()
            
            # Kunlik statistika
            cursor.execute('''
                SELECT DATE(created_at) as date, COUNT(*) as count
                FROM anime_images
                GROUP BY DATE(created_at)
                ORDER BY date DESC
                LIMIT 7
            ''')
            daily_stats = cursor.fetchall()
            
            return {
                'total_images': total or 0,
                'average_confidence': round(avg_conf or 0, 2),
                'top_anime': [{'name': name, 'count': count} for name, count in top_anime],
                'daily_statistics': [{'date': date, 'count': count} for date, count in daily_stats]
            }
            
        finally:
            conn.close()


class AsyncImageProcessor:
    """Asinxron rasm protsessori"""
    
    def __init__(self, 
                 tesseract_path: str = None,
                 max_workers: int = 10,
                 db_path: str = "anime_ocr.db"):
        
        self.ocr = MultiLanguageOCR(tesseract_path)
        self.preprocessor = AdvancedImagePreprocessor()
        self.anime_extractor = AnimeInfoExtractor()
        self.db_manager = DatabaseManager(db_path)
        
        self.max_workers = max_workers
        self.semaphore = asyncio.Semaphore(max_workers)
        self.thread_pool = ThreadPoolExecutor(max_workers=max_workers)
        
        # Stats
        self.processed_count = 0
        self.success_count = 0
        self.failed_count = 0
    
    def calculate_file_hash(self, file_path: str) -> str:
        """Fayl hashini hisoblash"""
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    
    async def process_single_image(self, image_path: str) -> Optional[AnimeInfo]:
        """Bitta rasmdan barcha ma'lumotlarni olish"""
        start_time = asyncio.get_event_loop().time()
        
        async with self.semaphore:
            try:
                logger.info(f"Qayta ishlanmoqda: {image_path}")
                
                # Fayl hash
                file_hash = await asyncio.get_event_loop().run_in_executor(
                    None, self.calculate_file_hash, image_path
                )
                
                # Rasmni yuklash va qayta ishlash
                original_image = Image.open(image_path)
                
                # Qayta ishlash zanjiri
                processed_image = original_image.copy()
                
                # 1. Avtomatik aylantirish
                processed_image = self.preprocessor.auto_rotate(processed_image)
                
                # 2. Rang rejimi
                if processed_image.mode != 'L':
                    processed_image = processed_image.convert('L')
                
                # 3. Shovqinni olib tashlash
                processed_image = self.preprocessor.remove_noise(processed_image)
                
                # 4. Kontrastni oshirish
                processed_image = self.preprocessor.enhance_text_contrast(processed_image)
                
                # 5. Matnni chiqarish (ko'p tilli)
                ocr_results = await self.ocr.extract_text_with_lang(
                    processed_image, 
                    languages=['en', 'ja', 'ru', 'tr']
                )
                
                # Eng yaxshi natijani tanlash
                extracted_text = ""
                detected_lang = "en"
                
                if ocr_results:
                    # Eng uzun matnni tanlash
                    best_lang = max(ocr_results.items(), key=lambda x: len(x[1]))
                    detected_lang, extracted_text = best_lang
                
                if not extracted_text.strip():
                    # Agar OCR ishlamasa, original rasmdan urinib ko'rish
                    extracted_text = await asyncio.get_event_loop().run_in_executor(
                        None,
                        pytesseract.image_to_string,
                        original_image,
                        config='--psm 6 --oem 3'
                    )
                
                # Matnni tozalash
                extracted_text = self.clean_text(extracted_text)
                
                # Anime ma'lumotlarini chiqarish
                anime_names = self.anime_extractor.extract_anime_name(extracted_text)
                main_anime_name = anime_names[0] if anime_names else None
                season_info = self.anime_extractor.extract_season_info(extracted_text)
                episode_info = self.anime_extractor.extract_episode_info(extracted_text)
                confidence = self.anime_extractor.calculate_confidence(extracted_text, anime_names)
                
                # Fayl metadata
                metadata = {
                    'file_path': image_path,
                    'file_size': os.path.getsize(image_path),
                    'image_size': original_image.size,
                    'image_mode': original_image.mode,
                    'ocr_languages_tried': list(ocr_results.keys()),
                }
                
                # AnimeInfo obyekti
                anime_info = AnimeInfo(
                    file_name=os.path.basename(image_path),
                    extracted_text=extracted_text,
                    anime_name=main_anime_name,
                    anime_names=anime_names,
                    season_info=season_info,
                    episode_info=episode_info,
                    confidence_score=confidence,
                    processing_time=asyncio.get_event_loop().time() - start_time,
                    file_hash=file_hash,
                    metadata=metadata,
                    detected_language=detected_lang
                )
                
                # Ma'lumotlar bazasiga saqlash
                await self.db_manager.save_anime_info(anime_info)
                
                self.processed_count += 1
                self.success_count += 1
                
                return anime_info
                
            except Exception as e:
                logger.error(f"Rasm qayta ishlash xatosi ({image_path}): {e}")
                self.processed_count += 1
                self.failed_count += 1
                return None
    
    def clean_text(self, text: str) -> str:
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
        
        # Maxsus belgilarni tozalash
        cleaned = re.sub(r'\s+', ' ', cleaned)  # Ko'p bo'sh joylar
        cleaned = re.sub(r'\t+', ' ', cleaned)  # Tablatorlar
        
        return cleaned
    
    async def process_directory(self, directory_path: str, 
                               recursive: bool = False) -> List[AnimeInfo]:
        """Papkadagi barcha rasmlarni qayta ishlash"""
        supported_ext = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp', '.gif'}
        
        image_paths = []
        if recursive:
            for root, _, files in os.walk(directory_path):
                for file in files:
                    if Path(file).suffix.lower() in supported_ext:
                        image_paths.append(os.path.join(root, file))
        else:
            for ext in supported_ext:
                image_paths.extend(Path(directory_path).glob(f'*{ext}'))
                image_paths.extend(Path(directory_path).glob(f'*{ext.upper()}'))
        
        logger.info(f"Topildi {len(image_paths)} ta rasm fayli")
        
        # Barcha rasmlarni parallel qayta ishlash
        tasks = [self.process_single_image(str(path)) for path in image_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Natijalarni tozalash
        anime_infos = []
        for result in results:
            if isinstance(result, Exception):
                continue
            if result:
                anime_infos.append(result)
        
        return anime_infos
    
    async def process_batch(self, image_paths: List[str]) -> List[AnimeInfo]:
        """Rasmlar ro'yxatini qayta ishlash"""
        tasks = [self.process_single_image(path) for path in image_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return [r for r in results if r and not isinstance(r, Exception)]
    
    async def export_to_json(self, anime_infos: List[AnimeInfo], 
                            output_path: str = "anime_data_export.json"):
        """JSON formatida eksport qilish"""
        data = {
            'export_date': datetime.now(pytz.UTC).isoformat(),
            'total_records': len(anime_infos),
            'success_rate': f"{(self.success_count/self.processed_count*100):.1f}%" if self.processed_count > 0 else "0%",
            'data': [info.to_dict() for info in anime_infos]
        }
        
        async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(data, ensure_ascii=False, indent=2))
        
        logger.info(f"Eksport qilindi: {output_path} ({len(anime_infos)} ta yozuv)")
        return output_path
    
    async def export_to_csv(self, anime_infos: List[AnimeInfo], 
                           output_path: str = "anime_data_export.csv"):
        """CSV formatida eksport qilish"""
        import csv
        
        if not anime_infos:
            return None
        
        # CSV ustunlari
        fieldnames = [
            'file_name', 'anime_name', 'anime_names', 'season_info', 
            'episode_info', 'confidence_score', 'detected_language',
            'processing_time', 'file_hash', 'timestamp'
        ]
        
        async with aiofiles.open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(await f, fieldnames=fieldnames)
            await writer.writeheader()
            
            for info in anime_infos:
                row = {
                    'file_name': info.file_name,
                    'anime_name': info.anime_name or '',
                    'anime_names': '; '.join(info.anime_names),
                    'season_info': info.season_info or '',
                    'episode_info': info.episode_info or '',
                    'confidence_score': info.confidence_score,
                    'detected_language': info.detected_language,
                    'processing_time': info.processing_time,
                    'file_hash': info.file_hash,
                    'timestamp': info.timestamp
                }
                await writer.writerow(row)
        
        logger.info(f"CSV eksport qilindi: {output_path}")
        return output_path


class WebInterface:
    """Oddiy web interfeys (Flask asosida)"""
    
    @staticmethod
    def generate_html_report(anime_infos: List[AnimeInfo], 
                           statistics: Dict[str, Any]) -> str:
        """HTML hisobot yaratish"""
        html_template = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Anime OCR Analysis Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 20px rgba(0,0,0,0.1); }
                .header { text-align: center; margin-bottom: 40px; }
                .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 40px; }
                .stat-card { background: #e3f2fd; padding: 20px; border-radius: 8px; text-align: center; }
                .stat-value { font-size: 2em; font-weight: bold; color: #1976d2; }
                .stat-label { color: #666; }
                table { width: 100%; border-collapse: collapse; margin-top: 20px; }
                th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #ddd; }
                th { background-color: #1976d2; color: white; }
                tr:hover { background-color: #f5f5f5; }
                .anime-name { font-weight: bold; color: #d32f2f; }
                .confidence-high { color: #388e3c; }
                .confidence-medium { color: #f57c00; }
                .confidence-low { color: #d32f2f; }
                .export-buttons { margin: 30px 0; }
                .btn { padding: 10px 20px; background: #1976d2; color: white; text-decoration: none; border-radius: 5px; margin-right: 10px; }
                .btn:hover { background: #1565c0; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎌 Anime OCR Analysis Report</h1>
                    <p>Generated on {generated_date}</p>
                </div>
                
                <div class="stats">
                    <div class="stat-card">
                        <div class="stat-value">{total_images}</div>
                        <div class="stat-label">Total Images Processed</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{avg_confidence}%</div>
                        <div class="stat-label">Average Confidence</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{unique_anime}</div>
                        <div class="stat-label">Unique Anime Found</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{success_rate}</div>
                        <div class="stat-label">Success Rate</div>
                    </div>
                </div>
                
                <h2>📊 Top Anime Found</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Anime Name</th>
                            <th>Count</th>
                            <th>Percentage</th>
                        </tr>
                    </thead>
                    <tbody>
                        {top_anime_rows}
                    </tbody>
                </table>
                
                <h2>📝 Detailed Results</h2>
                <table>
                    <thead>
                        <tr>
                            <th>File Name</th>
                            <th>Anime Name</th>
                            <th>Other Names</th>
                            <th>Season/Episode</th>
                            <th>Confidence</th>
                            <th>Language</th>
                            <th>Processing Time</th>
                        </tr>
                    </thead>
                    <tbody>
                        {data_rows}
                    </tbody>
                </table>
                
                <div class="export-buttons">
                    <a href="/export/json" class="btn">📥 Export as JSON</a>
                    <a href="/export/csv" class="btn">📊 Export as CSV</a>
                    <a href="/export/html" class="btn">🌐 Export as HTML</a>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Statistikani tayyorlash
        unique_anime = len(set(info.anime_name for info in anime_infos if info.anime_name))
        success_rate = f"{(len(anime_infos) / (len(anime_infos) + 10) * 100):.1f}%"
        
        # Top anime qatorlari
        top_anime_data = statistics.get('top_anime', [])
        top_anime_rows = ""
        for i, anime in enumerate(top_anime_data[:10], 1):
            percentage = (anime['count'] / len(anime_infos) * 100) if anime_infos else 0
            top_anime_rows += f"""
                <tr>
                    <td>{i}</td>
                    <td class="anime-name">{anime['name']}</td>
                    <td>{anime['count']}</td>
                    <td>{percentage:.1f}%</td>
                </tr>
            """
        
        # Batafsil ma'lumotlar qatorlari
        data_rows = ""
        for info in anime_infos[:100]:  # Faqat dastlabki 100 tasi
            confidence_class = "confidence-high" if info.confidence_score > 0.7 else \
                              "confidence-medium" if info.confidence_score > 0.4 else "confidence-low"
            
            data_rows += f"""
                <tr>
                    <td>{info.file_name}</td>
                    <td class="anime-name">{info.anime_name or 'N/A'}</td>
                    <td>{'; '.join(info.anime_names[:3]) if info.anime_names else ''}</td>
                    <td>{info.season_info or ''} {info.episode_info or ''}</td>
                    <td class="{confidence_class}">{info.confidence_score:.2f}</td>
                    <td>{info.detected_language.upper()}</td>
                    <td>{info.processing_time:.2f}s</td>
                </tr>
            """
        
        # HTML ni to'ldirish
        html_content = html_template.format(
            generated_date=datetime.now(pytz.UTC).strftime("%Y-%m-%d %H:%M:%S"),
            total_images=len(anime_infos),
            avg_confidence=statistics.get('average_confidence', 0) * 100,
            unique_anime=unique_anime,
            success_rate=success_rate,
            top_anime_rows=top_anime_rows,
            data_rows=data_rows
        )
        
        return html_content


async def main():
    """Asosiy dastur funktsiyasi"""
    print("=" * 60)
    print("🎌 ADVANCED ANIME OCR PROCESSOR 🎌")
    print("=" * 60)
    
    # Sozlamalar
    IMAGES_DIRECTORY = "./rasmlar"  # O'zgartiring
    OUTPUT_DIR = "./output"
    TESSERACT_PATH = None  # Agar kerak bo'lsa
    
    # Chiqish papkasini yaratish
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Protsessor yaratish
    processor = AsyncImageProcessor(
        tesseract_path=TESSERACT_PATH,
        max_workers=7,
        db_path=os.path.join(OUTPUT_DIR, "anime_ocr.db")
    )
    
    try:
        # 1. Rasmlarni qayta ishlash
        print("\n1️⃣ Rasmlarni qayta ishlash...")
        anime_infos = await processor.process_directory(IMAGES_DIRECTORY, recursive=True)
        
        # 2. Statistikani olish
        print("\n2️⃣ Statistikani yig'ish...")
        statistics = await processor.db_manager.get_statistics()
        
        # 3. Natijalarni ko'rsatish
        print("\n3️⃣ NATIJALAR:")
        print(f"   ✅ Muvaffaqiyatli: {processor.success_count}")
        print(f"   ❌ Muvaffaqiyatsiz: {processor.failed_count}")
        print(f"   📊 O'rtacha ishonch: {statistics['average_confidence']:.2%}")
        
        if statistics['top_anime']:
            print("\n   🏆 Top Anime:")
            for anime in statistics['top_anime'][:5]:
                print(f"      • {anime['name']}: {anime['count']} marta")
        
        # 4. Eksport qilish
        print("\n4️⃣ Eksport qilish...")
        
        # JSON eksport
        json_path = os.path.join(OUTPUT_DIR, "anime_data.json")
        await processor.export_to_json(anime_infos, json_path)
        
        # CSV eksport
        csv_path = os.path.join(OUTPUT_DIR, "anime_data.csv")
        await processor.export_to_csv(anime_infos, csv_path)
        
        # HTML hisobot
        html_report = WebInterface.generate_html_report(anime_infos, statistics)
        html_path = os.path.join(OUTPUT_DIR, "report.html")
        async with aiofiles.open(html_path, 'w', encoding='utf-8') as f:
            await f.write(html_report)
        
        print(f"\n   ✅ JSON: {json_path}")
        print(f"   ✅ CSV: {csv_path}")
        print(f"   ✅ HTML: {html_path}")
        
        # 5. Namuna natijalarni ko'rsatish
        print("\n5️⃣ NAMUNA NATIJALAR:")
        if anime_infos:
            for i, info in enumerate(anime_infos[:3]):
                print(f"\n   📁 {info.file_name}:")
                print(f"      Anime: {info.anime_name or 'Aniqlanmadi'}")
                print(f"      Ishonsizlik: {info.confidence_score:.2%}")
                if info.extracted_text:
                    preview = info.extracted_text[:100] + "..." if len(info.extracted_text) > 100 else info.extracted_text
                    print(f"      Matn: {preview}")
        
        print(f"\n{'='*60}")
        print("✅ Barcha vazifalar muvaffaqiyatli yakunlandi!")
        print(f"{'='*60}")
        
        # Fayl yo'llarini qaytarish
        return {
            'anime_infos': anime_infos,
            'statistics': statistics,
            'export_files': {
                'json': json_path,
                'csv': csv_path,
                'html': html_path,
                'database': os.path.join(OUTPUT_DIR, "anime_ocr.db")
            }
        }
        
    except Exception as e:
        logger.error(f"Asosiy jarayonda xatolik: {e}")
        raise
    
    finally:
        # Tozalash
        processor.thread_pool.shutdown(wait=True)


async def batch_process_from_list(file_list_path: str):
    """Fayllar ro'yxatidan qayta ishlash"""
    if not os.path.exists(file_list_path):
        logger.error(f"Fayl topilmadi: {file_list_path}")
        return
    
    with open(file_list_path, 'r', encoding='utf-8') as f:
        image_paths = [line.strip() for line in f if line.strip()]
    
    processor = AsyncImageProcessor(max_workers=10)
    results = await processor.process_batch(image_paths)
    
    return results


if __name__ == "__main__":
    # Asosiy dasturni ishga tushirish
    try:
        results = asyncio.run(main())
        
        # Qo'shimcha: Real vaqtda monitoring
        print("\n🌐 Web interfeysni ishga tushirish uchun quyidagi buyruqni ishlating:")
        print("   python -m http.server 8000 --directory ./output")
        print("   Keyin brauzerdan: http://localhost:8000/report.html")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Dastur to'xtatildi!")
    except Exception as e:
        print(f"\n\n❌ Xatolik: {e}")
        import traceback
        traceback.print_exc()
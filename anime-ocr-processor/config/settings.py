"""
Konfiguratsiya sozlamalari
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .env faylini yuklash
load_dotenv()

# Asosiy papkalar
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')
OUTPUT_DIR = os.path.join(DATA_DIR, 'output')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# Papkalarni yaratish
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Ilova sozlamalari
APP_NAME = "Anime OCR Processor"
APP_VERSION = "2.0.0"
SECRET_KEY_rendom=os.urandom(24).hex()
SECRET_KEY = os.getenv('SECRET_KEY', SECRET_KEY_rendom)
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Server sozlamalari
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 5000))

# Ma'lumotlar bazasi
DATABASE_URL = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/data/anime_ocr.db')

# OCR sozlamalari
TESSERACT_PATH = os.getenv('TESSERACT_PATH', 'tesseract')
DEFAULT_LANGUAGES = os.getenv('DEFAULT_LANGUAGES', 'eng,jpn,kor,rus,tur,chi_sim').split(',')
CONFIDENCE_THRESHOLD = float(os.getenv('CONFIDENCE_THRESHOLD', 0.3))

# Fayl sozlamalari
MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 50 * 1024 * 1024))  # 50MB
ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp', '.gif'}

# Qayta ishlash sozlamalari
MAX_WORKERS = int(os.getenv('MAX_WORKERS', 4))
BATCH_SIZE = int(os.getenv('BATCH_SIZE', 10))
PROCESSING_TIMEOUT = int(os.getenv('PROCESSING_TIMEOUT', 300))  # 5 minut

# Log sozlamalari
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
LOG_FILE = os.path.join(LOGS_DIR, 'anime_ocr.log')
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB
LOG_BACKUP_COUNT = 5

# Web interfeys sozlamalari
SESSION_TIMEOUT = int(os.getenv('SESSION_TIMEOUT', 3600))  # 1 soat
UPLOAD_FOLDER = UPLOAD_DIR
PROCESSED_FOLDER = OUTPUT_DIR

# Til sozlamalari
LANGUAGE_MAP = {
    'en': 'English',
    'ja': 'Japanese',
    'ko': 'Korean',
    'ru': 'Russian',
    'tr': 'Turkish',
    'zh': 'Chinese',
    'ar': 'Arabic',
    'fr': 'French',
    'de': 'German',
    'es': 'Spanish',
    'pt': 'Portuguese',
    'it': 'Italian'
}

# Anime aniqlash sozlamalari
ANIME_KEYWORDS = {
    'en': ['anime', 'manga', 'season', 'episode', 'character', 'series'],
    'ja': ['アニメ', '漫画', 'シーズン', 'エピソード', 'キャラクター'],
    'ru': ['аниме', 'манга', 'сезон', 'серия', 'персонаж'],
    'tr': ['anime', 'manga', 'sezon', 'bölüm', 'karakter'],
    'zh': ['动漫', '漫画', '季节', '集数', '角色']
}

# Eksport sozlamalari
EXPORT_FORMATS = ['json', 'csv', 'html', 'pdf']
REPORT_TEMPLATES = {
    'simple': 'simple_report.html',
    'detailed': 'detailed_report.html',
    'summary': 'summary_report.html'
}
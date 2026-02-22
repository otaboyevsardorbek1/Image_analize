#!/usr/bin/env python3
"""
Batch qayta ishlash skripti
"""
import asyncio
import argparse
import sys
from pathlib import Path
import logging
import json

# Loyiha modullarini import qilish
sys.path.append(str(Path(__file__).parent.parent))
from core.image_processor import AsyncImageProcessor
from config import settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def process_batch(args):
    """Batch qayta ishlash"""
    logger.info(f"Batch qayta ishlash boshlandi: {args.input}")
    
    # Protsessor yaratish
    processor = AsyncImageProcessor(
        tesseract_path=settings.TESSERACT_PATH,
        max_workers=args.workers or settings.MAX_WORKERS,
        db_path=settings.DATABASE_URL.replace('sqlite:///', '')
    )
    
    try:
        # Kirish papkasini tekshirish
        input_path = Path(args.input)
        if not input_path.exists():
            logger.error(f"Kirish papkasi topilmadi: {args.input}")
            return
        
        # Chiqish papkasini yaratish
        output_path = Path(args.output) if args.output else settings.OUTPUT_DIR
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Rasmlarni qayta ishlash
        anime_infos = await processor.process_directory(
            str(input_path),
            recursive=args.recursive
        )
        
        logger.info(f"Qayta ishlandi: {len(anime_infos)} ta rasm")
        
        # Natijalarni saqlash
        if args.export:
            # JSON eksport
            json_path = output_path / "batch_results.json"
            await processor.export_to_json(anime_infos, str(json_path))
            
            # CSV eksport
            csv_path = output_path / "batch_results.csv"
            await processor.export_to_csv(anime_infos, str(csv_path))
            
            logger.info(f"Natijalar saqlandi: {output_path}")
        
        # Statistika
        if anime_infos:
            total_confidence = sum(info.confidence_score for info in anime_infos)
            avg_confidence = total_confidence / len(anime_infos)
            
            print("\n📊 BATCH STATISTIKA:")
            print(f"   Jami rasmlar: {len(anime_infos)}")
            print(f"   O'rtacha ishonch: {avg_confidence:.2%}")
            
            # Top anime
            anime_counts = {}
            for info in anime_infos:
                if info.anime_name:
                    anime_counts[info.anime_name] = anime_counts.get(info.anime_name, 0) + 1
            
            if anime_counts:
                top_anime = sorted(anime_counts.items(), key=lambda x: x[1], reverse=True)[:5]
                print("\n   🏆 Top Anime:")
                for name, count in top_anime:
                    print(f"      • {name}: {count} marta")
        
    except Exception as e:
        logger.error(f"Batch qayta ishlashda xatolik: {e}")
        raise
    
    finally:
        # Tozalash
        processor.thread_pool.shutdown(wait=True)
    
    logger.info("Batch qayta ishlash yakunlandi")

def main():
    """Asosiy funksiya"""
    parser = argparse.ArgumentParser(description='Anime OCR Batch Processor')
    
    parser.add_argument('input', help='Kirish papkasi yoki fayl')
    parser.add_argument('-o', '--output', help='Chiqish papkasi')
    parser.add_argument('-w', '--workers', type=int, help='Ishchilar soni')
    parser.add_argument('-r', '--recursive', action='store_true', help='Ichki papkalarni qayta ishlash')
    parser.add_argument('-e', '--export', action='store_true', help='Natijalarni eksport qilish')
    parser.add_argument('-v', '--verbose', action='store_true', help='Batafsil chiqish')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Asinxron funksiyani ishga tushirish
    asyncio.run(process_batch(args))

if __name__ == '__main__':
    main()
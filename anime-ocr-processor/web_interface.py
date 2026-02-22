"""
Anime OCR Web Interface - Flask asosida
"""
import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

# Import our OCR processor
try:
    from core.image_processor import AsyncImageProcessor
    from core.database import DatabaseManager
    from utils.helpers import generate_report
except ImportError:
    # Agar modul topilmasa, oddiy versiya
    print("⚠️ Core modullar topilmadi. Oddiy versiya ishlatilmoqda.")
    from search_anime_user_photo import AsyncImageProcessor, DatabaseManager

# Flask app yaratish
app = Flask(__name__, 
           template_folder='web/templates',
           static_folder='web/static')
app.secret_key = os.environ.get('SECRET_KEY', 'anime-ocr-secret-key-2024')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB limit
app.config['UPLOAD_FOLDER'] = 'data/uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp', 'gif'}
app.config['PROCESSED_FOLDER'] = 'data/output'
app.config['DATABASE'] = 'data/anime_ocr.db'

# CORS sozlamalari
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User model
class User(UserMixin):
    def __init__(self, id):
        self.id = id

@login_manager.user_loader
def load_user(user_id):
    return User(user_id)

# Global processor
processor = None
db_manager = None
executor = ThreadPoolExecutor(max_workers=4)

def init_processor():
    """Protsessorni ishga tushirish"""
    global processor, db_manager
    if processor is None:
        try:
            processor = AsyncImageProcessor(
                max_workers=4,
                db_path=app.config['DATABASE']
            )
            db_manager = DatabaseManager(app.config['DATABASE'])
            print("✅ OCR Protsessor ishga tushirildi")
        except Exception as e:
            print(f"❌ Protsessorni ishga tushirishda xatolik: {e}")

def allowed_file(filename):
    """Rasm fayl turini tekshirish"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def save_uploaded_file(file):
    """Yuklangan faylni saqlash"""
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4().hex}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(filepath)
    
    return unique_filename, filepath

# Routes
@app.route('/')
def index():
    """Bosh sahifa"""
    return render_template('index.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard sahifasi"""
    return render_template('dashboard.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    """Rasm yuklash sahifasi"""
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'error': 'Fayl topilmadi'}), 400
        
        files = request.files.getlist('file')
        if not files or files[0].filename == '':
            return jsonify({'error': 'Fayl tanlanmagan'}), 400
        
        uploaded_files = []
        for file in files:
            if file and allowed_file(file.filename):
                filename, filepath = save_uploaded_file(file)
                uploaded_files.append({
                    'original_name': file.filename,
                    'saved_name': filename,
                    'path': filepath
                })
        
        return jsonify({
            'message': f'{len(uploaded_files)} ta fayl yuklandi',
            'files': uploaded_files
        })
    
    return render_template('upload.html')

@app.route('/api/process', methods=['POST'])
def process_image():
    """Rasmni qayta ishlash API"""
    try:
        data = request.json
        if not data or 'image_path' not in data:
            return jsonify({'error': 'image_path kerak'}), 400
        
        image_path = data['image_path']
        if not os.path.exists(image_path):
            return jsonify({'error': 'Fayl topilmadi'}), 404
        
        # Asinxron qayta ishlash
        async def process_async():
            init_processor()
            result = await processor.process_single_image(image_path)
            return result
        
        # Run in thread pool
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(process_async())
        loop.close()
        
        if result:
            return jsonify({
                'success': True,
                'data': result.to_dict()
            })
        else:
            return jsonify({'error': 'Qayta ishlash muvaffaqiyatsiz'}), 500
            
    except Exception as e:
        app.logger.error(f"Qayta ishlashda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/process/batch', methods=['POST'])
def process_batch():
    """Bir nechta rasmlarni qayta ishlash"""
    try:
        data = request.json
        if not data or 'image_paths' not in data:
            return jsonify({'error': 'image_paths kerak'}), 400
        
        image_paths = data['image_paths']
        
        # Fayllarni tekshirish
        valid_paths = []
        for path in image_paths:
            if os.path.exists(path):
                valid_paths.append(path)
            else:
                app.logger.warning(f"Fayl topilmadi: {path}")
        
        if not valid_paths:
            return jsonify({'error': 'Hech qanday fayl topilmadi'}), 404
        
        # Asinxron qayta ishlash
        async def process_batch_async():
            init_processor()
            results = await processor.process_batch(valid_paths)
            return results
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        results = loop.run_until_complete(process_batch_async())
        loop.close()
        
        return jsonify({
            'success': True,
            'processed': len(results),
            'data': [r.to_dict() for r in results]
        })
        
    except Exception as e:
        app.logger.error(f"Batch qayta ishlashda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['GET'])
def search_anime():
    """Anime nomi bo'yicha qidirish"""
    try:
        query = request.args.get('q', '')
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 20))
        
        if not query or len(query) < 2:
            return jsonify({'error': 'Qidiruv so'rovi kamida 2 belgidan iborat bo'lishi kerak'}), 400
        
        # Ma'lumotlar bazasidan qidirish
        conn = db_manager.conn if db_manager else None
        if not conn:
            return jsonify({'error': 'Ma'lumotlar bazasi ulanmagan'}), 500
        
        offset = (page - 1) * limit
        cursor = conn.cursor()
        
        # Qidiruv so'rovi
        search_query = '''
            SELECT * FROM anime_images 
            WHERE anime_name LIKE ? OR extracted_text LIKE ?
            ORDER BY confidence_score DESC
            LIMIT ? OFFSET ?
        '''
        
        search_term = f'%{query}%'
        cursor.execute(search_query, (search_term, search_term, limit, offset))
        results = cursor.fetchall()
        
        # Jami sonni olish
        count_query = '''
            SELECT COUNT(*) FROM anime_images 
            WHERE anime_name LIKE ? OR extracted_text LIKE ?
        '''
        cursor.execute(count_query, (search_term, search_term))
        total = cursor.fetchone()[0]
        
        # Natijalarni formatlash
        formatted_results = []
        for row in results:
            formatted_results.append({
                'id': row[0],
                'file_name': row[1],
                'anime_name': row[5],
                'confidence_score': row[10],
                'detected_language': row[11],
                'created_at': row[14]
            })
        
        return jsonify({
            'success': True,
            'query': query,
            'page': page,
            'limit': limit,
            'total': total,
            'total_pages': (total + limit - 1) // limit,
            'results': formatted_results
        })
        
    except Exception as e:
        app.logger.error(f"Qidirishda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Statistikani olish"""
    try:
        if not db_manager:
            return jsonify({'error': 'Ma'lumotlar bazasi ulanmagan'}), 500
        
        async def get_stats_async():
            return await db_manager.get_statistics()
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        statistics = loop.run_until_complete(get_stats_async())
        loop.close()
        
        return jsonify({
            'success': True,
            'statistics': statistics
        })
        
    except Exception as e:
        app.logger.error(f"Statistika olishda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/json', methods=['GET'])
def export_json():
    """JSON formatida eksport qilish"""
    try:
        conn = db_manager.conn if db_manager else None
        if not conn:
            return jsonify({'error': 'Ma'lumotlar bazasi ulanmagan'}), 500
        
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM anime_images ORDER BY created_at DESC')
        rows = cursor.fetchall()
        
        # Ma'lumotlarni formatlash
        export_data = {
            'export_date': datetime.now().isoformat(),
            'total_records': len(rows),
            'data': []
        }
        
        for row in rows:
            export_data['data'].append({
                'id': row[0],
                'file_name': row[1],
                'file_hash': row[2],
                'extracted_text': row[3],
                'anime_names': json.loads(row[4]) if row[4] else [],
                'main_anime_name': row[5],
                'season_info': row[6],
                'episode_info': row[7],
                'character_names': json.loads(row[8]) if row[8] else [],
                'confidence_score': row[9],
                'detected_language': row[10],
                'processing_time': row[11],
                'metadata': json.loads(row[12]) if row[12] else {},
                'created_at': row[13],
                'updated_at': row[14]
            })
        
        # Faylga saqlash
        export_path = os.path.join(app.config['PROCESSED_FOLDER'], f'export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        os.makedirs(os.path.dirname(export_path), exist_ok=True)
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return send_file(export_path, as_attachment=True, download_name='anime_ocr_export.json')
        
    except Exception as e:
        app.logger.error(f"Export qilishda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/csv', methods=['GET'])
def export_csv():
    """CSV formatida eksport qilish"""
    try:
        import csv
        from io import StringIO
        
        conn = db_manager.conn if db_manager else None
        if not conn:
            return jsonify({'error': 'Ma'lumotlar bazasi ulanmagan'}), 500
        
        cursor = conn.cursor()
        cursor.execute('''
            SELECT file_name, main_anime_name, anime_names, 
                   season_info, episode_info, confidence_score,
                   detected_language, processing_time, created_at
            FROM anime_images 
            ORDER BY created_at DESC
        ''')
        rows = cursor.fetchall()
        
        # CSV yaratish
        si = StringIO()
        csv_writer = csv.writer(si)
        
        # Sarlavha
        csv_writer.writerow([
            'File Name', 'Anime Name', 'Alternative Names',
            'Season', 'Episode', 'Confidence Score',
            'Language', 'Processing Time (s)', 'Created At'
        ])
        
        # Ma'lumotlar
        for row in rows:
            csv_writer.writerow([
                row[0], row[1] or '',
                '; '.join(json.loads(row[2])) if row[2] else '',
                row[3] or '', row[4] or '', row[5],
                row[6], row[7], row[8]
            ])
        
        # Faylga saqlash
        export_path = os.path.join(app.config['PROCESSED_FOLDER'], f'export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
        os.makedirs(os.path.dirname(export_path), exist_ok=True)
        
        with open(export_path, 'w', encoding='utf-8', newline='') as f:
            f.write(si.getvalue())
        
        return send_file(export_path, as_attachment=True, download_name='anime_ocr_export.csv')
        
    except Exception as e:
        app.logger.error(f"CSV export qilishda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/realtime', methods=['GET'])
def realtime_monitoring():
    """Real-time monitoring API"""
    try:
        if not processor:
            return jsonify({'error': 'Protsessor ishga tushirilmagan'}), 500
        
        stats = {
            'processed_count': processor.processed_count,
            'success_count': processor.success_count,
            'failed_count': processor.failed_count,
            'success_rate': (processor.success_count / processor.processed_count * 100) if processor.processed_count > 0 else 0,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'monitoring': stats
        })
        
    except Exception as e:
        app.logger.error(f"Monitoringda xatolik: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/docs')
def api_docs():
    """API hujjatlar sahifasi"""
    return render_template('api_docs.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Tizimga kirish"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Oddiy autentifikatsiya (ishlab chiqarishda DB ga o'zgartiring)
        if username == 'admin' and password == 'admin123':
            user = User(id=1)
            login_user(user)
            return redirect(url_for('dashboard'))
        
        return render_template('login.html', error='Login yoki parol noto‘g‘ri')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Chiqish"""
    logout_user()
    return redirect(url_for('index'))

# Error handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'Fayl hajmi juda katta (maksimum 50MB)'}), 413

# WebSocket for real-time updates (agar kerak bo'lsa)
@app.route('/ws')
def websocket():
    """WebSocket endpoint"""
    # Bu joyda SocketIO yoki similarni qo'shishingiz mumkin
    pass

# Background tasks
def cleanup_old_files():
    """Eski fayllarni tozalash"""
    import time
    from datetime import timedelta
    
    upload_folder = app.config['UPLOAD_FOLDER']
    if os.path.exists(upload_folder):
        now = time.time()
        cutoff = now - (7 * 24 * 60 * 60)  # 7 kun
        
        for filename in os.listdir(upload_folder):
            filepath = os.path.join(upload_folder, filename)
            if os.path.isfile(filepath):
                file_age = os.path.getmtime(filepath)
                if file_age < cutoff:
                    try:
                        os.remove(filepath)
                        app.logger.info(f"Eski fayl o'chirildi: {filename}")
                    except Exception as e:
                        app.logger.error(f"Fayl o'chirishda xatolik: {e}")

# Context processor
@app.context_processor
def inject_now():
    """Joriy vaqtni template'larga qo'shish"""
    return {'now': datetime.now()}

if __name__ == '__main__':
    # Papkalarni yaratish
    for folder in [app.config['UPLOAD_FOLDER'], app.config['PROCESSED_FOLDER']]:
        os.makedirs(folder, exist_ok=True)
    
    # Protsessorni ishga tushirish
    init_processor()
    
    # Eski fayllarni tozalash
    cleanup_old_files()
    
    # Serverni ishga tushirish
    print("🎌 Anime OCR Web Interface ishga tushmoqda...")
    print(f"📁 Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"📁 Database: {app.config['DATABASE']}")
    print(f"🌐 Server: http://localhost:5000")
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
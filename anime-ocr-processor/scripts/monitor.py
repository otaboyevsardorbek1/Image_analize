#!/usr/bin/env python3
"""
Real-time monitoring skripti
"""
import time
import psutil
import argparse
import sys
from pathlib import Path
import logging
from datetime import datetime
import json

sys.path.append(str(Path(__file__).parent.parent))
from config import settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SystemMonitor:
    """Tizim monitoringi"""
    
    def __init__(self, interval: int = 5):
        self.interval = interval
        self.process = psutil.Process()
        self.stats = {
            'cpu_percent': [],
            'memory_percent': [],
            'disk_usage': [],
            'timestamps': []
        }
    
    def get_cpu_info(self) -> dict:
        """CPU ma'lumotlari"""
        return {
            'percent': psutil.cpu_percent(interval=1),
            'count': psutil.cpu_count(),
            'freq': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
        }
    
    def get_memory_info(self) -> dict:
        """Xotira ma'lumotlari"""
        memory = psutil.virtual_memory()
        return {
            'total': memory.total,
            'available': memory.available,
            'percent': memory.percent,
            'used': memory.used,
            'free': memory.free
        }
    
    def get_disk_info(self) -> dict:
        """Disk ma'lumotlari"""
        disk = psutil.disk_usage('/')
        return {
            'total': disk.total,
            'used': disk.used,
            'free': disk.free,
            'percent': disk.percent
        }
    
    def get_network_info(self) -> dict:
        """Tarmoq ma'lumotlari"""
        net = psutil.net_io_counters()
        return {
            'bytes_sent': net.bytes_sent,
            'bytes_recv': net.bytes_recv,
            'packets_sent': net.packets_sent,
            'packets_recv': net.packets_recv
        }
    
    def get_process_info(self) -> dict:
        """Protsess ma'lumotlari"""
        return {
            'pid': self.process.pid,
            'name': self.process.name(),
            'cpu_percent': self.process.cpu_percent(),
            'memory_percent': self.process.memory_percent(),
            'memory_info': self.process.memory_info()._asdict(),
            'connections': len(self.process.connections()),
            'threads': len(self.process.threads()),
            'create_time': self.process.create_time()
        }
    
    def check_health(self) -> dict:
        """Tizim sog'lig'ini tekshirish"""
        memory = self.get_memory_info()
        disk = self.get_disk_info()
        
        issues = []
        
        if memory['percent'] > 90:
            issues.append(f"Xotira yuqori: {memory['percent']}%")
        
        if disk['percent'] > 90:
            issues.append(f"Disk to'lib bormoqda: {disk['percent']}%")
        
        return {
            'healthy': len(issues) == 0,
            'issues': issues,
            'timestamp': datetime.now().isoformat()
        }
    
    def monitor(self, duration: int = None):
        """Monitoringni boshlash"""
        logger.info(f"Monitoring boshlandi (interval: {self.interval}s)")
        
        start_time = time.time()
        
        try:
            while True:
                if duration and time.time() - start_time > duration:
                    break
                
                timestamp = datetime.now().isoformat()
                
                # Ma'lumotlarni yig'ish
                data = {
                    'timestamp': timestamp,
                    'cpu': self.get_cpu_info(),
                    'memory': self.get_memory_info(),
                    'disk': self.get_disk_info(),
                    'network': self.get_network_info(),
                    'process': self.get_process_info(),
                    'health': self.check_health()
                }
                
                # Statistikani saqlash
                self.stats['cpu_percent'].append(data['cpu']['percent'])
                self.stats['memory_percent'].append(data['memory']['percent'])
                self.stats['disk_usage'].append(data['disk']['percent'])
                self.stats['timestamps'].append(timestamp)
                
                # Konsolga chiqarish
                self.display_stats(data)
                
                time.sleep(self.interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoring to'xtatildi")
        finally:
            self.generate_report()
    
    def display_stats(self, data: dict):
        """Statistikani konsolga chiqarish"""
        print("\n" + "="*60)
        print(f"📊 MONITORING - {data['timestamp']}")
        print("="*60)
        
        # CPU
        cpu = data['cpu']
        print(f"CPU: {cpu['percent']}% ({cpu['count']} cores)")
        
        # Xotira
        memory = data['memory']
        print(f"RAM: {memory['percent']}% ({self.format_bytes(memory['used'])} / {self.format_bytes(memory['total'])})")
        
        # Disk
        disk = data['disk']
        print(f"DISK: {disk['percent']}% ({self.format_bytes(disk['used'])} / {self.format_bytes(disk['total'])})")
        
        # Protsess
        proc = data['process']
        print(f"PROCESS: {proc['name']} (PID: {proc['pid']})")
        print(f"   CPU: {proc['cpu_percent']:.1f}% | RAM: {proc['memory_percent']:.1f}% | Threads: {proc['threads']}")
        
        # Sog'liq
        health = data['health']
        if health['healthy']:
            print("✅ Tizim sog'lom")
        else:
            print("⚠️ Muammolar aniqlandi:")
            for issue in health['issues']:
                print(f"   - {issue}")
    
    def generate_report(self):
        """Hisobot yaratish"""
        if not self.stats['cpu_percent']:
            return
        
        report = {
            'duration': len(self.stats['timestamps']) * self.interval,
            'samples': len(self.stats['timestamps']),
            'cpu': {
                'avg': sum(self.stats['cpu_percent']) / len(self.stats['cpu_percent']),
                'max': max(self.stats['cpu_percent']),
                'min': min(self.stats['cpu_percent'])
            },
            'memory': {
                'avg': sum(self.stats['memory_percent']) / len(self.stats['memory_percent']),
                'max': max(self.stats['memory_percent']),
                'min': min(self.stats['memory_percent'])
            },
            'disk': {
                'avg': sum(self.stats['disk_usage']) / len(self.stats['disk_usage']),
                'max': max(self.stats['disk_usage']),
                'min': min(self.stats['disk_usage'])
            }
        }
        
        # Hisobotni saqlash
        report_path = Path(settings.OUTPUT_DIR) / 'monitor_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print("\n📈 MONITORING HISOBI:")
        print(f"   Davomiylik: {report['duration']} sekund")
        print(f"   Namunalar: {report['samples']} ta")
        print(f"   CPU (o'rtacha): {report['cpu']['avg']:.1f}%")
        print(f"   RAM (o'rtacha): {report['memory']['avg']:.1f}%")
        print(f"   Hisobot saqlandi: {report_path}")
    
    @staticmethod
    def format_bytes(bytes_value: int) -> str:
        """Baytlarni formatlash"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"

def main():
    """Asosiy funksiya"""
    parser = argparse.ArgumentParser(description='Anime OCR System Monitor')
    
    parser.add_argument('-i', '--interval', type=int, default=5,
                       help='Monitoring intervali (sekund)')
    parser.add_argument('-d', '--duration', type=int,
                       help='Monitoring davomiyligi (sekund)')
    parser.add_argument('-o', '--output', help='Hisobot papkasi')
    
    args = parser.parse_args()
    
    # Monitor yaratish
    monitor = SystemMonitor(interval=args.interval)
    
    # Monitoringni boshlash
    try:
        monitor.monitor(duration=args.duration)
    except KeyboardInterrupt:
        print("\nMonitoring to'xtatildi")
    except Exception as e:
        logger.error(f"Monitoringda xatolik: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
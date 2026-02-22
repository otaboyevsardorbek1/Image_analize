# 🎌 Anime OCR Processor

Advanced Optical Character Recognition system specifically designed for detecting and extracting anime information from screenshots, social media posts, and images.

## ✨ Features

- **Multi-Language OCR**: Supports English, Japanese, Korean, Russian, Turkish, Arabic, Chinese, and more
- **AI-Powered Detection**: Automatically identifies anime names, seasons, episodes, and characters
- **Real-time Processing**: Parallel processing of multiple images
- **Web Interface**: User-friendly web dashboard with drag & drop upload
- **API Support**: RESTful API for integration with other systems
- **Export Options**: JSON, CSV, HTML reports
- **Database Storage**: SQLite/PostgreSQL support with full search capabilities
- **Docker Support**: Easy deployment with Docker and Docker Compose

## 🚀 Quick Start

### Method 1: Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/anime-ocr-processor.git
cd anime-ocr-processor

# Copy environment variables
cp .env.example .env

# Edit .env file with your settings
nano .env

# Start with Docker Compose
docker-compose up -d

# Access the web interface
open http://localhost:5000
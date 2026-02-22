FROM python:3.10-slim

WORKDIR /app

# Tesseract OCR ni o'rnatish
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-jpn \
    tesseract-ocr-kor \
    tesseract-ocr-rus \
    tesseract-ocr-tur \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Kutubxonalarni o'rnatish
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Loyiha fayllarini nusxalash
COPY . .

# Papkalarni yaratish
RUN mkdir -p data/uploads data/output logs

# Port ochish
EXPOSE 5000

# Ishga tushirish buyrug'i
CMD ["python", "web_interface.py"]
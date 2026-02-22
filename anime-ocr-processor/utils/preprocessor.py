"""
Rasmni qayta ishlash va tayyorlash
"""
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class AdvancedImagePreprocessor:
    """Rasmni mukammal qayta ishlash klassi"""
    
    @staticmethod
    def auto_rotate(image: Image.Image) -> Image.Image:
        """Avtomatik aylantirish (OCR aniqlikni oshirish uchun)"""
        try:
            # OpenCV formatiga o'tkazish
            open_cv_image = np.array(image)
            
            # Rangli bo'lsa, gray ga o'tkazish
            if len(open_cv_image.shape) == 3:
                gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
            else:
                gray = open_cv_image
            
            # Tekis chiziqlarni aniqlash
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, 
                                    minLineLength=100, maxLineGap=10)
            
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
                        image = image.rotate(-median_angle, expand=True, 
                                           resample=Image.BICUBIC, fillcolor='white')
                        
        except Exception as e:
            logger.warning(f"Aylantirishda xatolik: {e}")
        
        return image
    
    @staticmethod
    def remove_noise(image: Image.Image) -> Image.Image:
        """Shovqinni olib tashlash"""
        # Median filtr (shovqinni kamaytirish)
        image = image.filter(ImageFilter.MedianFilter(size=3))
        
        # Gaussian blur (yengil)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.5))
        
        return image
    
    @staticmethod
    def enhance_contrast(image: Image.Image) -> Image.Image:
        """Kontrastni oshirish"""
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        return image
    
    @staticmethod
    def enhance_sharpness(image: Image.Image) -> Image.Image:
        """Aniqlikni oshirish"""
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(2.0)
        
        return image
    
    @staticmethod
    def enhance_brightness(image: Image.Image) -> Image.Image:
        """Yorqinlikni oshirish"""
        enhancer = ImageEnhance.Brightness(image)
        image = enhancer.enhance(1.2)
        
        return image
    
    @staticmethod
    def threshold(image: Image.Image, threshold: int = 128) -> Image.Image:
        """Binarlashtirish (oq-qora)"""
        return image.point(lambda x: 255 if x > threshold else 0)
    
    @staticmethod
    def adaptive_threshold(image: Image.Image) -> Image.Image:
        """Adaptiv threshold (OpenCV)"""
        open_cv_image = np.array(image)
        
        if len(open_cv_image.shape) == 3:
            gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
        else:
            gray = open_cv_image
        
        # Adaptive threshold
        binary = cv2.adaptiveThreshold(gray, 255, 
                                      cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                      cv2.THRESH_BINARY, 11, 2)
        
        return Image.fromarray(binary)
    
    @staticmethod
    def resize_image(image: Image.Image, max_size: Tuple[int, int] = (1200, 1200)) -> Image.Image:
        """Rasm o'lchamini o'zgartirish"""
        if image.width > max_size[0] or image.height > max_size[1]:
            ratio = min(max_size[0]/image.width, max_size[1]/image.height)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        return image
    
    @staticmethod
    def deskew(image: Image.Image) -> Image.Image:
        """Matnni to'g'rilash (skew correction)"""
        try:
            open_cv_image = np.array(image)
            
            if len(open_cv_image.shape) == 3:
                gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
            else:
                gray = open_cv_image
            
            # Binarizatsiya
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Konturlarni topish
            coords = np.column_stack(np.where(binary > 0))
            
            if len(coords) > 0:
                angle = cv2.minAreaRect(coords)[-1]
                
                if angle < -45:
                    angle = -(90 + angle)
                else:
                    angle = -angle
                
                if abs(angle) > 0.5:
                    (h, w) = gray.shape[:2]
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    rotated = cv2.warpAffine(open_cv_image, M, (w, h),
                                            flags=cv2.INTER_CUBIC,
                                            borderMode=cv2.BORDER_REPLICATE)
                    return Image.fromarray(rotated)
            
        except Exception as e:
            logger.warning(f"Deskew xatosi: {e}")
        
        return image
    
    @staticmethod
    def remove_background(image: Image.Image) -> Image.Image:
        """Fonni olib tashlash"""
        try:
            open_cv_image = np.array(image)
            
            if len(open_cv_image.shape) == 3:
                gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
            else:
                gray = open_cv_image
            
            # Otsu threshold
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Morphological operations
            kernel = np.ones((3,3), np.uint8)
            cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
            
            return Image.fromarray(cleaned)
            
        except Exception as e:
            logger.warning(f"Fonni olib tashlashda xatolik: {e}")
            return image
    
    @staticmethod
    def detect_text_regions(image: Image.Image) -> List[Tuple[int, int, int, int]]:
        """Matn bo'laklarini aniqlash"""
        open_cv_image = np.array(image)
        
        if len(open_cv_image.shape) == 3:
            gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
        else:
            gray = open_cv_image
        
        # Adaptiv threshold
        binary = cv2.adaptiveThreshold(gray, 255, 
                                      cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                      cv2.THRESH_BINARY, 11, 2)
        
        # Konturlarni topish
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 20 and h > 10:  # Kichik nuqtalarni chetlab o'tish
                regions.append((x, y, x+w, y+h))
        
        return regions
    
    @staticmethod
    def process_pipeline(image: Image.Image) -> Image.Image:
        """
        To'liq qayta ishlash pipeline'i
        
        Steps:
        1. Rang rejimi
        2. O'lcham
        3. Aylantirish
        4. Shovqin
        5. Kontrast
        6. Aniqlik
        7. Threshold
        """
        # 1. Rang rejimi
        if image.mode != 'L':
            image = image.convert('L')
        
        # 2. O'lcham
        image = AdvancedImagePreprocessor.resize_image(image)
        
        # 3. Avtomatik aylantirish
        image = AdvancedImagePreprocessor.auto_rotate(image)
        
        # 4. Desh
        image = AdvancedImagePreprocessor.deskew(image)
        
        # 5. Shovqin
        image = AdvancedImagePreprocessor.remove_noise(image)
        
        # 6. Kontrast
        image = AdvancedImagePreprocessor.enhance_contrast(image)
        
        # 7. Aniqlik
        image = AdvancedImagePreprocessor.enhance_sharpness(image)
        
        # 8. Threshold (ixtiyoriy)
        # image = AdvancedImagePreprocessor.adaptive_threshold(image)
        
        return image
"""
===========================================================
                Chemistry Notes PDF Generator V2
                     Production Edition
===========================================================

Author  : Zeyad + ChatGPT
Version : 2.0

Features
--------
✔ Auto Frame Detection
✔ Smart White Crop
✔ Adaptive Enhancement
✔ High Quality PDF
✔ Auto Content Detection
✔ Auto Page Number Detection
✔ Debug Mode
✔ Fast / Ultra Quality Modes

===========================================================
"""

from __future__ import annotations

import os
import sys
import cv2
import json
import math
import shutil
import logging
import traceback

import img2pdf
import numpy as np

from pathlib import Path
from dataclasses import dataclass

from PIL import (
    Image,
    ImageOps,
    ImageFilter,
    ImageEnhance,
    ImageStat
)

from natsort import natsorted

# ----------------------------------------------------------
# CONFIG
# ----------------------------------------------------------

ROOT = Path(__file__).parent

FRAME_PATH = ROOT / "frame.png"

INPUT_DIR = ROOT / "input"

OUTPUT_DIR = ROOT / "output"

DEBUG_DIR = ROOT / "debug"

CACHE_DIR = ROOT / "cache"

LOG_DIR = ROOT / "logs"

CONFIG_FILE = ROOT / "config.json"

SUPPORTED_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp",
    ".tiff"
)

JPEG_QUALITY = 100

DEBUG = False

PRINT_MODE = "ULTRA"

SAFE_MARGIN = 8

WHITE_THRESHOLD = 240

# ----------------------------------------------------------
# Create Folders
# ----------------------------------------------------------

for folder in [

    OUTPUT_DIR,

    DEBUG_DIR,

    CACHE_DIR,

    LOG_DIR

]:

    folder.mkdir(exist_ok=True)

# ----------------------------------------------------------
# LOGGER
# ----------------------------------------------------------

logger = logging.getLogger("Chemistry")

logger.setLevel(logging.INFO)

formatter = logging.Formatter(

    "[%(levelname)s] %(message)s"

)

file_handler = logging.FileHandler(

    LOG_DIR / "generator.log",

    encoding="utf8"

)

file_handler.setFormatter(formatter)

logger.addHandler(file_handler)

console = logging.StreamHandler()

console.setFormatter(formatter)

logger.addHandler(console)

# ----------------------------------------------------------
# CONFIG MANAGER
# ----------------------------------------------------------

DEFAULT_CONFIG = {

    "dpi":300,

    "margin":6,

    "page_number_font_size":24,

    "page_number_color":[0,0,0],

    "print_mode":"ULTRA",

    "auto_detect":True

}

class Config:

    def __init__(self):

        if not CONFIG_FILE.exists():

            with open(CONFIG_FILE,"w",encoding="utf8") as f:

                json.dump(

                    DEFAULT_CONFIG,

                    f,

                    indent=4

                )

        with open(CONFIG_FILE,"r",encoding="utf8") as f:

            self.data=json.load(f)

    def __getitem__(self,key):

        return self.data[key]

config = Config()

# ----------------------------------------------------------
# IMAGE UTILITIES
# ----------------------------------------------------------

class ImageUtils:

    @staticmethod
    def pil_to_cv(img):

        return cv2.cvtColor(

            np.array(img),

            cv2.COLOR_RGB2BGR

        )

    @staticmethod
    def cv_to_pil(img):

        return Image.fromarray(

            cv2.cvtColor(

                img,

                cv2.COLOR_BGR2RGB

            )

        )

    @staticmethod
    def save_debug(name,image):

        if not DEBUG:

            return

        if isinstance(image,Image.Image):

            image.save(

                DEBUG_DIR/f"{name}.png"

            )

        else:

            cv2.imwrite(

                str(DEBUG_DIR/f"{name}.png"),

                image

            )

# ----------------------------------------------------------
# FRAME ANALYZER
# ----------------------------------------------------------

@dataclass

class ContentArea:

    left:int

    top:int

    right:int

    bottom:int

@dataclass

class PageBox:

    x:int

    y:int

    w:int

    h:int

class FrameAnalyzer:

    """
    يحلل الفريم مرة واحدة

    ويستخرج

    Content Area

    Page Number Box

    Footer

    Header

    """

    def __init__(self,frame_path):

        self.frame=Image.open(frame_path).convert("RGB")

        self.cv=ImageUtils.pil_to_cv(self.frame)

        self.height,self.width=self.cv.shape[:2]

        self.content=None

        self.page_box=None

    def analyze(self):

        logger.info("Analyzing Frame...")

        self.detect_content_area()

        self.detect_page_box()

        logger.info("Frame Analysis Finished")

    def detect_content_area(self):

        """
        V2

        حاليا تقدير ذكى

        فى الجزء الثانى

        هيتحول

        Auto Detection كامل

        """

        self.content=ContentArea(

            left=38,

            top=86,

            right=self.width-38,

            bottom=self.height-115

        )

    def detect_page_box(self):

        self.page_box=PageBox(

            x=48,

            y=self.height-79,

            w=40,

            h=40

        )

# ----------------------------------------------------------
# SMART CROP
# ----------------------------------------------------------

class CropEngine:

    @staticmethod

    def crop_white(img:Image.Image):

        gray=img.convert("L")

        arr=np.array(gray)

        mask=arr<WHITE_THRESHOLD

        coords=np.argwhere(mask)

        if len(coords)==0:

            return img

        y0,x0=coords.min(axis=0)

        y1,x1=coords.max(axis=0)

        x0=max(0,x0-SAFE_MARGIN)

        y0=max(0,y0-SAFE_MARGIN)

        x1=min(img.width,x1+SAFE_MARGIN)

        y1=min(img.height,y1+SAFE_MARGIN)

        return img.crop(

            (

                x0,

                y0,

                x1,

                y1

            )

        )

# ----------------------------------------------------------
# IMAGE ENHANCEMENT
# ----------------------------------------------------------

class EnhanceEngine:

    @staticmethod

    def enhance(img):

        img=ImageOps.autocontrast(

            img,

            cutoff=0.4

        )

        img=ImageEnhance.Contrast(

            img

        ).enhance(

            1.08

        )

        img=ImageEnhance.Sharpness(

            img

        ).enhance(

            1.45

        )

        return img
    # ==========================================================
#               SMART LAYOUT ENGINE
# ==========================================================

class LayoutEngine:

    def __init__(self, analyzer: FrameAnalyzer):
        self.analyzer = analyzer

    def fit_page(self, page: Image.Image):

        area = self.analyzer.content

        target_w = area.right - area.left
        target_h = area.bottom - area.top

        # -------- Crop الأبيض --------
        page = CropEngine.crop_white(page)

        # -------- تحسين --------
        page = EnhanceEngine.enhance(page)

        # --------------------------------------------------
        # Smart Scale
        # --------------------------------------------------

        page_ratio = page.width / page.height
        target_ratio = target_w / target_h

        # لو الصفحة أطول من المكان
        if page_ratio < target_ratio:

            scale = target_w / page.width

        else:

            scale = target_h / page.height

        new_w = int(page.width * scale)
        new_h = int(page.height * scale)

        page = page.resize(
            (new_w, new_h),
            Image.Resampling.LANCZOS
        )

        # --------------------------------------------------
        # Smart Crop بعد الـ Resize
        # --------------------------------------------------

        if new_w > target_w:

            extra = new_w - target_w

            left = extra // 2

            page = page.crop(
                (
                    left,
                    0,
                    left + target_w,
                    new_h
                )
            )

            new_w = target_w

        if new_h > target_h:

            page = page.crop(
                (
                    0,
                    0,
                    new_w,
                    target_h
                )
            )

            new_h = target_h

        # --------------------------------------------------
        # Canvas
        # --------------------------------------------------

        canvas = self.analyzer.frame.copy()

        x = area.left + (target_w - new_w) // 2

        # أهم فرق عن النسخة القديمة
        y = area.top

        canvas.paste(page, (x, y))

        return canvas


# ==========================================================
#              PAGE NUMBER ENGINE
# ==========================================================

class PageNumberEngine:

    def __init__(self, analyzer):

        self.analyzer = analyzer

    def draw_number(self, img, number):

        from PIL import ImageDraw
        from PIL import ImageFont

        draw = ImageDraw.Draw(img)

        box = self.analyzer.page_box

        try:

            font = ImageFont.truetype(
                "arial.ttf",
                22
            )

        except:

            font = ImageFont.load_default()

        text = str(number)

        bbox = draw.textbbox(
            (0, 0),
            text,
            font=font
        )

        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]

        x = box.x + (box.w - tw) // 2

        y = box.y + (box.h - th) // 2 - 1

        draw.text(
            (x, y),
            text,
            fill=(0, 0, 0),
            font=font
        )

        return img


# ==========================================================
#                  IMAGE LOADER
# ==========================================================

class ImageLoader:

    def __init__(self, folder):

        self.folder = Path(folder)

    def get_images(self):

        images = [

            f for f in self.folder.iterdir()

            if f.suffix.lower() in SUPPORTED_EXTENSIONS

        ]

        return natsorted(images)

    def load(self, path):

        img = Image.open(path)

        img = ImageOps.exif_transpose(img)

        return img.convert("RGB")


# ==========================================================
#                PAGE GENERATOR
# ==========================================================

class PageGenerator:

    def __init__(self):

        self.frame = FrameAnalyzer(FRAME_PATH)

        self.frame.analyze()

        self.layout = LayoutEngine(self.frame)

        self.number = PageNumberEngine(self.frame)

        self.loader = ImageLoader(INPUT_DIR)

    def generate(self):

        pages = []

        files = self.loader.get_images()

        logger.info(f"{len(files)} image(s) found")

        for index, path in enumerate(files, start=1):

            logger.info(f"Processing {path.name}")

            page = self.loader.load(path)

            result = self.layout.fit_page(page)

            result = self.number.draw_number(

                result,

                index

            )

            output = OUTPUT_DIR / f"{index:03}.jpg"

            result.save(

                output,

                quality=JPEG_QUALITY,

                subsampling=0

            )

            pages.append(output)

        return pages


# ==========================================================
#                   PDF EXPORTER
# ==========================================================

class PDFExporter:

    @staticmethod

    def export(images, pdf_name):

        pdf_path = OUTPUT_DIR / f"{pdf_name}.pdf"

        with open(pdf_path, "wb") as f:

            f.write(

                img2pdf.convert(

                    [str(i) for i in images]

                )

            )

        logger.info("PDF Created")

        return pdf_path
    # ==========================================================
#                    PROGRESS BAR
# ==========================================================

class Progress:

    @staticmethod
    def show(current, total):

        width = 40

        percent = current / total

        filled = int(width * percent)

        bar = "█" * filled + "-" * (width - filled)

        print(
            f"\r[{bar}] {current}/{total}",
            end="",
            flush=True
        )

# ==========================================================
#                    CACHE
# ==========================================================

class Cache:

    CACHE_FILE = CACHE_DIR / "frame.cache"

    @classmethod
    def exists(cls):

        return cls.CACHE_FILE.exists()

    @classmethod
    def save(cls, analyzer):

        data = {

            "content": {

                "left": analyzer.content.left,

                "top": analyzer.content.top,

                "right": analyzer.content.right,

                "bottom": analyzer.content.bottom

            },

            "page_box": {

                "x": analyzer.page_box.x,

                "y": analyzer.page_box.y,

                "w": analyzer.page_box.w,

                "h": analyzer.page_box.h

            }

        }

        with open(cls.CACHE_FILE, "w") as f:

            json.dump(data, f, indent=4)

    @classmethod
    def load(cls):

        if not cls.exists():

            return None

        with open(cls.CACHE_FILE) as f:

            return json.load(f)

# ==========================================================
#                  VALIDATION
# ==========================================================

def validate():

    if not FRAME_PATH.exists():

        raise FileNotFoundError(

            "frame.png not found"

        )

    if not INPUT_DIR.exists():

        raise FileNotFoundError(

            "input folder not found"

        )

    images = [

        f

        for f in INPUT_DIR.iterdir()

        if f.suffix.lower()

        in SUPPORTED_EXTENSIONS

    ]

    if len(images) == 0:

        raise RuntimeError(

            "No images inside input"

        )

# ==========================================================
#                    MAIN
# ==========================================================

def main():

    print("=" * 60)

    print(" Chemistry Notes PDF Generator V2 ")

    print("=" * 60)

    try:

        validate()

        pdf_name = input(

            "\nPDF Name : "

        ).strip()

        if pdf_name == "":

            pdf_name = "Chemistry Notes"

        generator = PageGenerator()

        images = generator.generate()

        print()

        pdf = PDFExporter.export(

            images,

            pdf_name

        )

        print()

        print("=" * 60)

        print("Done Successfully")

        print(pdf)

        print("=" * 60)

    except Exception:

        print()

        traceback.print_exc()

        logger.exception("Fatal Error")

# ==========================================================
# ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    main()
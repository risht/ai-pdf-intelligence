import logging
import os
from difflib import SequenceMatcher

import numpy as np
import pymupdf
import pytesseract

from app.ocr.image_preprocessor import ImagePreprocessor

logger = logging.getLogger(__name__)

if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]


class OCREngine:

    def __init__(self, dpi: int = 300):
        self.dpi = dpi
        self.preprocessor = ImagePreprocessor()

    def extract_text(self, page: pymupdf.Page) -> str:
        pixmap = page.get_pixmap(dpi=self.dpi, colorspace=pymupdf.csGRAY)
        image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
            pixmap.height, pixmap.width
        )

        processed = self.preprocessor.preprocess(image)

        text = pytesseract.image_to_string(processed).strip()
        logger.info("OCR extracted %d characters", len(text))
        return text

    @staticmethod
    def accuracy(expected: str, actual: str) -> float:
        expected = " ".join(expected.split()).lower()
        actual = " ".join(actual.split()).lower()
        return SequenceMatcher(None, expected, actual).ratio()

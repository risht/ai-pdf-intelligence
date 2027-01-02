from app.ingestion.page_classifier import PageClassifier
from app.ocr.ocr_engine import OCREngine
from app.security.hidden_text import get_visible_text


class PageProcessor:

    def __init__(self, classifier=None, ocr_engine=None):
        self.classifier = classifier or PageClassifier()
        self.ocr_engine = ocr_engine or OCREngine()

    def process(self, page) -> dict:
        page_type = self.classifier.classify_page(page)

        if page_type in ("scanned", "mixed"):
            text = self.ocr_engine.extract_text(page)
        elif page_type == "digital":
            text = get_visible_text(page)
        else:
            text = ""

        return {"page_type": page_type, "text": text}
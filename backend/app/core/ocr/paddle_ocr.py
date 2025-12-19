from paddleocr import PaddleOCR
from typing import List, Dict

from backend.app.core.ocr.validator import validate_ocr_output


class PaddleOCREngine:
    def __init__(self):
        """
        Initialize PaddleOCR once.
        Models are cached automatically by PaddleOCR.
        """
        self.ocr = PaddleOCR(
            lang="en",
            use_textline_orientation=True
        )

    def run(self, image_path: str) -> List[Dict]:
        """
        Run OCR on a single image (RAW output).

        Returns:
            [
              {
                "text": "Detected text",
                "confidence": 0.98
              },
              ...
            ]
        """
        result = self.ocr.predict(image_path)
        outputs: List[Dict] = []

        if not result:
            return []

        for page in result:
            if not isinstance(page, dict):
                continue

            texts = page.get("rec_texts", [])
            scores = page.get("rec_scores", [])

            for text, score in zip(texts, scores):
                cleaned_text = text.strip()
                if not cleaned_text:
                    continue

                outputs.append({
                    "text": cleaned_text,
                    "confidence": round(float(score), 3)
                })

        return outputs

    def get_text(self, image_path: str) -> str:
        """
        Get VALIDATED OCR text as a single string.
        Applies confidence-based rejection rules.

        Returns:
            Multiline OCR text (safe for OpenAI)
        """
        raw_lines = self.run(image_path)

        # 🔥 APPLY STEP-3 VALIDATION HERE
        valid_lines = validate_ocr_output(raw_lines)

        if not valid_lines:
            return ""

        return "\n".join(line["text"] for line in valid_lines)

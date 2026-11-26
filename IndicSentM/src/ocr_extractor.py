"""
ocr_extractor.py — OCR (Optical Character Recognition) Module
==============================================================
PURPOSE:
  Read text that is written *inside* a meme image.

HOW IT WORKS:
  1. We load EasyOCR — a library that can detect and read text from images.
  2. We pass the image to EasyOCR.
  3. EasyOCR returns a list of (bounding_box, text, confidence) tuples.
  4. We join all detected text into a single string.

SUPPORTED LANGUAGES:
  English ('en') and Hindi ('hi'), as defined in config.py.

EXAMPLE:
  extractor = OCRExtractor()
  text = extractor.extract("path/to/meme.jpg")
  print(text)   # → "जब exam नहीं पढ़ा but still confident 😂"
"""

import sys
import os

# Add project root to Python path so we can import config.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config


class OCRExtractor:
    """
    Extracts text from meme images using EasyOCR.

    EasyOCR is a deep-learning based OCR library.
    It works out-of-the-box for English and Hindi.
    On first run, it downloads model weights (~50MB) automatically.
    """

    def __init__(self):
        """
        Initialize the OCR reader.

        NOTE: EasyOCR initialization can take 5–10 seconds the first time
        because it loads neural network weights into memory.
        On subsequent calls within the same session, it's instant.
        """
        # We import easyocr here (inside __init__) rather than at the top.
        # This is called a "lazy import" — it means if someone imports this
        # file but doesn't use OCR, they don't have to wait for easyocr to load.
        try:
            import easyocr
            # gpu=False → use CPU (safe for all Macs, including M1/M2)
            self.reader = easyocr.Reader(
                lang_list=Config.SUPPORTED_LANGUAGES,
                gpu=False,
                verbose=False    # suppress the download progress messages
            )
            self._initialized = True
        except ImportError:
            # If easyocr is not installed, we show a helpful error message
            # instead of a confusing Python traceback.
            print(
                "⚠️  EasyOCR is not installed.\n"
                "   Run: pip install easyocr\n"
                "   Then restart the app."
            )
            self._initialized = False

    def extract(self, image_input) -> str:
        """
        Extract text from a meme image.

        Parameters
        ----------
        image_input : str or PIL.Image or numpy.ndarray
            - A file path string, e.g. "memes/funny.jpg"
            - A PIL Image object (from Pillow)
            - A NumPy array (H × W × 3 RGB image)

        Returns
        -------
        str
            All detected text joined into one string.
            Returns an empty string "" if no text is found.
        """
        if not self._initialized:
            return ""

        try:
            # EasyOCR returns a list like:
            # [([[x1,y1],[x2,y2],...], "detected text", 0.95), ...]
            # The second element [1] of each tuple is the actual text.
            results = self.reader.readtext(image_input)

            if not results:
                return ""   # No text found in the image

            # Extract just the text parts and join them with a space
            text_parts = [result[1] for result in results]
            combined_text = " ".join(text_parts).strip()

            return combined_text

        except Exception as e:
            # If anything goes wrong (corrupted image, etc.), we log the error
            # and return empty string rather than crashing the whole app.
            print(f"⚠️  OCR failed: {e}")
            return ""

    def extract_with_confidence(self, image_input) -> list:
        """
        Extract text along with confidence scores.

        Returns a list of (text, confidence) tuples.
        Useful for debugging — you can see which text OCR is unsure about.

        Example output:
            [("जब exam", 0.92), ("नहीं पढ़ा", 0.88), ("still confident", 0.97)]
        """
        if not self._initialized:
            return []

        try:
            results = self.reader.readtext(image_input)
            return [(result[1], result[2]) for result in results]
        except Exception as e:
            print(f"⚠️  OCR failed: {e}")
            return []


# ── Quick test ──────────────────────────────────────────────────────────────
# Run this file directly to test: python src/ocr_extractor.py
if __name__ == "__main__":
    print("Testing OCRExtractor...")
    print("(EasyOCR will download models on first run — please wait)")
    extractor = OCRExtractor()

    if extractor._initialized:
        print("✅ EasyOCR initialized successfully!")
        print("   To test on a real image, call: extractor.extract('path/to/image.jpg')")
    else:
        print("❌ Initialization failed. Check the error above.")

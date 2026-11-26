"""
predictor.py — End-to-End Meme Sentiment Predictor
====================================================
PURPOSE:
  This is the "glue" module. It ties together all the other modules:
    OCRExtractor → TextEncoder → ImageEncoder → FusionModel

  You give it a meme image, it gives you back a sentiment prediction.

USAGE (once model is trained):
  predictor = MemePredictor()
  result = predictor.predict("path/to/meme.jpg")
  print(result)
  # → {
  #     "text":          "जब exam नहीं पढ़ा but still confident 😂",
  #     "label":         "Positive",
  #     "probabilities": {"Positive": 0.72, "Negative": 0.18, "Neutral": 0.10},
  #     "model_trained": False
  #   }

STATUS: ⚠️ The model is NOT trained yet.
  This file contains the full inference pipeline structure.
  It returns PLACEHOLDER results until a trained model checkpoint exists.
"""

import sys
import os
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config
from src.ocr_extractor import OCRExtractor
from src.image_encoder import ImageEncoder
from src.fusion_model import IndicSentMFusionModel


class MemePredictor:
    """
    Full inference pipeline: image → sentiment prediction.

    Loads all components lazily (only when first called) to keep
    startup time fast.
    """

    def __init__(self, model_path: str = None):
        """
        Initialize the predictor.

        Parameters
        ----------
        model_path : str, optional
            Path to a trained model checkpoint (.pt file).
            If None, uses Config.BEST_MODEL_PATH.
            If the checkpoint doesn't exist, runs in DEMO mode (no real predictions).
        """
        self.model_path = model_path or Config.BEST_MODEL_PATH
        self.model_trained = os.path.exists(self.model_path)

        # Initialize all sub-components
        self.ocr       = OCRExtractor()
        self.img_enc   = ImageEncoder()
        self.model     = IndicSentMFusionModel()
        self.device    = torch.device(Config.DEVICE)
        self.model     = self.model.to(self.device)

        # Try to load trained weights if they exist
        if self.model_trained:
            self._load_model()
        else:
            print(
                "⚠️  No trained model found.\n"
                f"   Expected at: {self.model_path}\n"
                "   Running in DEMO mode (predictions are placeholder only)."
            )

        # TextEncoder is imported here to avoid circular imports
        # and because it has a heavy download (we load it last)
        from src.text_encoder import TextEncoder
        self.txt_enc = TextEncoder()

    def _load_model(self):
        """Load model weights from checkpoint file."""
        try:
            state_dict = torch.load(self.model_path, map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            print(f"✅ Loaded trained model from: {self.model_path}")
        except Exception as e:
            print(f"⚠️  Failed to load model: {e}")
            self.model_trained = False

    def predict(self, image_input) -> dict:
        """
        Run the full pipeline on a meme image.

        Parameters
        ----------
        image_input : str or PIL.Image
            Meme image file path or PIL Image object.

        Returns
        -------
        dict with keys:
            text           : str   — OCR-extracted meme text
            label          : str   — "Positive", "Negative", or "Neutral"
            probabilities  : dict  — {label: probability} for all 3 classes
            model_trained  : bool  — whether a real model was used
            warning        : str   — message shown if model is not trained
        """
        # ── Step 1: Extract text from meme via OCR ────────────────────────
        extracted_text = self.ocr.extract(image_input)

        # ── Step 2: Encode text and image into feature vectors ─────────────
        text_features  = self.txt_enc.encode(extracted_text)
        image_features = self.img_enc.encode(image_input)

        # Move features to the right device
        text_features  = text_features.to(self.device)
        image_features = image_features.to(self.device)

        # ── Step 3: Run fusion model ───────────────────────────────────────
        result = self.model.predict(text_features, image_features)

        # ── Step 4: Format output ──────────────────────────────────────────
        label_probs = {
            Config.LABELS[i]: round(result["probabilities"][i], 4)
            for i in range(Config.NUM_CLASSES)
        }

        output = {
            "text":          extracted_text if extracted_text else "(No text detected)",
            "label":         result["label"],
            "probabilities": label_probs,
            "model_trained": self.model_trained,
        }

        if not self.model_trained:
            output["warning"] = (
                "⚠️ Model not trained yet. These are random outputs, NOT real predictions. "
                "Train the model first to get meaningful results."
            )

        return output


# ── Quick test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from PIL import Image
    print("Testing MemePredictor (DEMO mode — model not trained)...")

    predictor = MemePredictor()

    # Create a dummy test image
    dummy_img = Image.new("RGB", (400, 300), color=(255, 220, 180))

    result = predictor.predict(dummy_img)
    print("\n── Prediction Result ──")
    print(f"Extracted text : {result['text']}")
    print(f"Predicted label: {result['label']}")
    print(f"Probabilities  : {result['probabilities']}")
    print(f"Model trained  : {result['model_trained']}")
    if "warning" in result:
        print(f"Warning: {result['warning']}")

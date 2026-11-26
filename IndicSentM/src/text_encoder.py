"""
text_encoder.py — Text Feature Extraction using XLM-RoBERTa
============================================================
PURPOSE:
  Convert meme text (Hindi, English, Hinglish) into a numeric vector
  (a list of numbers) that the model can process.

WHY XLM-RoBERTa?
  - 'XLM' = Cross-Lingual Model → trained on 100 languages
  - 'RoBERTa' = a strong version of BERT (by Facebook AI)
  - It understands Hindi, English, and Hinglish out of the box
  - The 'base' version outputs a 768-dimensional vector per input

HOW IT WORKS:
  Text → Tokenizer → Token IDs → XLM-RoBERTa → 768-dim vector
  (The [CLS] token's output represents the whole sentence)

EXAMPLE:
  encoder = TextEncoder()
  vector = encoder.encode("जब exam नहीं पढ़ा but still confident")
  print(vector.shape)   # → torch.Size([768])
"""

import sys
import os
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class TextEncoder:
    """
    Encodes text into a fixed-size vector using XLM-RoBERTa.

    The model is downloaded automatically from Hugging Face on first use.
    Download size: ~1.1 GB. This is a one-time download.
    """

    def __init__(self):
        """Load the tokenizer and model from Hugging Face."""
        try:
            from transformers import AutoTokenizer, AutoModel

            print(f"Loading text model: {Config.TEXT_MODEL_NAME}")
            print("(First run downloads ~1.1 GB — please wait...)")

            # Tokenizer: converts raw text → token IDs (numbers)
            # AutoTokenizer automatically matches the right tokenizer for the model.
            self.tokenizer = AutoTokenizer.from_pretrained(Config.TEXT_MODEL_NAME)

            # Model: converts token IDs → semantic vector representations
            self.model = AutoModel.from_pretrained(Config.TEXT_MODEL_NAME)

            # Set model to evaluation mode (disables dropout, etc.)
            # We only switch to train() mode during actual training.
            self.model.eval()

            # Move model to CPU (or GPU if available)
            self.device = torch.device(Config.DEVICE)
            self.model = self.model.to(self.device)

            self._initialized = True
            print(f"✅ Text encoder loaded on {Config.DEVICE}")

        except ImportError:
            print("⚠️  transformers not installed. Run: pip install transformers")
            self._initialized = False

    def encode(self, text: str) -> torch.Tensor:
        """
        Convert a text string into a 768-dimensional feature vector.

        Parameters
        ----------
        text : str
            The meme text (Hindi, English, or Hinglish).
            If empty, returns a zero vector.

        Returns
        -------
        torch.Tensor of shape (768,)
            The [CLS] token embedding — represents the whole sentence.
        """
        if not self._initialized:
            # Return a zero vector as a safe fallback
            return torch.zeros(Config.TEXT_FEATURE_DIM)

        # Handle empty text: return zero vector
        if not text or text.strip() == "":
            return torch.zeros(Config.TEXT_FEATURE_DIM)

        # Tokenize the text:
        # - padding=True → pad shorter texts to same length
        # - truncation=True → cut longer texts to MAX_TEXT_LENGTH
        # - return_tensors="pt" → return PyTorch tensors (not Python lists)
        inputs = self.tokenizer(
            text,
            padding=True,
            truncation=True,
            max_length=Config.MAX_TEXT_LENGTH,
            return_tensors="pt"
        )

        # Move inputs to the same device as the model
        inputs = {key: val.to(self.device) for key, val in inputs.items()}

        # torch.no_grad() → don't compute gradients (saves memory during inference)
        with torch.no_grad():
            outputs = self.model(**inputs)

        # outputs.last_hidden_state shape: (batch_size, sequence_length, 768)
        # We want the [CLS] token (position 0), which summarizes the whole sequence.
        # .squeeze(0) removes the batch dimension (since batch_size=1 here).
        cls_embedding = outputs.last_hidden_state[:, 0, :].squeeze(0)

        return cls_embedding  # shape: (768,)


# ── Quick test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Testing TextEncoder...")
    encoder = TextEncoder()

    if encoder._initialized:
        sample = "यह बहुत funny है bro"
        vec = encoder.encode(sample)
        print(f"Input  : '{sample}'")
        print(f"Output shape: {vec.shape}")   # should be torch.Size([768])
        print(f"Output dtype: {vec.dtype}")

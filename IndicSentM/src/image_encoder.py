"""
image_encoder.py — Image Feature Extraction using ResNet-18
============================================================
PURPOSE:
  Convert a meme image into a numeric vector (512 numbers)
  that captures its visual content.

WHY ResNet-18?
  - ResNet (Residual Network) is a classic CNN for image understanding.
  - '18' means it has 18 layers — lightweight enough to run fast on a Mac.
  - Pre-trained on ImageNet (1.2 million images), so it already 'sees' shapes,
    colors, faces, objects — just needs fine-tuning for meme content.
  - Outputs a 512-dimensional feature vector after the final pooling layer.

HOW IT WORKS:
  Image (224×224 pixels)
    → Normalize (using ImageNet mean/std)
    → ResNet-18 convolutional layers
    → Global Average Pooling
    → 512-dim feature vector

EXAMPLE:
  from PIL import Image
  encoder = ImageEncoder()
  img = Image.open("meme.jpg")
  vector = encoder.encode(img)
  print(vector.shape)  # → torch.Size([512])
"""

import sys
import os
import torch
import torchvision.transforms as transforms
import torchvision.models as models
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class ImageEncoder:
    """
    Encodes an image into a 512-dimensional feature vector using ResNet-18.

    The model uses ImageNet pre-trained weights downloaded automatically
    by torchvision (~46 MB, one-time download).
    """

    def __init__(self):
        """Load pre-trained ResNet-18 and prepare the image transform pipeline."""

        # ── Image Preprocessing Pipeline ─────────────────────────────────
        # Every image MUST go through these exact steps before ResNet can process it.
        # This matches how ResNet-18 was trained on ImageNet.
        self.transform = transforms.Compose([
            # 1. Resize: make all images exactly 224×224 pixels
            transforms.Resize(Config.IMAGE_SIZE),

            # 2. Convert to RGB: ensures 3 channels (some PNGs have 4 channels)
            transforms.Lambda(lambda img: img.convert("RGB")),

            # 3. ToTensor: convert PIL Image [0-255] → PyTorch Tensor [0.0-1.0]
            transforms.ToTensor(),

            # 4. Normalize: shift pixel values using ImageNet statistics.
            # This is REQUIRED for pre-trained ResNet to work correctly.
            transforms.Normalize(
                mean=Config.IMAGE_MEAN,   # [0.485, 0.456, 0.406]
                std=Config.IMAGE_STD      # [0.229, 0.224, 0.225]
            )
        ])

        # ── Load ResNet-18 ────────────────────────────────────────────────
        # weights="DEFAULT" → use the best available pre-trained weights
        self.model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)

        # Remove the final classification layer (the "head").
        # We only want the feature extractor part, not the 1000-class classifier.
        # nn.Identity() means "do nothing" — it's a no-op replacement layer.
        import torch.nn as nn
        self.model.fc = nn.Identity()

        # Evaluation mode: disable dropout and batch norm training behavior
        self.model.eval()

        # Move to configured device
        self.device = torch.device(Config.DEVICE)
        self.model = self.model.to(self.device)

        print(f"✅ Image encoder (ResNet-18) loaded on {Config.DEVICE}")

    def encode(self, image_input) -> torch.Tensor:
        """
        Convert an image into a 512-dimensional feature vector.

        Parameters
        ----------
        image_input : PIL.Image or str
            A PIL Image object OR a file path string to the image.

        Returns
        -------
        torch.Tensor of shape (512,)
            Compact visual representation of the image.
        """
        try:
            # If input is a file path string, open it as PIL Image
            if isinstance(image_input, str):
                image_input = Image.open(image_input)

            # Apply preprocessing: resize, normalize, convert to tensor
            img_tensor = self.transform(image_input)

            # Add batch dimension: (3, 224, 224) → (1, 3, 224, 224)
            # ResNet expects a batch of images, even if it's just 1.
            img_tensor = img_tensor.unsqueeze(0).to(self.device)

            # Forward pass through ResNet-18 (no gradient computation needed)
            with torch.no_grad():
                features = self.model(img_tensor)   # shape: (1, 512)

            # Remove batch dimension: (1, 512) → (512,)
            return features.squeeze(0)

        except Exception as e:
            print(f"⚠️  Image encoding failed: {e}")
            # Return zero vector as a safe fallback
            return torch.zeros(Config.IMAGE_FEATURE_DIM)


# ── Quick test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Testing ImageEncoder...")
    encoder = ImageEncoder()

    # Create a small dummy image (black square) for testing
    dummy_image = Image.new("RGB", (300, 300), color=(100, 150, 200))
    vec = encoder.encode(dummy_image)
    print(f"Input  : RGB image 300×300")
    print(f"Output shape: {vec.shape}")   # should be torch.Size([512])
    print(f"Output dtype: {vec.dtype}")

"""
fusion_model.py — Multimodal Fusion Model
==========================================
PURPOSE:
  Combine text features (768-dim) and image features (512-dim)
  into a single prediction: Positive, Negative, or Neutral.

HOW IT WORKS:
  Text Vector (768)  ──┐
                        ├── Concatenate → 1280-dim → FC layers → 3 class scores
  Image Vector (512) ──┘

  This is called "Early Fusion" or "Late-Early Fusion":
  - We first extract features separately from each modality.
  - Then we combine (fuse) them before the final classifier.

WHY CONCATENATION?
  Simple and effective. The model learns which parts of the combined
  vector matter most for predicting sentiment.

ARCHITECTURE:
  Input: [text_feat (768) | image_feat (512)] → 1280-dim vector
    → Linear(1280 → 512) → ReLU → Dropout(0.3)
    → Linear(512 → 128)  → ReLU → Dropout(0.3)
    → Linear(128 → 3)    → (3 class logits: Positive, Negative, Neutral)
"""

import sys
import os
import torch
import torch.nn as nn

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class IndicSentMFusionModel(nn.Module):
    """
    The core neural network model for IndicSentM.

    It inherits from nn.Module, which is the base class for ALL
    neural networks in PyTorch.

    When you define forward(), PyTorch knows how data flows through
    the network.
    """

    def __init__(self):
        """
        Define all the layers of the network.

        Think of this like building the architecture blueprint.
        The actual computation happens in forward().
        """
        # Always call the parent class's __init__ first (PyTorch requirement)
        super(IndicSentMFusionModel, self).__init__()

        # ── Fusion Classifier ─────────────────────────────────────────────
        # This is a small Multi-Layer Perceptron (MLP) that takes the
        # concatenated feature vector and outputs 3 class scores.
        #
        # nn.Sequential: a container that runs layers one after another.
        self.classifier = nn.Sequential(
            # Layer 1: 1280 → 512
            nn.Linear(Config.FUSION_DIM, 512),   # fully connected layer
            nn.ReLU(),                            # activation: max(0, x)
            nn.Dropout(Config.DROPOUT_RATE),      # randomly zero some neurons

            # Layer 2: 512 → 128
            nn.Linear(512, 128),
            nn.ReLU(),
            nn.Dropout(Config.DROPOUT_RATE),

            # Output Layer: 128 → 3 (one score per class)
            # No activation here — we apply softmax later during inference.
            nn.Linear(128, Config.NUM_CLASSES)
        )

    def forward(self, text_features: torch.Tensor, image_features: torch.Tensor) -> torch.Tensor:
        """
        Forward pass: compute predictions from text + image features.

        Parameters
        ----------
        text_features : torch.Tensor of shape (batch_size, 768)
        image_features : torch.Tensor of shape (batch_size, 512)

        Returns
        -------
        torch.Tensor of shape (batch_size, 3)
            Raw logits (un-normalized scores) for each class.
            Use softmax to convert to probabilities.
        """
        # Concatenate along the feature dimension (dim=1)
        # (batch, 768) + (batch, 512) → (batch, 1280)
        fused = torch.cat([text_features, image_features], dim=1)

        # Pass through the classifier layers
        logits = self.classifier(fused)   # shape: (batch, 3)

        return logits

    def predict(self, text_features: torch.Tensor, image_features: torch.Tensor):
        """
        Convenience method: returns predicted class index and probabilities.

        Returns
        -------
        dict with keys:
            'label'       : str, e.g. "Positive"
            'label_index' : int, e.g. 0
            'probabilities': list of floats, e.g. [0.75, 0.15, 0.10]
        """
        self.eval()
        with torch.no_grad():
            # Add batch dimension if single sample
            if text_features.dim() == 1:
                text_features = text_features.unsqueeze(0)
            if image_features.dim() == 1:
                image_features = image_features.unsqueeze(0)

            logits = self.forward(text_features, image_features)

            # Softmax converts logits to probabilities (sum = 1.0)
            probs = torch.softmax(logits, dim=1).squeeze(0)

            # argmax gives the index of the highest probability
            pred_idx = probs.argmax().item()
            pred_label = Config.LABELS[pred_idx]

        return {
            "label":         pred_label,
            "label_index":   pred_idx,
            "probabilities": probs.tolist()
        }


# ── Quick test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Testing IndicSentMFusionModel...")

    model = IndicSentMFusionModel()
    print(model)   # Prints the layer structure

    # Create random dummy tensors to simulate text + image features
    dummy_text  = torch.randn(1, Config.TEXT_FEATURE_DIM)    # (1, 768)
    dummy_image = torch.randn(1, Config.IMAGE_FEATURE_DIM)   # (1, 512)

    result = model.predict(dummy_text, dummy_image)
    print(f"\nPrediction (random input): {result['label']}")
    print(f"Probabilities: {[f'{p:.2%}' for p in result['probabilities']]}")
    print("✅ Fusion model working correctly!")

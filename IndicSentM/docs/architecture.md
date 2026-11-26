# IndicSentM — Architecture Documentation

## 1. Overview

IndicSentM uses a **multimodal approach**: it processes meme text and meme image
separately, then combines the information to predict sentiment.

## 2. Pipeline Steps

```
┌─────────────────────────────────────────────────────────────────┐
│                        Input: Meme Image                         │
└───────────────────────────────┬─────────────────────────────────┘
                                │
           ┌────────────────────┴────────────────────┐
           ▼                                         ▼
  ┌─────────────────┐                    ┌─────────────────────┐
  │  OCR Extractor  │                    │   Image Encoder     │
  │  (EasyOCR)      │                    │   (ResNet-18)       │
  │                 │                    │                     │
  │  Meme Image →   │                    │  Meme Image →       │
  │  Hindi/English  │                    │  512-dim vector     │
  │  text string    │                    └──────────┬──────────┘
  └────────┬────────┘                              │
           ▼                                       │
  ┌─────────────────┐                             │
  │  Text Encoder   │                             │
  │ (XLM-RoBERTa)   │                             │
  │                 │                             │
  │  text string →  │                             │
  │  768-dim vector │                             │
  └────────┬────────┘                             │
           └────────────────┬────────────────────┘
                            ▼
              ┌─────────────────────────┐
              │  Fusion (Concatenation) │
              │  [768 | 512] → 1280-dim │
              └────────────┬────────────┘
                            ▼
              ┌─────────────────────────┐
              │  MLP Classifier         │
              │  1280 → 512 → 128 → 3  │
              └────────────┬────────────┘
                            ▼
              ┌─────────────────────────┐
              │  Output: Sentiment      │
              │  Positive / Negative /  │
              │  Neutral                │
              └─────────────────────────┘
```

## 3. Module Details

| Module | File | Input | Output | Technology |
|--------|------|-------|--------|-----------|
| OCR | `src/ocr_extractor.py` | Meme image | Hindi+English text | EasyOCR |
| Text Encoder | `src/text_encoder.py` | Text string | 768-dim vector | XLM-RoBERTa-base |
| Image Encoder | `src/image_encoder.py` | Meme image | 512-dim vector | ResNet-18 (ImageNet) |
| Fusion Model | `src/fusion_model.py` | (768+512) vectors | 3-class logits | PyTorch MLP |
| Predictor | `src/predictor.py` | Meme image | Dict with label+probs | All above |
| UI | `app/streamlit_app.py` | User upload | Visual result | Streamlit |

## 4. Why These Models?

### XLM-RoBERTa
- Trained on CommonCrawl data in 100 languages
- Understands Hindi Devanagari script natively
- Also handles Hinglish (Latin-script Hindi mixed with English)
- 768-dimensional [CLS] embedding captures sentence-level semantics

### ResNet-18
- Winner of ImageNet 2015 classification challenge
- Skip connections prevent vanishing gradient problem
- 18-layer version balances accuracy vs. speed (runs well on CPU)
- Final 512-dim pooled features capture object-level semantics

### Early Fusion (Concatenation)
- Simple and interpretable
- Each modality contributes equally at the start
- The MLP learns which modality to trust more for each sample

## 5. Fusion Strategies (For Reference)

| Strategy | Description | Pros | Cons |
|----------|-------------|------|------|
| **Early Fusion** ✅ | Concatenate features before classifier | Simple, fast | Doesn't model cross-modal interactions |
| Late Fusion | Classify each modality separately, combine predictions | Modular | Loses cross-modal signals |
| Cross-Attention | Attend text and image to each other | Powerful | Complex, slow to train |

We start with Early Fusion and can upgrade in future phases.

## 6. Training Setup (Phase 2)

> ⚠️ NOT yet implemented. This is the planned setup.

- **Loss function:** Cross-Entropy Loss (standard for multi-class classification)
- **Optimizer:** AdamW (Adam with weight decay, works well for Transformers)
- **Scheduler:** Linear warmup + cosine decay
- **Frozen backbone:** XLM-RoBERTa frozen for first 2 epochs, then fine-tuned
- **Metrics:** Accuracy, Macro F1, Per-class F1 (using scikit-learn)

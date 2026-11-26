"""
config.py — IndicSentM Configuration File
==========================================
This file is the SINGLE place where you control all settings for the project.

WHY have a config file?
  Instead of hunting through 10 different files to change, say, the batch size,
  you change it here ONCE and every other file automatically uses the new value.

HOW to use it in other files:
  from config import Config
  print(Config.TEXT_MODEL_NAME)   # → "xlm-roberta-base"
"""

import os

# ── Figure out the absolute path to this project folder ────────────────────
# os.path.abspath(__file__)  → full path to this config.py file
# os.path.dirname(...)       → strips filename, leaves the folder path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


class Config:
    """
    Central configuration class for IndicSentM.

    All settings are grouped by category.
    Change values here — the rest of the code will pick them up automatically.
    """

    # ── Project Identity ──────────────────────────────────────────────────
    PROJECT_NAME = "IndicSentM"
    VERSION      = "0.1.0"
    DESCRIPTION  = (
        "Multimodal Sentiment Analysis for Indian-Language Memes "
        "using Text (XLM-RoBERTa) and Image (ResNet-18) features."
    )

    # ── Supported Languages ───────────────────────────────────────────────
    # EasyOCR language codes:  'en' = English, 'hi' = Hindi
    # Hinglish is English-script Hindi, so 'en' covers it.
    SUPPORTED_LANGUAGES = ["en", "hi"]   # used by OCR extractor

    # ── Sentiment Labels ──────────────────────────────────────────────────
    # The model predicts one of these three classes.
    # ORDER MATTERS: index 0 → Positive, 1 → Negative, 2 → Neutral
    LABELS        = ["Positive", "Negative", "Neutral"]
    NUM_CLASSES   = len(LABELS)                # = 3

    # ── Pretrained Model Names (from Hugging Face) ────────────────────────
    # These are downloaded automatically on first use (~1 GB total).
    # 'xlm-roberta-base' supports 100+ languages including Hindi.
    TEXT_MODEL_NAME  = "xlm-roberta-base"

    # ResNet-18 is built into torchvision — no download name needed.
    IMAGE_MODEL_NAME = "resnet18"

    # ── Text Processing Settings ──────────────────────────────────────────
    # MAX_TEXT_LENGTH: maximum number of tokens (word-pieces) the text encoder
    # will accept. Meme text is usually short, so 128 is more than enough.
    MAX_TEXT_LENGTH = 128

    # ── Image Processing Settings ─────────────────────────────────────────
    # ResNet-18 expects images of exactly 224×224 pixels.
    IMAGE_SIZE = (224, 224)

    # ImageNet normalization values (standard for ResNet models).
    # These numbers were computed on the ImageNet dataset and are always used
    # when you use a pre-trained ResNet.
    IMAGE_MEAN = [0.485, 0.456, 0.406]
    IMAGE_STD  = [0.229, 0.224, 0.225]

    # ── Model Architecture ────────────────────────────────────────────────
    # After XLM-RoBERTa, text features have size 768.
    TEXT_FEATURE_DIM  = 768

    # After ResNet-18 (global average pooling), image features have size 512.
    IMAGE_FEATURE_DIM = 512

    # Fused feature dimension = text + image = 768 + 512 = 1280
    FUSION_DIM = TEXT_FEATURE_DIM + IMAGE_FEATURE_DIM   # = 1280

    # Dropout probability: randomly zeroes some neurons during training
    # to prevent overfitting (memorizing training data).
    DROPOUT_RATE = 0.3

    # ── Training Hyperparameters ──────────────────────────────────────────
    # (These will be used in Phase 2 — model training. Defined here for reference.)
    BATCH_SIZE    = 16       # Number of memes processed together per step
    LEARNING_RATE = 2e-5     # How fast the model learns (small = safer)
    NUM_EPOCHS    = 10       # How many times the model sees the whole dataset
    WEIGHT_DECAY  = 1e-4     # Regularization to avoid overfitting

    # Train/Validation/Test split ratios (must add up to 1.0)
    TRAIN_SPLIT = 0.70
    VAL_SPLIT   = 0.15
    TEST_SPLIT  = 0.15

    # ── File & Folder Paths ───────────────────────────────────────────────
    # All paths are built relative to PROJECT_ROOT so the project
    # works from any location on your computer.
    DATASET_RAW_DIR       = os.path.join(PROJECT_ROOT, "dataset", "raw")
    DATASET_PROCESSED_DIR = os.path.join(PROJECT_ROOT, "dataset", "processed")
    CHECKPOINTS_DIR       = os.path.join(PROJECT_ROOT, "checkpoints")
    OUTPUTS_DIR           = os.path.join(PROJECT_ROOT, "outputs")
    PREDICTIONS_DIR       = os.path.join(PROJECT_ROOT, "outputs", "predictions")
    PLOTS_DIR             = os.path.join(PROJECT_ROOT, "outputs", "plots")

    # Name of the best model checkpoint saved during training
    BEST_MODEL_FILENAME = "best_model.pt"
    BEST_MODEL_PATH     = os.path.join(CHECKPOINTS_DIR, BEST_MODEL_FILENAME)

    # ── Dataset CSV Settings ──────────────────────────────────────────────
    # These are the EXACT column names your CSV file must have.
    # If your CSV uses different column names, change them here.
    CSV_COLUMN_IMAGE    = "image_filename"  # Column with image file names
    CSV_COLUMN_TEXT     = "text"            # Column with meme text
    CSV_COLUMN_LABEL    = "label"           # Column with sentiment label

    # The CSV file name inside dataset/raw/
    DATASET_CSV_FILENAME = "memes.csv"
    DATASET_CSV_PATH     = os.path.join(PROJECT_ROOT, "dataset", "raw", "memes.csv")

    # Cleaned output CSV (written to dataset/processed/)
    CLEANED_CSV_FILENAME = "memes_clean.csv"
    CLEANED_CSV_PATH     = os.path.join(PROJECT_ROOT, "dataset", "processed", "memes_clean.csv")

    # Valid label strings (lowercase). Your CSV labels must match exactly.
    VALID_LABELS = ["positive", "negative", "neutral"]

    # Allowed image file extensions
    ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    # ── Dataset Split Files (created during training prep) ────────────────
    TRAIN_CSV_PATH = os.path.join(PROJECT_ROOT, "dataset", "processed", "train.csv")
    VAL_CSV_PATH   = os.path.join(PROJECT_ROOT, "dataset", "processed", "val.csv")
    TEST_CSV_PATH  = os.path.join(PROJECT_ROOT, "dataset", "processed", "test.csv")

    # ── Misc ──────────────────────────────────────────────────────────────
    RANDOM_SEED = 42    # Set a fixed seed for reproducibility
    DEVICE      = "cpu" # 'cpu' works on all Macs; change to 'cuda' if you have an NVIDIA GPU


# ── Quick sanity check ────────────────────────────────────────────────────
# Running this file directly (python config.py) will print the settings.
if __name__ == "__main__":
    print(f"Project  : {Config.PROJECT_NAME} v{Config.VERSION}")
    print(f"Labels   : {Config.LABELS}")
    print(f"Languages: {Config.SUPPORTED_LANGUAGES}")
    print(f"Text model : {Config.TEXT_MODEL_NAME}")
    print(f"Image model: {Config.IMAGE_MODEL_NAME}")
    print(f"Fusion dim : {Config.FUSION_DIM}")
    print(f"Project root: {PROJECT_ROOT}")

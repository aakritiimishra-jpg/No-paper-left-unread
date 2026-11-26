"""
src/dataset_loader.py — PyTorch Dataset for IndicSentM
=======================================================
PURPOSE:
  This file defines a custom PyTorch Dataset class that:
    1. Reads your labeled meme CSV file
    2. Loads each meme image from disk
    3. Applies image preprocessing (resize, normalize)
    4. Returns (image_tensor, text, label_index) for each meme

WHY DO WE NEED A DATASET CLASS?
  PyTorch's DataLoader needs to know HOW to load your data.
  You teach it by writing a class with two methods:
    - __len__()    → "how many samples total?"
    - __getitem__() → "give me sample number i"

  The DataLoader then batches samples automatically and shuffles them.

HOW TO USE (once you have your dataset):
  from src.dataset_loader import MemeSentimentDataset
  from torch.utils.data import DataLoader

  dataset = MemeSentimentDataset(
      csv_path="dataset/processed/memes_clean.csv",
      images_dir="dataset/raw/images/"
  )
  loader = DataLoader(dataset, batch_size=16, shuffle=True)

  for batch in loader:
      images  = batch["image"]    # shape: (16, 3, 224, 224)
      texts   = batch["text"]     # list of 16 strings
      labels  = batch["label"]    # shape: (16,) — 0, 1, or 2
      ...

CSV FORMAT EXPECTED:
  image_filename,text,label
  meme001.jpg,जब exam नहीं पढ़ा but still confident 😂,positive
  meme002.jpg,Life is so hard right now,negative
  meme003.jpg,Monday morning mood,neutral
"""

import os
import sys
from typing import Optional, Callable

import pandas as pd
from PIL import Image
import torch
from torch.utils.data import Dataset
import torchvision.transforms as transforms

# Add project root to path so we can import config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class MemeSentimentDataset(Dataset):
    """
    PyTorch Dataset for the IndicSentM meme sentiment task.

    Reads a CSV file and returns image tensors + text + labels.

    Attributes
    ----------
    csv_path   : str — path to the (cleaned) CSV file
    images_dir : str — folder where meme image files are stored
    transform  : callable — image preprocessing pipeline
    data       : pd.DataFrame — the loaded CSV data
    """

    # Map string labels → integer class indices
    # This must match the order in Config.LABELS
    LABEL_TO_IDX = {
        "positive": 0,
        "negative": 1,
        "neutral":  2,
    }

    def __init__(
        self,
        csv_path: str,
        images_dir: str,
        transform: Optional[Callable] = None,
        verbose: bool = True,
    ):
        """
        Initialize the dataset.

        Parameters
        ----------
        csv_path   : str
            Path to the CSV file. Must have columns:
            'image_filename', 'text', 'label'

        images_dir : str
            Path to the folder containing the meme images.
            Example: "dataset/raw/images/"

        transform  : callable, optional
            A torchvision transform pipeline. If None, the standard
            ResNet-18 preprocessing pipeline is used automatically.

        verbose    : bool
            If True, prints info about how many samples were loaded.
        """
        self.csv_path   = csv_path
        self.images_dir = images_dir

        # ── Load the CSV ───────────────────────────────────────────────────
        if not os.path.exists(csv_path):
            raise FileNotFoundError(
                f"CSV file not found: {csv_path}\n"
                f"Please run the dataset validation and cleaning scripts first.\n"
                f"See: dataset/README_DATASET.md for instructions."
            )

        self.data = pd.read_csv(csv_path)

        # ── Validate required columns ──────────────────────────────────────
        required_cols = [
            Config.CSV_COLUMN_IMAGE,
            Config.CSV_COLUMN_TEXT,
            Config.CSV_COLUMN_LABEL,
        ]
        missing_cols = [c for c in required_cols if c not in self.data.columns]
        if missing_cols:
            raise ValueError(
                f"CSV is missing required columns: {missing_cols}\n"
                f"Found columns: {list(self.data.columns)}\n"
                f"Expected: {required_cols}"
            )

        # ── Normalize labels to lowercase ──────────────────────────────────
        self.data[Config.CSV_COLUMN_LABEL] = (
            self.data[Config.CSV_COLUMN_LABEL].str.strip().str.lower()
        )

        # ── Fill missing text with empty string ───────────────────────────
        # Some memes have no text — that's okay, the text encoder handles it.
        self.data[Config.CSV_COLUMN_TEXT] = (
            self.data[Config.CSV_COLUMN_TEXT].fillna("").astype(str)
        )

        # ── Setup image transform ──────────────────────────────────────────
        # If no custom transform is passed, use the standard ResNet-18 pipeline.
        if transform is not None:
            self.transform = transform
        else:
            self.transform = transforms.Compose([
                transforms.Resize(Config.IMAGE_SIZE),          # 224×224
                transforms.Lambda(lambda img: img.convert("RGB")),  # ensure 3 channels
                transforms.ToTensor(),                          # PIL → Tensor [0,1]
                transforms.Normalize(
                    mean=Config.IMAGE_MEAN,                     # ImageNet mean
                    std=Config.IMAGE_STD                        # ImageNet std
                ),
            ])

        if verbose:
            self._print_summary()

    def _print_summary(self):
        """Print a summary of the loaded dataset."""
        total = len(self.data)
        label_col = Config.CSV_COLUMN_LABEL
        counts = self.data[label_col].value_counts()
        print(f"\n📊 Dataset loaded: {self.csv_path}")
        print(f"   Total samples : {total}")
        for lbl in Config.VALID_LABELS:
            count = counts.get(lbl, 0)
            pct = (count / total * 100) if total > 0 else 0
            print(f"   {lbl.capitalize():10s}: {count:4d}  ({pct:.1f}%)")
        print()

    def __len__(self) -> int:
        """
        Return the total number of samples in the dataset.

        Called automatically by PyTorch DataLoader.
        Example: len(dataset) → 500
        """
        return len(self.data)

    def __getitem__(self, idx: int) -> dict:
        """
        Return one sample (image tensor, text, label) by index.

        Called automatically by PyTorch DataLoader.
        Returns a dictionary so each field is named clearly.

        Parameters
        ----------
        idx : int — the index of the sample (0 to len-1)

        Returns
        -------
        dict with keys:
            "image"     : torch.Tensor of shape (3, 224, 224)
            "text"      : str — meme text (may be empty)
            "label"     : torch.Tensor (scalar int64) — 0, 1, or 2
            "image_path": str — full path to the image file (useful for debugging)
        """
        # Get this row from the DataFrame
        row = self.data.iloc[idx]

        # ── Load Image ─────────────────────────────────────────────────────
        image_filename = str(row[Config.CSV_COLUMN_IMAGE]).strip()
        image_path     = os.path.join(self.images_dir, image_filename)

        try:
            image = Image.open(image_path).convert("RGB")
            image_tensor = self.transform(image)
        except FileNotFoundError:
            # If image is missing, return a black image tensor as fallback.
            # This should NOT happen if you ran validate_dataset.py first.
            print(f"⚠️  Image not found: {image_path} — using black placeholder")
            image_tensor = torch.zeros(3, Config.IMAGE_SIZE[0], Config.IMAGE_SIZE[1])
        except Exception as e:
            print(f"⚠️  Error loading {image_path}: {e} — using black placeholder")
            image_tensor = torch.zeros(3, Config.IMAGE_SIZE[0], Config.IMAGE_SIZE[1])

        # ── Get Text ───────────────────────────────────────────────────────
        text = str(row[Config.CSV_COLUMN_TEXT])

        # ── Get Label ──────────────────────────────────────────────────────
        label_str = str(row[Config.CSV_COLUMN_LABEL]).strip().lower()
        label_idx = self.LABEL_TO_IDX.get(label_str, -1)

        if label_idx == -1:
            # Unknown label — this should not happen after cleaning
            print(f"⚠️  Unknown label '{label_str}' at index {idx} — defaulting to Neutral (2)")
            label_idx = 2

        # torch.tensor(label_idx, dtype=torch.long) creates a scalar tensor
        # dtype=torch.long = int64, which is what CrossEntropyLoss expects
        label_tensor = torch.tensor(label_idx, dtype=torch.long)

        return {
            "image":      image_tensor,   # (3, 224, 224) float tensor
            "text":       text,           # string
            "label":      label_tensor,   # scalar int64 tensor (0, 1, or 2)
            "image_path": image_path,     # for debugging
        }

    @staticmethod
    def collate_fn(batch: list) -> dict:
        """
        Custom collate function for DataLoader.

        PyTorch's default collate_fn can't stack lists of strings,
        so we write a custom one that handles the 'text' field separately.

        Parameters
        ----------
        batch : list of dicts — each dict from __getitem__

        Returns
        -------
        dict with batched tensors and a list of strings
        """
        return {
            "image":      torch.stack([item["image"] for item in batch]),
            "text":       [item["text"] for item in batch],
            "label":      torch.stack([item["label"] for item in batch]),
            "image_path": [item["image_path"] for item in batch],
        }


def create_data_loaders(
    train_csv: str,
    val_csv: str,
    test_csv: str,
    images_dir: str,
    batch_size: int = None,
) -> tuple:
    """
    Convenience function: create DataLoaders for train, val, and test splits.

    Call this in your training script instead of manually building datasets.

    Parameters
    ----------
    train_csv  : str — path to training CSV
    val_csv    : str — path to validation CSV
    test_csv   : str — path to test CSV
    images_dir : str — folder containing all meme images
    batch_size : int — overrides Config.BATCH_SIZE if provided

    Returns
    -------
    (train_loader, val_loader, test_loader) — three DataLoader objects
    """
    from torch.utils.data import DataLoader

    bs = batch_size or Config.BATCH_SIZE

    train_dataset = MemeSentimentDataset(train_csv, images_dir)
    val_dataset   = MemeSentimentDataset(val_csv,   images_dir, verbose=False)
    test_dataset  = MemeSentimentDataset(test_csv,  images_dir, verbose=False)

    train_loader = DataLoader(
        train_dataset,
        batch_size=bs,
        shuffle=True,            # shuffle training data every epoch
        collate_fn=MemeSentimentDataset.collate_fn,
        num_workers=0,           # 0 = no multiprocessing (safe on all Macs)
        pin_memory=False,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=bs,
        shuffle=False,           # never shuffle validation/test
        collate_fn=MemeSentimentDataset.collate_fn,
        num_workers=0,
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=bs,
        shuffle=False,
        collate_fn=MemeSentimentDataset.collate_fn,
        num_workers=0,
    )

    return train_loader, val_loader, test_loader


# ── Quick test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("MemeSentimentDataset — self test")
    print("This script loads the dataset and prints the first sample.")
    print(f"Expected CSV: {Config.CLEANED_CSV_PATH}")
    print(f"Expected images dir: {Config.DATASET_RAW_DIR}/images/")
    print()
    print("Please run dataset/validate_dataset.py and dataset/clean_dataset.py first.")

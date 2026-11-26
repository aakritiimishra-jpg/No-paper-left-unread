"""
clean_dataset.py — Dataset Cleaning Script for IndicSentM
==========================================================
PURPOSE:
  After running validate_dataset.py, you may find issues in your data.
  This script fixes the most common problems AUTOMATICALLY and saves
  a clean version of your CSV to dataset/processed/memes_clean.csv.

WHAT IT FIXES AUTOMATICALLY:
  ✅ Strips extra whitespace from text, filenames, and labels
  ✅ Converts labels to lowercase (Positive → positive)
  ✅ Removes rows with INVALID labels (bad data = bad model)
  ✅ Removes rows where the image file does NOT exist on disk
  ✅ Removes DUPLICATE rows (same image filename appearing twice)
  ✅ Fills missing text with empty string "" (safe for text encoder)
  ✅ Removes completely empty rows

WHAT IT DOES NOT CHANGE:
  ❌ Your original CSV (dataset/raw/memes.csv) is NEVER modified
  ❌ Image files are never deleted
  ❌ Labels are never changed (only invalid ones are removed)

HOW TO RUN:
  cd ~/Desktop/No_paper_left_unread/IndicSentM
  source venv/bin/activate
  python dataset/clean_dataset.py

  Custom paths:
  python dataset/clean_dataset.py --csv dataset/raw/memes.csv --images dataset/raw/images/ --output dataset/processed/memes_clean.csv

OUTPUT:
  A clean CSV is written to: dataset/processed/memes_clean.csv
  This is what the training script will read.
"""

import os
import sys
import argparse
import pandas as pd
from pathlib import Path

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
from config import Config

# ANSI colours
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def log_step(step_num, title):
    print(f"\n{BOLD}{CYAN}Step {step_num}: {title}{RESET}")

def log_removed(n, reason):
    if n > 0:
        print(f"  {YELLOW}⚠️  Removed {n} rows — {reason}{RESET}")
    else:
        print(f"  {GREEN}✅ 0 rows removed — {reason}{RESET}")

def log_ok(msg):
    print(f"  {GREEN}✅ {msg}{RESET}")

def log_info(msg):
    print(f"  {CYAN}ℹ️  {msg}{RESET}")


def clean_dataset(csv_path: str, images_dir: str, output_path: str) -> bool:
    """
    Clean the raw meme dataset CSV and write a clean version.

    Parameters
    ----------
    csv_path    : str — path to raw CSV (dataset/raw/memes.csv)
    images_dir  : str — path to images folder (dataset/raw/images/)
    output_path : str — where to write the clean CSV

    Returns
    -------
    bool — True if cleaning succeeded and clean CSV was written.
    """
    print(f"\n{BOLD}{'═'*55}")
    print(f"  IndicSentM — Dataset Cleaner")
    print(f"{'═'*55}{RESET}")
    print(f"  Input  : {csv_path}")
    print(f"  Images : {images_dir}")
    print(f"  Output : {output_path}")

    # ── Check input CSV exists ─────────────────────────────────────────────
    if not os.path.exists(csv_path):
        print(f"\n  {RED}❌ CSV not found: {csv_path}")
        print(f"     Place your dataset CSV at that location first.{RESET}")
        return False

    # ── Load CSV ───────────────────────────────────────────────────────────
    log_step(1, "Loading CSV")
    try:
        df = pd.read_csv(csv_path)
        print(f"  Loaded {len(df)} rows from {csv_path}")
        print(f"  Columns found: {list(df.columns)}")
    except Exception as e:
        print(f"\n  {RED}❌ Failed to read CSV: {e}{RESET}")
        return False

    original_count = len(df)

    # ── Check required columns ─────────────────────────────────────────────
    log_step(2, "Checking columns")
    required_cols = [Config.CSV_COLUMN_IMAGE, Config.CSV_COLUMN_TEXT, Config.CSV_COLUMN_LABEL]
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        print(f"\n  {RED}❌ Missing required columns: {missing_cols}")
        print(f"     Cannot continue. Fix your CSV file first.{RESET}")
        return False
    log_ok(f"Required columns present: {required_cols}")

    # ── Step 3: Strip whitespace ───────────────────────────────────────────
    log_step(3, "Stripping whitespace from all columns")
    df[Config.CSV_COLUMN_IMAGE] = df[Config.CSV_COLUMN_IMAGE].astype(str).str.strip()
    df[Config.CSV_COLUMN_LABEL] = df[Config.CSV_COLUMN_LABEL].astype(str).str.strip()
    df[Config.CSV_COLUMN_TEXT]  = df[Config.CSV_COLUMN_TEXT].astype(str).str.strip()
    log_ok("Whitespace stripped.")

    # ── Step 4: Normalize labels to lowercase ──────────────────────────────
    log_step(4, "Normalizing labels to lowercase")
    before = df[Config.CSV_COLUMN_LABEL].copy()
    df[Config.CSV_COLUMN_LABEL] = df[Config.CSV_COLUMN_LABEL].str.lower()
    changed = (before != df[Config.CSV_COLUMN_LABEL]).sum()
    log_ok(f"Labels normalized. {changed} labels were converted to lowercase.")

    # ── Step 5: Remove completely empty rows ───────────────────────────────
    log_step(5, "Removing completely empty rows")
    before_len = len(df)
    df.dropna(how="all", inplace=True)
    df.reset_index(drop=True, inplace=True)
    log_removed(before_len - len(df), "completely empty rows")

    # ── Step 6: Remove invalid labels ─────────────────────────────────────
    log_step(6, "Removing rows with invalid labels")
    before_len = len(df)
    valid_mask = df[Config.CSV_COLUMN_LABEL].isin(Config.VALID_LABELS)
    invalid_df = df[~valid_mask]
    if len(invalid_df) > 0:
        print(f"  Removing rows with labels: {invalid_df[Config.CSV_COLUMN_LABEL].unique().tolist()}")
    df = df[valid_mask].reset_index(drop=True)
    log_removed(before_len - len(df), "invalid label values")

    # ── Step 7: Remove rows where image file is missing ───────────────────
    log_step(7, "Removing rows where image file doesn't exist on disk")
    before_len = len(df)

    def image_exists(filename):
        """Return True if the image file exists in images_dir."""
        return os.path.exists(os.path.join(images_dir, str(filename)))

    # Only check images if the directory exists
    if os.path.isdir(images_dir):
        exists_mask = df[Config.CSV_COLUMN_IMAGE].apply(image_exists)
        missing_images = df[~exists_mask][Config.CSV_COLUMN_IMAGE].tolist()
        df = df[exists_mask].reset_index(drop=True)
        log_removed(before_len - len(df), "image file missing on disk")
        if missing_images:
            log_info(f"Sample missing images: {missing_images[:5]}")
    else:
        print(f"  {YELLOW}⚠️  Images directory not found: {images_dir}{RESET}")
        print(f"     Skipping image existence check.")
        print(f"     Make sure to place images at: {images_dir}")

    # ── Step 8: Remove duplicate image filenames ───────────────────────────
    log_step(8, "Removing duplicate image filenames (keeping first occurrence)")
    before_len = len(df)
    df.drop_duplicates(subset=[Config.CSV_COLUMN_IMAGE], keep="first", inplace=True)
    df.reset_index(drop=True, inplace=True)
    log_removed(before_len - len(df), "duplicate image filenames")

    # ── Step 9: Fill missing text with empty string ────────────────────────
    log_step(9, "Handling missing text values")
    # Replace 'nan' string (which pandas sometimes writes) with empty string
    df[Config.CSV_COLUMN_TEXT] = df[Config.CSV_COLUMN_TEXT].replace("nan", "").fillna("")
    empty_text_count = (df[Config.CSV_COLUMN_TEXT].str.strip() == "").sum()
    if empty_text_count > 0:
        print(f"  {YELLOW}⚠️  {empty_text_count} rows have empty text "
              f"(replaced NaN with ''). These will use zero-vector for text.{RESET}")
    else:
        log_ok("All rows have text. No empty text values.")

    # ── Step 10: Save clean CSV ────────────────────────────────────────────
    log_step(10, "Saving clean CSV")

    # Create the output directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    df.to_csv(output_path, index=False, encoding="utf-8")
    log_ok(f"Clean CSV saved to: {output_path}")

    # ── Final Summary ──────────────────────────────────────────────────────
    removed_total = original_count - len(df)

    print(f"\n{BOLD}{'═'*55}")
    print(f"  CLEANING SUMMARY")
    print(f"{'═'*55}{RESET}")
    print(f"  Original rows : {original_count}")
    print(f"  Rows removed  : {removed_total}")
    print(f"  {GREEN}{BOLD}Clean rows    : {len(df)}{RESET}")

    # Label distribution
    print(f"\n  Label distribution in clean dataset:")
    counts = df[Config.CSV_COLUMN_LABEL].value_counts()
    for lbl in Config.VALID_LABELS:
        n = counts.get(lbl, 0)
        pct = n / len(df) * 100 if len(df) > 0 else 0
        bar = "█" * int(pct / 5)   # simple ASCII bar chart (max 20 chars)
        print(f"  {lbl.capitalize():10s}: {n:4d}  ({pct:5.1f}%)  {CYAN}{bar}{RESET}")

    print(f"\n  {GREEN}{BOLD}✅ Cleaning complete!{RESET}")
    print(f"  {CYAN}Next step: python dataset/dataset_stats.py{RESET}")
    print(f"  {CYAN}      Then: python dataset/validate_dataset.py --csv {output_path}{RESET}\n")

    return True


# ═══════════════════════════════════════════════════════════════════════════
# COMMAND-LINE ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="IndicSentM Dataset Cleaner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dataset/clean_dataset.py
  python dataset/clean_dataset.py --csv dataset/raw/memes.csv --images dataset/raw/images/ --output dataset/processed/memes_clean.csv
        """
    )
    parser.add_argument(
        "--csv",
        type=str,
        default=Config.DATASET_CSV_PATH,
        help=f"Path to raw CSV (default: {Config.DATASET_CSV_PATH})"
    )
    parser.add_argument(
        "--images",
        type=str,
        default=os.path.join(Config.DATASET_RAW_DIR, "images"),
        help="Path to images folder (default: dataset/raw/images/)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=Config.CLEANED_CSV_PATH,
        help=f"Where to save the clean CSV (default: {Config.CLEANED_CSV_PATH})"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    success = clean_dataset(
        csv_path=args.csv,
        images_dir=args.images,
        output_path=args.output,
    )
    sys.exit(0 if success else 1)

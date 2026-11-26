"""
memotion_adapter.py — Convert SemEval-2020 Task 8 (Memotion) → IndicSentM Format
===================================================================================

PURPOSE:
  The Memotion dataset uses different column names than IndicSentM expects.
  This script reads the raw Memotion CSV and converts it into the exact
  format that IndicSentM's pipeline understands.

WHAT IS THE MEMOTION DATASET?
  SemEval-2020 Task 8 "Memotion Analysis" is an academic meme dataset with:
  - ~6,992 meme images (English + some multilingual)
  - Human-annotated sentiment labels for Subtask A: positive / negative / neutral
  - OCR-extracted meme text in the 'text_corrected' column
  - Multiple subtasks (we only use Subtask A — sentiment)

MEMOTION CSV COLUMNS (what you download from Kaggle):
  image_name       → filename of the meme image (e.g. image_1.jpg)
  text_corrected   → manually corrected OCR text from the meme
  text_ocr         → raw OCR text (less clean — we prefer text_corrected)
  overall_sentiment → Subtask A label: 'positive', 'negative', 'neutral'
  humour           → Subtask B (we ignore this)
  sarcasm          → Subtask B (we ignore this)
  offensive        → Subtask B (we ignore this)
  motivational     → Subtask B (we ignore this)

INDICSENTM CSV COLUMNS (what this script produces):
  image_filename   → same as image_name
  text             → taken from text_corrected (or text_ocr as fallback)
  label            → taken from overall_sentiment, normalized to lowercase

HOW TO RUN:
  cd ~/Desktop/No_paper_left_unread/IndicSentM
  source venv/bin/activate

  After downloading the Memotion dataset to dataset/raw/memotion/:
  python dataset/memotion_adapter.py

  Custom paths:
  python dataset/memotion_adapter.py \\
      --input  dataset/raw/memotion/labels.csv \\
      --images dataset/raw/memotion/images/ \\
      --output dataset/raw/memes.csv

OUTPUT:
  Writes dataset/raw/memes.csv in IndicSentM format.
  After this, run the full pipeline:
    python dataset/validate_dataset.py
    python dataset/clean_dataset.py
    python dataset/dataset_stats.py
"""

import os
import sys
import argparse
import pandas as pd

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


# ── Memotion column names (as downloaded from Kaggle) ─────────────────────
# If your Kaggle download has slightly different column names,
# change these constants here — the rest of the script adapts automatically.
MEMOTION_IMAGE_COL    = "image_name"       # meme image filename
MEMOTION_TEXT_COL     = "text_corrected"   # preferred: manually corrected text
MEMOTION_TEXT_FALLBACK= "text_ocr"         # fallback: raw OCR text
MEMOTION_LABEL_COL    = "overall_sentiment"# Subtask A sentiment label

# ── Label mapping from Memotion → IndicSentM ──────────────────────────────
# Memotion Subtask A uses: 'positive', 'negative', 'neutral'
# (and sometimes 'very positive', 'very negative' — we map those too)
LABEL_MAP = {
    "very positive": "positive",
    "positive":      "positive",
    "neutral":       "neutral",
    "negative":      "negative",
    "very negative": "negative",
}


def adapt_memotion(input_csv: str, images_dir: str, output_csv: str) -> bool:
    """
    Convert the raw Memotion CSV into IndicSentM format.

    Parameters
    ----------
    input_csv  : str — path to the downloaded Memotion labels CSV
    images_dir : str — path to the folder containing Memotion images
    output_csv : str — where to write the converted IndicSentM CSV

    Returns
    -------
    bool — True if conversion succeeded
    """
    print(f"\n{BOLD}{'═'*58}")
    print(f"  IndicSentM — Memotion Dataset Adapter")
    print(f"{'═'*58}{RESET}")
    print(f"  Input CSV  : {input_csv}")
    print(f"  Images dir : {images_dir}")
    print(f"  Output CSV : {output_csv}")

    # ── Step 1: Check the input file exists ───────────────────────────────
    if not os.path.exists(input_csv):
        print(f"\n  {RED}❌ Input CSV not found: {input_csv}")
        print(f"     Please download the Memotion dataset first.")
        print(f"     See: dataset/HOW_TO_GET_MEMOTION.md{RESET}")
        return False

    # ── Step 2: Load the CSV ──────────────────────────────────────────────
    print(f"\n  {CYAN}Step 1/5: Loading Memotion CSV...{RESET}")
    try:
        df = pd.read_csv(input_csv)
        print(f"  {GREEN}✅ Loaded {len(df)} rows{RESET}")
        print(f"  Columns found: {list(df.columns)}")
    except Exception as e:
        print(f"  {RED}❌ Could not read CSV: {e}{RESET}")
        return False

    # ── Step 3: Identify columns ──────────────────────────────────────────
    print(f"\n  {CYAN}Step 2/5: Identifying columns...{RESET}")

    # Image column
    if MEMOTION_IMAGE_COL not in df.columns:
        # Try common alternative names
        alt_image_cols = ["image_name", "Image_Name", "filename", "file_name", "name"]
        found = next((c for c in alt_image_cols if c in df.columns), None)
        if found:
            print(f"  {YELLOW}⚠️  '{MEMOTION_IMAGE_COL}' not found, using '{found}' instead{RESET}")
            df = df.rename(columns={found: MEMOTION_IMAGE_COL})
        else:
            print(f"  {RED}❌ Cannot find image filename column.")
            print(f"     Expected: '{MEMOTION_IMAGE_COL}'")
            print(f"     Found   : {list(df.columns)}")
            print(f"     Edit MEMOTION_IMAGE_COL in this script to match.{RESET}")
            return False

    # Text column (try text_corrected first, fall back to text_ocr)
    if MEMOTION_TEXT_COL in df.columns:
        text_source = MEMOTION_TEXT_COL
        print(f"  {GREEN}✅ Using text column: '{text_source}' (manually corrected){RESET}")
    elif MEMOTION_TEXT_FALLBACK in df.columns:
        text_source = MEMOTION_TEXT_FALLBACK
        print(f"  {YELLOW}⚠️  '{MEMOTION_TEXT_COL}' not found, using '{text_source}' (raw OCR){RESET}")
    else:
        # Try any column with 'text' in name
        text_cols = [c for c in df.columns if 'text' in c.lower()]
        if text_cols:
            text_source = text_cols[0]
            print(f"  {YELLOW}⚠️  Using first text-like column found: '{text_source}'{RESET}")
        else:
            print(f"  {YELLOW}⚠️  No text column found — text will be empty for all rows{RESET}")
            df["__text_placeholder"] = ""
            text_source = "__text_placeholder"

    # Label column
    if MEMOTION_LABEL_COL not in df.columns:
        alt_label_cols = ["overall_sentiment", "Overall_Sentiment", "sentiment", "label"]
        found = next((c for c in alt_label_cols if c in df.columns), None)
        if found:
            print(f"  {YELLOW}⚠️  '{MEMOTION_LABEL_COL}' not found, using '{found}'{RESET}")
            df = df.rename(columns={found: MEMOTION_LABEL_COL})
        else:
            print(f"  {RED}❌ Cannot find sentiment label column.")
            print(f"     Expected: '{MEMOTION_LABEL_COL}'")
            print(f"     Found   : {list(df.columns)}")
            print(f"     Edit MEMOTION_LABEL_COL in this script to match.{RESET}")
            return False

    print(f"  {GREEN}✅ All required columns identified{RESET}")

    # ── Step 4: Transform to IndicSentM format ────────────────────────────
    print(f"\n  {CYAN}Step 3/5: Converting columns and labels...{RESET}")

    out_df = pd.DataFrame()

    # image_filename: use image_name as-is
    out_df[Config.CSV_COLUMN_IMAGE] = df[MEMOTION_IMAGE_COL].astype(str).str.strip()

    # text: use the best available text column
    out_df[Config.CSV_COLUMN_TEXT]  = df[text_source].fillna("").astype(str).str.strip()

    # label: normalize and apply LABEL_MAP
    raw_labels = df[MEMOTION_LABEL_COL].astype(str).str.strip().str.lower()
    out_df[Config.CSV_COLUMN_LABEL] = raw_labels.map(LABEL_MAP)

    # ── Step 5: Report unmapped labels ───────────────────────────────────
    unmapped = out_df[out_df[Config.CSV_COLUMN_LABEL].isna()]
    if len(unmapped) > 0:
        print(f"  {YELLOW}⚠️  {len(unmapped)} rows have unrecognised labels (will be dropped):{RESET}")
        bad_vals = raw_labels[out_df[Config.CSV_COLUMN_LABEL].isna()].value_counts()
        for lbl, count in bad_vals.items():
            print(f"     '{lbl}': {count} rows")
        print(f"  {YELLOW}   Add them to LABEL_MAP in this script if you want to keep them.{RESET}")
        out_df = out_df.dropna(subset=[Config.CSV_COLUMN_LABEL])

    print(f"\n  {CYAN}Step 4/5: Label distribution after mapping...{RESET}")
    total = len(out_df)
    for lbl in Config.VALID_LABELS:
        n   = (out_df[Config.CSV_COLUMN_LABEL] == lbl).sum()
        pct = (n / total * 100) if total > 0 else 0
        bar = "█" * int(pct / 5)
        emoji = {"positive": "😊", "negative": "😡", "neutral": "😐"}.get(lbl, "")
        print(f"  {emoji} {lbl.capitalize():10s}: {n:5d}  ({pct:.1f}%)  {CYAN}{bar}{RESET}")

    # ── Step 6: Write output CSV ──────────────────────────────────────────
    print(f"\n  {CYAN}Step 5/5: Saving IndicSentM CSV...{RESET}")
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    out_df.to_csv(output_csv, index=False, encoding="utf-8")
    print(f"  {GREEN}✅ Saved {len(out_df)} rows to: {output_csv}{RESET}")

    # ── Images check ──────────────────────────────────────────────────────
    if os.path.isdir(images_dir):
        image_files = set(os.listdir(images_dir))
        in_csv      = set(out_df[Config.CSV_COLUMN_IMAGE].tolist())
        missing     = in_csv - image_files
        if missing:
            print(f"\n  {YELLOW}⚠️  {len(missing)} images in CSV are not in '{images_dir}'")
            print(f"     Sample: {list(missing)[:5]}")
            print(f"     Make sure ALL image files are in the images folder.{RESET}")
        else:
            print(f"  {GREEN}✅ All {len(in_csv)} images found in '{images_dir}'{RESET}")
    else:
        print(f"\n  {YELLOW}⚠️  Images directory not found: {images_dir}")
        print(f"     Place Memotion images there before running validate_dataset.py{RESET}")

    # ── Final summary ──────────────────────────────────────────────────────
    print(f"\n{BOLD}{'═'*58}")
    print(f"  ✅ Conversion complete!")
    print(f"{'═'*58}{RESET}")
    print(f"  {BOLD}Total rows converted : {total}{RESET}")
    print(f"\n  {CYAN}Next steps (run in order):{RESET}")
    print(f"  1.  python dataset/validate_dataset.py")
    print(f"  2.  python dataset/clean_dataset.py")
    print(f"  3.  python dataset/dataset_stats.py --save")
    print()

    return True


# ═══════════════════════════════════════════════════════════════════════════
# COMMAND-LINE ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def parse_args():
    # Default paths assume you extracted Memotion inside dataset/raw/memotion/
    default_input  = os.path.join(Config.DATASET_RAW_DIR, "memotion", "labels.csv")
    default_images = os.path.join(Config.DATASET_RAW_DIR, "memotion", "images")
    default_output = Config.DATASET_CSV_PATH   # dataset/raw/memes.csv

    parser = argparse.ArgumentParser(
        description="Convert Memotion (SemEval-2020 Task 8) CSV → IndicSentM format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dataset/memotion_adapter.py
  python dataset/memotion_adapter.py --input dataset/raw/memotion/labels.csv
  python dataset/memotion_adapter.py \\
      --input  dataset/raw/memotion/labels.csv \\
      --images dataset/raw/memotion/images/ \\
      --output dataset/raw/memes.csv
        """
    )
    parser.add_argument(
        "--input",
        type=str,
        default=default_input,
        help=f"Path to the downloaded Memotion CSV (default: {default_input})"
    )
    parser.add_argument(
        "--images",
        type=str,
        default=default_images,
        help=f"Path to Memotion images folder (default: {default_images})"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=default_output,
        help=f"Output IndicSentM CSV path (default: {default_output})"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    success = adapt_memotion(
        input_csv=args.input,
        images_dir=args.images,
        output_csv=args.output,
    )
    sys.exit(0 if success else 1)

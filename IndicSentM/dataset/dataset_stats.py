"""
dataset_stats.py — Dataset Statistics Report for IndicSentM
============================================================
PURPOSE:
  Generates a human-readable statistics report about your meme dataset.
  This helps you understand your data BEFORE training, which is an important
  step in every real ML project.

WHAT IT REPORTS:
  📊 Total number of samples
  📊 Per-label counts (Positive / Negative / Neutral)
  📊 Label balance (is one class much larger than others?)
  📊 Text statistics (average length, shortest, longest)
  📊 Image file statistics (file sizes, formats)
  📊 Missing images / missing text
  📊 Recommended train/val/test split sizes (70/15/15)
  📊 Warnings if dataset is too small or heavily imbalanced

HOW TO RUN:
  cd ~/Desktop/No_paper_left_unread/IndicSentM
  source venv/bin/activate
  python dataset/dataset_stats.py

  With options:
  python dataset/dataset_stats.py --csv dataset/raw/memes.csv --images dataset/raw/images/
  python dataset/dataset_stats.py --save        (also saves report to outputs/)
"""

import os
import sys
import argparse
import datetime
import pandas as pd
from pathlib import Path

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


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{BOLD}{CYAN}{'─'*55}{RESET}")
    print(f"{BOLD}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'─'*55}{RESET}")


def ascii_bar(value: float, total: float, width: int = 30) -> str:
    """Draw a simple ASCII progress bar. value/total → filled bar."""
    if total == 0:
        return ""
    filled = int((value / total) * width)
    bar    = "█" * filled + "░" * (width - filled)
    return f"{CYAN}{bar}{RESET}"


def generate_stats(csv_path: str, images_dir: str) -> dict:
    """
    Compute statistics from the dataset CSV.

    Parameters
    ----------
    csv_path   : str — path to CSV file (raw or clean)
    images_dir : str — path to images folder

    Returns
    -------
    dict — all computed statistics (can be saved or printed)
    """
    stats = {}

    # ── Load CSV ──────────────────────────────────────────────────────────
    if not os.path.exists(csv_path):
        print(f"\n  {RED}❌ CSV not found: {csv_path}")
        print(f"     Run validate_dataset.py and clean_dataset.py first.{RESET}\n")
        return {}

    df = pd.read_csv(csv_path)
    stats["total"]    = len(df)
    stats["csv_path"] = csv_path

    # ── Label counts ───────────────────────────────────────────────────────
    label_col = Config.CSV_COLUMN_LABEL
    normalized_labels = df[label_col].astype(str).str.strip().str.lower()

    label_counts = {}
    for lbl in Config.VALID_LABELS:
        label_counts[lbl] = int((normalized_labels == lbl).sum())
    stats["label_counts"] = label_counts

    # ── Missing values ─────────────────────────────────────────────────────
    text_col  = Config.CSV_COLUMN_TEXT
    img_col   = Config.CSV_COLUMN_IMAGE

    missing_text = int(df[text_col].isna().sum() +
                       (df[text_col].astype(str).str.strip() == "").sum() +
                       (df[text_col].astype(str).str.strip() == "nan").sum())
    stats["missing_text"] = missing_text

    # ── Text length statistics ─────────────────────────────────────────────
    text_lengths = df[text_col].astype(str).str.strip().str.len()
    text_lengths = text_lengths[text_lengths > 0]   # exclude empty

    if len(text_lengths) > 0:
        stats["text_avg_len"] = round(text_lengths.mean(), 1)
        stats["text_min_len"] = int(text_lengths.min())
        stats["text_max_len"] = int(text_lengths.max())
        # Count how many texts contain non-ASCII (Hindi/Devanagari characters)
        has_hindi = df[text_col].astype(str).apply(
            lambda t: any(ord(c) > 127 for c in t)
        ).sum()
        stats["has_hindi_text"] = int(has_hindi)
    else:
        stats["text_avg_len"]   = 0
        stats["text_min_len"]   = 0
        stats["text_max_len"]   = 0
        stats["has_hindi_text"] = 0

    # ── Image file statistics ──────────────────────────────────────────────
    missing_images = 0
    image_sizes    = []   # file sizes in KB
    ext_counts     = {}   # count of .jpg, .png, etc.

    if os.path.isdir(images_dir):
        for filename in df[img_col].astype(str):
            filepath = os.path.join(images_dir, filename.strip())
            ext      = Path(filename).suffix.lower()
            ext_counts[ext] = ext_counts.get(ext, 0) + 1

            if os.path.exists(filepath):
                size_kb = os.path.getsize(filepath) / 1024
                image_sizes.append(size_kb)
            else:
                missing_images += 1

    stats["missing_images"] = missing_images
    stats["images_dir"]     = images_dir
    stats["ext_counts"]     = ext_counts

    if image_sizes:
        stats["avg_image_kb"] = round(sum(image_sizes) / len(image_sizes), 1)
        stats["min_image_kb"] = round(min(image_sizes), 1)
        stats["max_image_kb"] = round(max(image_sizes), 1)
        stats["total_dataset_mb"] = round(sum(image_sizes) / 1024, 1)
    else:
        stats["avg_image_kb"]     = 0
        stats["min_image_kb"]     = 0
        stats["max_image_kb"]     = 0
        stats["total_dataset_mb"] = 0

    # ── Recommended splits ─────────────────────────────────────────────────
    total = stats["total"]
    stats["recommended_train"] = int(total * Config.TRAIN_SPLIT)
    stats["recommended_val"]   = int(total * Config.VAL_SPLIT)
    stats["recommended_test"]  = total - stats["recommended_train"] - stats["recommended_val"]

    # ── Warnings ───────────────────────────────────────────────────────────
    warnings = []

    if total < 100:
        warnings.append(
            f"Dataset is very small ({total} samples). "
            f"Models typically need 500+ samples per class for meaningful training."
        )

    if total >= 100:
        # Check class imbalance — ratio of largest to smallest class
        counts = list(label_counts.values())
        if max(counts) > 0 and min(counts) > 0:
            imbalance_ratio = max(counts) / min(counts)
            if imbalance_ratio > 3.0:
                warnings.append(
                    f"Class imbalance detected! Largest class is {imbalance_ratio:.1f}x "
                    f"bigger than smallest. Consider collecting more data for underrepresented classes."
                )

    if missing_images > 0:
        warnings.append(
            f"{missing_images} image files are missing from disk. "
            f"Run clean_dataset.py to remove those rows from the CSV."
        )

    if missing_text > total * 0.3:
        warnings.append(
            f"{missing_text} rows ({missing_text/total*100:.0f}%) have no text. "
            f"This is high — make sure OCR was run on your images."
        )

    stats["warnings"] = warnings
    return stats


def print_report(stats: dict):
    """Print the statistics report to the terminal."""

    if not stats:
        return

    total = stats["total"]

    print(f"\n{BOLD}{'═'*55}")
    print(f"  IndicSentM — Dataset Statistics Report")
    print(f"  Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'═'*55}{RESET}")
    print(f"  CSV File : {stats['csv_path']}")
    print(f"  Images   : {stats['images_dir']}")

    # ── Overall Size ───────────────────────────────────────────────────────
    print_section("📊 Dataset Size")
    print(f"  Total samples  : {BOLD}{total}{RESET}")

    # ── Label Distribution ─────────────────────────────────────────────────
    print_section("🏷️  Label Distribution")
    label_counts = stats["label_counts"]
    label_emojis = {"positive": "😊", "negative": "😡", "neutral": "😐"}

    for lbl in Config.VALID_LABELS:
        n   = label_counts.get(lbl, 0)
        pct = (n / total * 100) if total > 0 else 0
        bar = ascii_bar(n, total)
        emoji = label_emojis.get(lbl, "")
        print(f"  {emoji} {lbl.capitalize():10s} : {n:5d}  ({pct:5.1f}%)  {bar}")

    # Imbalance warning
    counts = list(label_counts.values())
    if max(counts) > 0 and min(counts) > 0:
        ratio = max(counts) / max(min(counts), 1)
        if ratio > 2.0:
            print(f"\n  {YELLOW}⚠️  Imbalance ratio: {ratio:.1f}x  "
                  f"(ideal is < 2x for best training){RESET}")
        else:
            print(f"\n  {GREEN}✅ Class balance looks good (ratio: {ratio:.1f}x){RESET}")

    # ── Text Statistics ────────────────────────────────────────────────────
    print_section("📝 Text Statistics")
    print(f"  Missing text        : {stats['missing_text']} rows")
    print(f"  Average text length : {stats['text_avg_len']} characters")
    print(f"  Shortest text       : {stats['text_min_len']} characters")
    print(f"  Longest text        : {stats['text_max_len']} characters")
    print(f"  Contains Hindi/non-ASCII : {stats['has_hindi_text']} memes")

    # ── Image Statistics ───────────────────────────────────────────────────
    print_section("🖼️  Image File Statistics")
    print(f"  Missing images   : {stats['missing_images']} files")
    print(f"  Avg file size    : {stats['avg_image_kb']} KB")
    print(f"  Min file size    : {stats['min_image_kb']} KB")
    print(f"  Max file size    : {stats['max_image_kb']} KB")
    print(f"  Total dataset    : {stats['total_dataset_mb']} MB (images only)")

    if stats["ext_counts"]:
        print(f"  File formats     :")
        for ext, count in sorted(stats["ext_counts"].items()):
            print(f"    {ext:8s} → {count} files")

    # ── Recommended Splits ─────────────────────────────────────────────────
    print_section("✂️  Recommended Train/Val/Test Split")
    print(f"  (Using 70% / 15% / 15% split from config.py)")
    print(f"  Training   : {stats['recommended_train']:5d} samples  "
          f"({Config.TRAIN_SPLIT*100:.0f}%)")
    print(f"  Validation : {stats['recommended_val']:5d} samples  "
          f"({Config.VAL_SPLIT*100:.0f}%)")
    print(f"  Test       : {stats['recommended_test']:5d} samples  "
          f"({Config.TEST_SPLIT*100:.0f}%)")

    if total < 300:
        print(f"\n  {YELLOW}⚠️  With only {total} samples, splits will be very small.")
        print(f"     Aim for at least 300 total (100 per class) before training.{RESET}")

    # ── Warnings ───────────────────────────────────────────────────────────
    if stats["warnings"]:
        print_section("⚠️  Warnings")
        for w in stats["warnings"]:
            print(f"  {YELLOW}• {w}{RESET}")

    # ── Final Status ───────────────────────────────────────────────────────
    print(f"\n{BOLD}{'═'*55}{RESET}")
    if not stats["warnings"] and stats["missing_images"] == 0:
        print(f"  {GREEN}{BOLD}✅ Dataset looks healthy! Ready for training.{RESET}")
    elif stats["missing_images"] > 0:
        print(f"  {RED}❌ Fix missing images before training.{RESET}")
        print(f"  {CYAN}   Run: python dataset/clean_dataset.py{RESET}")
    else:
        print(f"  {YELLOW}⚠️  Review warnings above before training.{RESET}")
    print()


def save_report(stats: dict, output_dir: str):
    """Save the statistics report as a plain text file."""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(output_dir, f"dataset_stats_{timestamp}.txt")

    lines = [
        "IndicSentM — Dataset Statistics Report",
        f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 55,
        f"CSV File : {stats['csv_path']}",
        f"Images   : {stats['images_dir']}",
        "",
        "OVERVIEW",
        f"  Total samples : {stats['total']}",
        "",
        "LABEL DISTRIBUTION",
    ]
    total = stats["total"]
    for lbl in Config.VALID_LABELS:
        n   = stats["label_counts"].get(lbl, 0)
        pct = (n / total * 100) if total > 0 else 0
        lines.append(f"  {lbl.capitalize():10s}: {n:5d}  ({pct:.1f}%)")

    lines += [
        "",
        "TEXT STATISTICS",
        f"  Missing text     : {stats['missing_text']}",
        f"  Avg text length  : {stats['text_avg_len']} chars",
        f"  Contains Hindi   : {stats['has_hindi_text']} memes",
        "",
        "IMAGE STATISTICS",
        f"  Missing images   : {stats['missing_images']}",
        f"  Avg size         : {stats['avg_image_kb']} KB",
        f"  Total (images)   : {stats['total_dataset_mb']} MB",
        "",
        "RECOMMENDED SPLITS (70/15/15)",
        f"  Train      : {stats['recommended_train']}",
        f"  Validation : {stats['recommended_val']}",
        f"  Test       : {stats['recommended_test']}",
    ]

    if stats["warnings"]:
        lines += ["", "WARNINGS"]
        for w in stats["warnings"]:
            lines.append(f"  - {w}")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"  Report saved to: {report_path}")
    return report_path


# ═══════════════════════════════════════════════════════════════════════════
# COMMAND-LINE ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="IndicSentM Dataset Statistics Report",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dataset/dataset_stats.py
  python dataset/dataset_stats.py --csv dataset/processed/memes_clean.csv
  python dataset/dataset_stats.py --save
        """
    )
    parser.add_argument(
        "--csv",
        type=str,
        default=Config.DATASET_CSV_PATH,
        help=f"Path to CSV (default: {Config.DATASET_CSV_PATH})"
    )
    parser.add_argument(
        "--images",
        type=str,
        default=os.path.join(Config.DATASET_RAW_DIR, "images"),
        help="Path to images folder"
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save the report to outputs/ directory"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    stats = generate_stats(csv_path=args.csv, images_dir=args.images)
    if stats:
        print_report(stats)
        if args.save:
            save_report(stats, Config.OUTPUTS_DIR)

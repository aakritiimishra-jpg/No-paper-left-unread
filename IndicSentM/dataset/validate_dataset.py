"""
validate_dataset.py — Dataset Validation Script for IndicSentM
===============================================================
PURPOSE:
  Before training, this script carefully checks your dataset for problems
  and gives you a clear, beginner-friendly report of everything it finds.

WHAT IT CHECKS:
  1. ✅ CSV file exists in the right location
  2. ✅ Required columns are present (image_filename, text, label)
  3. ✅ Each image file listed in the CSV actually exists on disk
  4. ✅ All labels are valid (positive / negative / neutral)
  5. ✅ Rows with missing text values
  6. ✅ Duplicate image filenames in the CSV
  7. ✅ Image files are readable (not corrupted)

HOW TO RUN:
  cd ~/Desktop/No_paper_left_unread/IndicSentM
  source venv/bin/activate
  python dataset/validate_dataset.py

  By default it validates:
    CSV:    dataset/raw/memes.csv
    Images: dataset/raw/images/

  To validate a custom path:
    python dataset/validate_dataset.py --csv dataset/raw/memes.csv --images dataset/raw/images/

WHAT TO DO IF THERE ARE ERRORS:
  Run dataset/clean_dataset.py — it fixes most issues automatically.
  Then re-run this script to confirm everything is clean.
"""

import os
import sys
import argparse
import pandas as pd
from pathlib import Path

# ── Add project root to path so we can import config ─────────────────────
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
from config import Config


# ═══════════════════════════════════════════════════════════════════════════
# ANSI colour codes — make terminal output easy to read
# ═══════════════════════════════════════════════════════════════════════════
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def ok(msg):    print(f"  {GREEN}✅ {msg}{RESET}")
def warn(msg):  print(f"  {YELLOW}⚠️  {msg}{RESET}")
def fail(msg):  print(f"  {RED}❌ {msg}{RESET}")
def info(msg):  print(f"  {CYAN}ℹ️  {msg}{RESET}")
def header(msg):print(f"\n{BOLD}{CYAN}{'─'*55}{RESET}\n{BOLD} {msg}{RESET}")


# ═══════════════════════════════════════════════════════════════════════════
# VALIDATION FUNCTIONS
# Each function performs one specific check and returns (passed, details).
# ═══════════════════════════════════════════════════════════════════════════

def check_csv_exists(csv_path: str) -> tuple:
    """
    Check 1: Does the CSV file exist?

    Returns
    -------
    (bool, pd.DataFrame or None)
        True + loaded DataFrame if file exists and is readable.
        False + None if file is missing or unreadable.
    """
    if not os.path.exists(csv_path):
        fail(f"CSV file NOT found: {csv_path}")
        info(f"Create a file called 'memes.csv' at that location.")
        info(f"See dataset/README_DATASET.md for the required format.")
        return False, None

    try:
        df = pd.read_csv(csv_path)
        ok(f"CSV file found: {csv_path}")
        ok(f"Total rows loaded: {len(df)}")
        return True, df
    except Exception as e:
        fail(f"CSV file exists but could not be read: {e}")
        return False, None


def check_required_columns(df: pd.DataFrame) -> bool:
    """
    Check 2: Do the required columns exist in the CSV?

    Required: image_filename, text, label (as defined in Config).
    """
    required = [
        Config.CSV_COLUMN_IMAGE,
        Config.CSV_COLUMN_TEXT,
        Config.CSV_COLUMN_LABEL,
    ]
    found_cols   = list(df.columns)
    missing_cols = [c for c in required if c not in found_cols]

    if missing_cols:
        fail(f"Missing required columns: {missing_cols}")
        info(f"Your CSV has these columns: {found_cols}")
        info(f"Required columns: {required}")
        info(f"Rename your columns in the CSV to match, OR change CSV_COLUMN_* in config.py")
        return False

    ok(f"All required columns found: {required}")
    return True


def check_labels(df: pd.DataFrame) -> tuple:
    """
    Check 3: Are all labels valid?

    Valid labels: 'positive', 'negative', 'neutral' (lowercase).
    Case-insensitive — 'Positive' and 'POSITIVE' are treated as 'positive'.

    Returns
    -------
    (bool, list of int) — passed, list of row indices with bad labels
    """
    label_col = Config.CSV_COLUMN_LABEL
    # Normalize to lowercase for comparison
    normalized = df[label_col].astype(str).str.strip().str.lower()
    invalid_mask = ~normalized.isin(Config.VALID_LABELS)
    invalid_rows = df[invalid_mask]

    if len(invalid_rows) == 0:
        ok(f"All {len(df)} labels are valid.")
        # Print label distribution
        counts = normalized.value_counts()
        for lbl in Config.VALID_LABELS:
            n = counts.get(lbl, 0)
            pct = n / len(df) * 100 if len(df) > 0 else 0
            info(f"  {lbl.capitalize():10s} → {n:4d} samples ({pct:.1f}%)")
        return True, []
    else:
        fail(f"{len(invalid_rows)} rows have INVALID labels:")
        # Show up to 10 examples
        for _, row in invalid_rows.head(10).iterrows():
            fail(f"  Row {_}: label='{row[label_col]}'  image='{row.get(Config.CSV_COLUMN_IMAGE, '?')}'")
        info(f"Valid labels are: {Config.VALID_LABELS}")
        info(f"Labels are case-insensitive — 'Positive' will be accepted.")
        return False, invalid_rows.index.tolist()


def check_missing_text(df: pd.DataFrame) -> tuple:
    """
    Check 4: Which rows have missing or empty meme text?

    Missing text is NOT a fatal error — some memes are image-only.
    We report them as warnings, not failures.

    Returns
    -------
    (bool, list of int) — always True (warnings only), list of row indices
    """
    text_col = Config.CSV_COLUMN_TEXT
    # A cell is "missing" if it is NaN, or just whitespace
    missing_mask = df[text_col].isna() | (df[text_col].astype(str).str.strip() == "")
    missing_rows = df[missing_mask]

    if len(missing_rows) == 0:
        ok("All rows have meme text.")
        return True, []
    else:
        warn(f"{len(missing_rows)} rows have missing/empty meme text.")
        warn("These rows will use a zero-vector for text features (safe).")
        for idx in missing_rows.index[:5]:  # show up to 5
            img = df.loc[idx, Config.CSV_COLUMN_IMAGE]
            warn(f"  Row {idx}: image='{img}'  text=(empty)")
        if len(missing_rows) > 5:
            warn(f"  ... and {len(missing_rows) - 5} more.")
        return True, missing_rows.index.tolist()   # warning, not error


def check_duplicate_filenames(df: pd.DataFrame) -> tuple:
    """
    Check 5: Are there duplicate image filenames in the CSV?

    Each meme image should appear only once.
    Duplicates may cause the model to overfit on those specific memes.

    Returns
    -------
    (bool, list of str) — passed, list of duplicate filenames
    """
    img_col = Config.CSV_COLUMN_IMAGE
    duplicated = df[df.duplicated(subset=[img_col], keep=False)]

    if len(duplicated) == 0:
        ok("No duplicate image filenames found.")
        return True, []
    else:
        dup_names = df[img_col][df.duplicated(subset=[img_col])].tolist()
        fail(f"{len(dup_names)} duplicate image filenames found:")
        for name in dup_names[:10]:
            fail(f"  '{name}'")
        if len(dup_names) > 10:
            fail(f"  ... and {len(dup_names) - 10} more.")
        info("Run clean_dataset.py to remove duplicates automatically.")
        return False, dup_names


def check_image_files(df: pd.DataFrame, images_dir: str) -> tuple:
    """
    Check 6: Does each image listed in the CSV actually exist on disk?

    Also checks:
    - File has an allowed extension (.jpg, .jpeg, .png, .webp)
    - File is not corrupted (can be opened as a PIL Image)

    Returns
    -------
    (bool, list of str) — passed, list of missing image filenames
    """
    from PIL import Image as PILImage

    img_col  = Config.CSV_COLUMN_IMAGE
    missing  = []
    bad_ext  = []
    corrupt  = []
    ok_count = 0

    total = len(df)
    print(f"\n  Checking {total} image files in: {images_dir}")

    for idx, row in df.iterrows():
        filename = str(row[img_col]).strip()
        filepath = os.path.join(images_dir, filename)

        # ── Check extension ────────────────────────────────────────────────
        ext = Path(filename).suffix.lower()
        if ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
            bad_ext.append(filename)
            continue

        # ── Check existence ────────────────────────────────────────────────
        if not os.path.exists(filepath):
            missing.append(filename)
            continue

        # ── Check readability (not corrupted) ─────────────────────────────
        try:
            with PILImage.open(filepath) as img:
                img.verify()   # checks file integrity without loading full pixels
            ok_count += 1
        except Exception:
            corrupt.append(filename)

    # ── Report results ─────────────────────────────────────────────────────
    all_passed = True

    if ok_count > 0:
        ok(f"{ok_count} image files are valid and readable.")

    if bad_ext:
        fail(f"{len(bad_ext)} files have unsupported extensions:")
        for f in bad_ext[:5]:
            fail(f"  '{f}'")
        info(f"Allowed extensions: {Config.ALLOWED_IMAGE_EXTENSIONS}")
        all_passed = False

    if missing:
        fail(f"{len(missing)} images listed in CSV are MISSING from disk:")
        for f in missing[:10]:
            fail(f"  '{f}'  → expected at: {os.path.join(images_dir, f)}")
        if len(missing) > 10:
            fail(f"  ... and {len(missing) - 10} more.")
        info(f"Make sure all images are placed in: {images_dir}")
        all_passed = False

    if corrupt:
        fail(f"{len(corrupt)} image files appear to be CORRUPTED:")
        for f in corrupt[:5]:
            fail(f"  '{f}'")
        all_passed = False

    if not missing and not corrupt and not bad_ext:
        pass   # already printed ok above
    elif not all_passed:
        info("Run clean_dataset.py to remove rows with missing images from your CSV.")

    return all_passed, missing


# ═══════════════════════════════════════════════════════════════════════════
# MAIN VALIDATION RUNNER
# ═══════════════════════════════════════════════════════════════════════════

def validate(csv_path: str, images_dir: str) -> bool:
    """
    Run all validation checks in sequence. Print a final summary.

    Parameters
    ----------
    csv_path   : str — full path to the CSV file
    images_dir : str — full path to the images folder

    Returns
    -------
    bool — True if ALL checks passed, False if any check failed.
    """
    print(f"\n{BOLD}{'═'*55}")
    print(f"  IndicSentM — Dataset Validation Report")
    print(f"{'═'*55}{RESET}")
    print(f"  CSV    : {csv_path}")
    print(f"  Images : {images_dir}")

    results = {}

    # ── Check 1: CSV exists ────────────────────────────────────────────────
    header("Check 1 — CSV File")
    csv_ok, df = check_csv_exists(csv_path)
    results["csv_exists"] = csv_ok
    if not csv_ok:
        _print_final_summary(results)
        return False   # Can't run further checks without CSV

    # ── Check 2: Required columns ──────────────────────────────────────────
    header("Check 2 — Required Columns")
    results["columns_ok"] = check_required_columns(df)
    if not results["columns_ok"]:
        _print_final_summary(results)
        return False   # Column errors block everything else

    # ── Check 3: Valid labels ──────────────────────────────────────────────
    header("Check 3 — Label Values")
    results["labels_ok"], _ = check_labels(df)

    # ── Check 4: Missing text ──────────────────────────────────────────────
    header("Check 4 — Missing Text")
    results["text_ok"], _ = check_missing_text(df)

    # ── Check 5: Duplicate filenames ───────────────────────────────────────
    header("Check 5 — Duplicate Image Filenames")
    results["no_duplicates"], _ = check_duplicate_filenames(df)

    # ── Check 6: Image files exist ─────────────────────────────────────────
    header("Check 6 — Image Files on Disk")
    results["images_ok"], _ = check_image_files(df, images_dir)

    # ── Final Summary ──────────────────────────────────────────────────────
    _print_final_summary(results)

    all_passed = all(results.values())
    return all_passed


def _print_final_summary(results: dict):
    """Print the final pass/fail summary table."""
    check_names = {
        "csv_exists":    "CSV file exists",
        "columns_ok":    "Required columns present",
        "labels_ok":     "All labels valid",
        "text_ok":       "No missing text (warnings OK)",
        "no_duplicates": "No duplicate filenames",
        "images_ok":     "All image files found",
    }

    print(f"\n{BOLD}{'═'*55}")
    print(f"  FINAL SUMMARY")
    print(f"{'═'*55}{RESET}")

    all_passed = True
    for key, name in check_names.items():
        if key not in results:
            continue
        status = results[key]
        icon   = f"{GREEN}✅{RESET}" if status else f"{RED}❌{RESET}"
        print(f"  {icon}  {name}")
        if not status:
            all_passed = False

    print()
    if all_passed:
        print(f"  {GREEN}{BOLD}🎉 All checks passed! Your dataset is ready.{RESET}")
        print(f"  {GREEN}Next step: run  python dataset/clean_dataset.py{RESET}")
    else:
        print(f"  {RED}{BOLD}⚠️  Some checks failed. Fix the issues above first.{RESET}")
        print(f"  {YELLOW}Tip: run  python dataset/clean_dataset.py  to auto-fix most issues.{RESET}")
    print()


# ═══════════════════════════════════════════════════════════════════════════
# COMMAND-LINE ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="IndicSentM Dataset Validation Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dataset/validate_dataset.py
  python dataset/validate_dataset.py --csv dataset/raw/memes.csv --images dataset/raw/images/
        """
    )
    parser.add_argument(
        "--csv",
        type=str,
        default=Config.DATASET_CSV_PATH,
        help=f"Path to the CSV file (default: {Config.DATASET_CSV_PATH})"
    )
    parser.add_argument(
        "--images",
        type=str,
        default=os.path.join(Config.DATASET_RAW_DIR, "images"),
        help=f"Path to the images folder (default: dataset/raw/images/)"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    success = validate(
        csv_path=args.csv,
        images_dir=args.images,
    )
    # Exit with code 0 if passed, 1 if failed
    # (useful for running in CI/CD pipelines)
    sys.exit(0 if success else 1)

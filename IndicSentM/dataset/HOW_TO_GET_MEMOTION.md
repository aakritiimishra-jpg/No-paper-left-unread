# 📥 How to Download the Memotion Dataset (SemEval-2020 Task 8)

> This guide tells you **exactly** where to click, what to download, and where to put the files.
> No code needed for this step — it is a manual download.

---

## 🤔 What is the Memotion Dataset?

**Memotion Analysis** is a dataset created for SemEval-2020 Task 8 (an international NLP competition).

| Property | Detail |
|----------|--------|
| Total memes | ~6,992 images |
| Languages | Mostly English (some multilingual) |
| Sentiment labels | `positive`, `negative`, `neutral` |
| Text | OCR-extracted meme text (`text_corrected` column) |
| Images | Real internet memes (JPG/PNG) |
| License | Academic / research use |

This is an **ideal starting dataset** for IndicSentM because:
- It is freely available, peer-reviewed, and well-labelled
- It already has OCR text, so you can compare against your own OCR extraction
- It is the benchmark dataset for the exact task we are solving

> ⚠️ **Limitation:** Memotion is mostly English. For Hindi/Hinglish support,
> we will supplement it in a later phase with Hindi memes. For now, it lets
> you train a working multimodal model end-to-end.

---

## 📋 Step-by-Step Download Instructions

### Step 1 — Create a free Kaggle account (if you don't have one)

1. Open your browser and go to: **https://www.kaggle.com**
2. Click **Register** → Sign up with Google or email
3. Verify your email

---

### Step 2 — Download the dataset

1. Go to this URL: **https://www.kaggle.com/datasets/williamscott701/memotion-dataset-7k**
2. Click the **Download** button (top right, looks like ⬇)
3. If asked to accept terms, click **Accept**
4. A file called **`memotion-dataset-7k.zip`** will download (~500 MB)

> 💡 Alternatively, search "Memotion Dataset 7k" on kaggle.com

---

### Step 3 — Extract the zip file

Open Terminal and run:

```bash
# Go to your dataset folder
cd ~/Desktop/No_paper_left_unread/IndicSentM/dataset/raw

# Create a folder for Memotion
mkdir -p memotion

# Extract the zip (adjust the path to where it downloaded)
unzip ~/Downloads/memotion-dataset-7k.zip -d memotion/
```

Or simply double-click the zip file in Finder, then drag the extracted folder to `dataset/raw/memotion/`.

---

### Step 4 — Check the extracted structure

After extraction, your folder should look like this:

```
dataset/raw/memotion/
├── labels.csv           ← The annotation file (may be named differently)
├── images/              ← Folder with ~7000 meme images
│   ├── image_1.jpg
│   ├── image_2.jpg
│   └── ...
└── (possibly other files — ignore them)
```

> ⚠️ The exact filename of the CSV may vary. It could be:
> - `labels.csv`
> - `memotion_dataset_7k.csv`
> - `train.csv`
>
> Check what's inside your extracted folder and pass the correct filename with `--input`.

---

### Step 5 — Run the adapter script

Now convert the Memotion CSV → IndicSentM format:

```bash
cd ~/Desktop/No_paper_left_unread/IndicSentM
source venv/bin/activate

# If your CSV is named labels.csv (most common):
python dataset/memotion_adapter.py

# If your CSV has a different name, specify it:
python dataset/memotion_adapter.py --input dataset/raw/memotion/YOUR_CSV_NAME.csv
```

This writes `dataset/raw/memes.csv` in the format IndicSentM expects.

---

### Step 6 — Run the full data pipeline

```bash
# Check for errors
python dataset/validate_dataset.py

# Fix errors and create clean CSV
python dataset/clean_dataset.py

# View statistics
python dataset/dataset_stats.py --save
```

---

## 📂 Final Expected Folder Layout

After all steps, your dataset folder should look like:

```
dataset/
├── raw/
│   ├── memes.csv              ← Created by memotion_adapter.py ✅
│   ├── memotion/
│   │   ├── labels.csv         ← Original downloaded CSV
│   │   └── images/            ← Original meme images
│   └── images/                ← Symlink or copy (see note below)
│
└── processed/
    └── memes_clean.csv        ← Created by clean_dataset.py ✅
```

> 📌 **Note about image paths:**
> The validate/clean scripts expect images in `dataset/raw/images/`.
> The easiest approach is to run the adapter with the full Memotion images path:
>
> ```bash
> python dataset/memotion_adapter.py \
>     --input  dataset/raw/memotion/labels.csv \
>     --images dataset/raw/memotion/images/
>
> python dataset/validate_dataset.py \
>     --images dataset/raw/memotion/images/
>
> python dataset/clean_dataset.py \
>     --images dataset/raw/memotion/images/
> ```

---

## 🔢 Expected Dataset Statistics

After conversion and cleaning, you should see approximately:

| Label | Count | Percentage |
|-------|-------|------------|
| Positive | ~3,500 | ~50% |
| Negative | ~1,800 | ~26% |
| Neutral  | ~1,700 | ~24% |

> These are approximate — actual numbers depend on the version you download.

---

## ❓ Frequently Asked Questions

**Q: Do I need to pay for Kaggle?**
A: No. The Memotion dataset is free. You only need a free Kaggle account.

**Q: Why is it 500 MB?**
A: The zip contains ~7,000 actual meme images. That's normal.

**Q: Can I use the OCR text from Memotion instead of running EasyOCR?**
A: Yes! Memotion includes `text_corrected` — manually verified text. The adapter copies it into the `text` column. This is actually *better* than running OCR yourself for the English memes. For future Hindi memes you add, you would run EasyOCR.

**Q: What if my CSV has different column names?**
A: Open `dataset/memotion_adapter.py` and change the constants at the top:
```python
MEMOTION_IMAGE_COL    = "image_name"       # ← change this
MEMOTION_TEXT_COL     = "text_corrected"   # ← change this
MEMOTION_LABEL_COL    = "overall_sentiment"# ← change this
```

**Q: What about the other Memotion subtasks (humor, sarcasm, offensive)?**
A: We only use **Subtask A** (overall sentiment). The other columns are ignored automatically.

---

## 📞 If Something Goes Wrong

Run with the `--help` flag to see all options:

```bash
python dataset/memotion_adapter.py --help
```

Or tell me exactly what error you see and I'll fix it!

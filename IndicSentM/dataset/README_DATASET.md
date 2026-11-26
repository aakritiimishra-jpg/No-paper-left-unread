# 📁 Dataset Folder — IndicSentM

This folder stores your meme dataset. Read this file carefully before adding data.

---

## 📂 Folder Structure

```
dataset/
│
├── raw/
│   ├── memes.csv          ← YOUR MAIN CSV FILE (you create this)
│   └── images/            ← YOUR MEME IMAGES GO HERE (you add these)
│       ├── meme001.jpg
│       ├── meme002.png
│       └── ...
│
└── processed/
    ├── memes_clean.csv    ← Created automatically by clean_dataset.py
    ├── train.csv          ← Created automatically during training prep
    ├── val.csv            ← Created automatically during training prep
    └── test.csv           ← Created automatically during training prep
```

---

## 📋 CSV File Format

Your CSV file must be named **`memes.csv`** and placed at `dataset/raw/memes.csv`.

### Required columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `image_filename` | string | Name of the image file (not full path) | `meme001.jpg` |
| `text` | string | The text written on the meme (can be empty) | `जब exam नहीं पढ़ा but still confident 😂` |
| `label` | string | Sentiment label — must be **exactly** one of the three below | `positive` |

### Valid labels:

| Label | Meaning | Example meme |
|-------|---------|--------------|
| `positive` | Happy, funny, motivational | "Monday motivation" with a smiling meme |
| `negative` | Sad, angry, critical | "Life is unfair" with a crying meme |
| `neutral` | Factual, neither positive nor negative | A news meme with no emotional tone |

> ⚠️ **Labels must be lowercase.** The cleaning script converts them automatically,
> but it's good practice to write them lowercase from the start.

---

## 📄 Example `memes.csv`

```csv
image_filename,text,label
meme001.jpg,जब exam नहीं पढ़ा but still confident 😂,positive
meme002.png,Life is so hard right now. Everything is falling apart.,negative
meme003.jpg,Monday morning mood,neutral
meme004.jpg,Bhai ye kya ho raha hai 😭,negative
meme005.png,Success after 10 failed attempts ✊,positive
meme006.jpg,,neutral
```

> Notice row 6 has **empty text** — that's okay! Some memes are purely visual.
> The model will use a zero-vector for text in those cases.

---

## 🖼️ Image Files

- Place all your meme images in `dataset/raw/images/`
- Supported formats: `.jpg`, `.jpeg`, `.png`, `.webp`
- The filename in the CSV **must exactly match** the filename in the folder
  - ✅ `meme001.jpg` in CSV → `dataset/raw/images/meme001.jpg` exists
  - ❌ `Meme001.JPG` in CSV → ❌ (case matters on Mac!)

---

## 🔄 Workflow: From Raw Data to Ready-to-Train

```
Your raw data
     │
     ▼
1. Place images → dataset/raw/images/
2. Create CSV  → dataset/raw/memes.csv
     │
     ▼
3. python dataset/validate_dataset.py    ← Check for errors
     │
     ▼
4. python dataset/clean_dataset.py       ← Fix errors automatically
     │
     ▼
5. python dataset/dataset_stats.py       ← See statistics
     │
     ▼
6. python dataset/validate_dataset.py --csv dataset/processed/memes_clean.csv
                                          ← Validate the clean version too
     │
     ▼
   Ready for Phase 3 (Training)!
```

---

## ❓ Where Do I Get Meme Data?

You have NOT yet decided on a dataset source. Here are options to discuss:

| Option | Description | Pros | Cons |
|--------|-------------|------|------|
| **Collect manually** | Download memes from social media, label them yourself | Full control, no license issues | Time-consuming |
| **SemEval-2020 Task 8** | Academic meme sentiment dataset (English) | Peer-reviewed, well-labeled | Mostly English, not Hindi |
| **MemoSent** | Hindi meme sentiment dataset | Hindi/Hinglish support | Smaller size |
| **Custom scraping** | Scrape from Reddit, Twitter, etc. | Large volume | Requires cleanup & labeling |

> 🛑 **I will not download any dataset without your explicit approval.**
> Ask me to help you with whichever option you choose in a future session.

---

## 🔢 How Many Memes Do You Need?

| Total samples | Expected performance |
|---------------|---------------------|
| < 100 | Very poor — model will not learn meaningfully |
| 100–500 | Weak — only suitable for basic testing |
| 500–1,000 | Moderate — good enough to demonstrate the pipeline |
| 1,000–5,000 | Good — expect reasonable results |
| 5,000+ | Strong — publication-quality results possible |

**Recommended minimum: 300 memes (100 per class)**

---

## 🧪 Testing the Scripts Without Real Data

The scripts have a built-in test mode. Run:

```bash
# From IndicSentM/ folder with venv activated:
python dataset/validate_dataset.py --help
python dataset/clean_dataset.py --help
python dataset/dataset_stats.py --help
```

The test script creates a temporary sample dataset and validates it:
```bash
python dataset/test_dataset_pipeline.py
```

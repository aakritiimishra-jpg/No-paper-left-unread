# IndicSentM: Multimodal Sentiment Analysis for Indian-Language Memes

> **For B.Tech CSE students and beginners in AI/ML**
> This README explains everything step by step — no prior research experience needed!

---

## 🤔 What is this project?

A **meme** is an image with text on it, often funny or satirical.
Memes in India use **Hindi**, **English**, and **Hinglish** (a mix of Hindi + English).

**Sentiment analysis** means: figuring out if something is **positive 😊**, **negative 😡**, or **neutral 😐**.

**Multimodal** means: using **more than one type of information** (here: image + text) together.

So **IndicSentM** is a system that:
1. Takes a meme image as input
2. Reads the text written on the meme (using OCR)
3. Looks at the visual content of the image
4. Combines both to predict: Is this meme positive, negative, or neutral?

---

## 🧠 Why is this hard?

- Memes are sarcastic — the image may say one thing, the text another.
- Hindi and Hinglish text is mixed with English. Regular models struggle with this.
- Text in memes is often stylized (bold, fancy fonts) — OCR has to handle that.
- You can't just look at text alone OR image alone — you need BOTH together.

---

## 🏗️ Project Architecture (How it works)

```
Meme Image
     │
     ├──► OCR (EasyOCR)  ──► Text ──► XLM-RoBERTa (Text Encoder)  ──┐
     │                                                                 │
     └──► ResNet-18 (Image Encoder)  ──────────────────────────────────┤
                                                                       │
                                               Fusion Layer (concatenation)
                                                                       │
                                               Classifier (Positive / Negative / Neutral)
```

### Key Technologies:
| Component | Technology | Why? |
|-----------|-----------|------|
| Text Encoding | XLM-RoBERTa | Pre-trained on 100 languages including Hindi |
| Image Encoding | ResNet-18 | Lightweight CNN great for feature extraction |
| OCR | EasyOCR | Supports Hindi and English text in images |
| UI | Streamlit | Simple Python-based web UI |
| Training | PyTorch | Flexible deep learning framework |
| Evaluation | Scikit-learn | Standard ML metrics (F1, accuracy) |

---

## 📁 Project Structure

```
IndicSentM/
│
├── README.md               ← You are here! Project overview.
├── requirements.txt        ← All Python packages needed.
├── .gitignore              ← Files Git should NOT track.
├── config.py               ← 🔧 All settings in one place (paths, model names, labels).
│
├── app/
│   └── streamlit_app.py    ← 🖥️ The web UI you can run in your browser.
│
├── src/                    ← All the actual ML/AI code lives here.
│   ├── __init__.py
│   ├── ocr_extractor.py    ← Reads text from meme images.
│   ├── text_encoder.py     ← Converts text to numbers using XLM-RoBERTa.
│   ├── image_encoder.py    ← Converts image to numbers using ResNet-18.
│   ├── fusion_model.py     ← Combines text + image features.
│   └── predictor.py        ← Runs inference (prediction) on a single meme.
│
├── dataset/
│   ├── raw/                ← Put your original meme images here.
│   └── processed/          ← Cleaned/prepared data goes here.
│
├── checkpoints/            ← Saved model weights after training.
├── outputs/
│   ├── predictions/        ← Prediction results saved here.
│   └── plots/              ← Graphs (confusion matrix, loss curves).
│
└── docs/
    └── architecture.md     ← Detailed technical explanation.
```

---

## 🚀 How to Run

### Step 1: Create a virtual environment (do this once)
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 2: Install all required packages
```bash
pip install -r requirements.txt
```

### Step 3: Run the Streamlit app
```bash
streamlit run app/streamlit_app.py
```

The app will open automatically at `http://localhost:8501` in your browser.

---

## 📋 What's NOT done yet (Future Steps)

| Step | Status |
|------|--------|
| Project Setup & UI | ✅ Done |
| OCR Extraction | ✅ Skeleton ready |
| Text Encoder | ✅ Skeleton ready |
| Image Encoder | ✅ Skeleton ready |
| Fusion Model | ✅ Skeleton ready |
| Dataset Collection | ⏳ Pending — need to decide on dataset |
| Model Training | ⏳ Pending |
| Evaluation | ⏳ Pending |
| Deployment | ⏳ Pending |

---

## 👩‍💻 Author

- **Student:** B.Tech CSE (AI Specialization), 3rd Year
- **Project Title:** IndicSentM — Multimodal Sentiment Analysis for Indian-Language Memes
- **Languages Supported:** Hindi, English, Hinglish

---

## 📝 Important Notes

> ⚠️ **This model is NOT trained yet.** The current app shows the UI and pipeline structure only.
> Training requires a labeled meme dataset, which will be collected in the next phase.

---

## 🙏 Acknowledgements

- [XLM-RoBERTa](https://huggingface.co/xlm-roberta-base) — Facebook AI Research
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) — JaidedAI
- [ResNet](https://arxiv.org/abs/1512.03385) — He et al., 2015
- [Streamlit](https://streamlit.io/) — Streamlit Inc.

"""
streamlit_app.py — IndicSentM Web User Interface
=================================================
PURPOSE:
  This is the main file you run to launch the web app.
  It creates an interactive browser-based UI where you can:
    1. Upload a meme image
    2. See the extracted text (via OCR)
    3. See the sentiment prediction (once model is trained)

HOW TO RUN:
  From the IndicSentM/ folder:
    streamlit run app/streamlit_app.py

WHAT IS STREAMLIT?
  Streamlit is a Python library that turns your Python script into
  a web app. No HTML/CSS/JavaScript needed!
  Every time you interact with a widget, the script re-runs top to bottom.

CURRENT STATUS:
  ✅ UI is fully functional
  ✅ Image upload works
  ✅ OCR text extraction works (once easyocr is installed)
  ⚠️ Sentiment prediction shows DEMO output (model not trained yet)
"""

import sys
import os

# ── Path Setup ────────────────────────────────────────────────────────────
# We need to tell Python where to find our config.py and src/ modules.
# os.path.abspath(__file__) → full path to streamlit_app.py
# Going up two levels (app/ → IndicSentM/) gives us the project root.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# ── Standard library imports ──────────────────────────────────────────────
import streamlit as st
from PIL import Image

# ── Our project config ────────────────────────────────────────────────────
from config import Config

# ════════════════════════════════════════════════════════════════════════════
# PAGE CONFIGURATION
# This MUST be the first Streamlit command called.
# ════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="IndicSentM — Meme Sentiment Analyzer",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ════════════════════════════════════════════════════════════════════════════
# CUSTOM CSS — Makes the app look more professional
# ════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    .main-title {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FF6B35, #F7C59F, #22577A);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 10px 0;
    }
    .subtitle {
        text-align: center;
        color: #888;
        font-size: 1rem;
        margin-bottom: 30px;
    }
    .result-positive {
        background: linear-gradient(135deg, #d4edda, #a8d5b5);
        border-left: 5px solid #28a745;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .result-negative {
        background: linear-gradient(135deg, #f8d7da, #f5a0a8);
        border-left: 5px solid #dc3545;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .result-neutral {
        background: linear-gradient(135deg, #fff3cd, #fde98a);
        border-left: 5px solid #ffc107;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .info-box {
        background-color: #f0f4ff;
        border: 1px solid #c0cff7;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# Defined BEFORE the UI layout so Python knows about them when the app runs.
# ════════════════════════════════════════════════════════════════════════════

@st.cache_resource(show_spinner="Loading OCR engine (first run may take a moment)...")
def load_ocr():
    """
    Load the EasyOCR extractor ONCE and cache it.

    @st.cache_resource: Streamlit stores the return value in memory.
    Every time a user uploads a new image, the cached OCR engine is reused
    instead of being reloaded (which takes ~5 seconds).
    """
    try:
        from src.ocr_extractor import OCRExtractor
        return OCRExtractor()
    except Exception as e:
        return None


@st.cache_resource(show_spinner="Loading image encoder...")
def load_image_encoder():
    """
    Load the ResNet-18 image encoder ONCE and cache it.
    """
    try:
        from src.image_encoder import ImageEncoder
        return ImageEncoder()
    except Exception as e:
        return None


@st.cache_resource(show_spinner="Loading fusion model...")
def load_fusion_model():
    """
    Load the (untrained) fusion classifier ONCE and cache it.
    """
    try:
        from src.fusion_model import IndicSentMFusionModel
        model = IndicSentMFusionModel()
        model.eval()
        return model
    except Exception as e:
        return None


def run_ocr(image: Image.Image) -> str:
    """
    Run OCR on a PIL image. Returns extracted text or empty string.

    Parameters
    ----------
    image : PIL.Image
        The meme image uploaded by the user.

    Returns
    -------
    str
        All text found in the image, joined into one string.
    """
    ocr = load_ocr()

    if ocr is None:
        st.markdown(
            '<div class="info-box">⚠️ <b>OCR engine could not be loaded.</b><br>'
            'Make sure <code>easyocr</code> is installed: '
            '<code>pip install easyocr</code></div>',
            unsafe_allow_html=True
        )
        return ""

    if not ocr._initialized:
        st.markdown(
            '<div class="info-box">ℹ️ <b>EasyOCR not installed.</b><br>'
            'Install it with: <code>pip install easyocr</code><br>'
            'Restart the app after installing.</div>',
            unsafe_allow_html=True
        )
        return ""

    return ocr.extract(image)


def run_prediction(image: Image.Image, text: str) -> dict:
    """
    Run multimodal sentiment prediction on a meme.

    Parameters
    ----------
    image : PIL.Image — the meme image
    text  : str       — OCR-extracted text from the meme

    Returns
    -------
    dict with keys:
        label          : str   — "Positive", "Negative", or "Neutral"
        probabilities  : dict  — {label: probability}
        model_trained  : bool  — always False at this stage
        warning        : str   — message explaining demo status
    """
    import torch

    image_encoder = load_image_encoder()
    fusion_model  = load_fusion_model()

    # Fallback if any component fails to load
    if image_encoder is None or fusion_model is None:
        return {
            "label":         "Neutral",
            "probabilities": {"Positive": 0.33, "Negative": 0.33, "Neutral": 0.34},
            "model_trained": False,
            "warning":       "Some model components failed to load. Showing placeholder."
        }

    try:
        # ── Image Features ─────────────────────────────────────────────────
        image_features = image_encoder.encode(image)   # shape: (512,)

        # ── Text Features ──────────────────────────────────────────────────
        # Try to load XLM-RoBERTa. If it fails (not installed, no internet),
        # gracefully fall back to a zero vector.
        text_features = torch.zeros(Config.TEXT_FEATURE_DIM)   # (768,) zeros
        try:
            from src.text_encoder import TextEncoder
            text_enc = TextEncoder()
            if text_enc._initialized and text.strip():
                text_features = text_enc.encode(text)
        except Exception:
            pass   # Zero vector fallback — harmless for demo mode

        # ── Fusion Model Prediction ────────────────────────────────────────
        result = fusion_model.predict(text_features, image_features)

        # Format probabilities into a readable dict
        probs_dict = {
            Config.LABELS[i]: round(result["probabilities"][i], 4)
            for i in range(Config.NUM_CLASSES)
        }

        return {
            "label":         result["label"],
            "probabilities": probs_dict,
            "model_trained": False,
            "warning":       (
                "⚠️ Model not trained yet. These numbers are random outputs "
                "from an untrained neural network — NOT real sentiment predictions."
            )
        }

    except Exception as e:
        return {
            "label":         "Neutral",
            "probabilities": {"Positive": 0.33, "Negative": 0.33, "Neutral": 0.34},
            "model_trained": False,
            "warning":       f"Prediction error: {e}"
        }


# ════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Project Information Panel
# ════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🎭 IndicSentM")
    st.markdown("**Multimodal Sentiment Analysis**  \nfor Indian-Language Memes")

    st.divider()

    st.markdown("### 🏷️ Supported Languages")
    st.markdown("- 🇮🇳 Hindi (हिन्दी)")
    st.markdown("- 🇬🇧 English")
    st.markdown("- 🤝 Hinglish (mixed)")

    st.divider()

    st.markdown("### 🧠 Models Used")
    st.markdown(f"**Text:** `{Config.TEXT_MODEL_NAME}`")
    st.markdown(f"**Image:** `{Config.IMAGE_MODEL_NAME}`")
    st.markdown("**OCR:** EasyOCR")

    st.divider()

    st.markdown("### ⚠️ Project Status")
    st.warning(
        "**Phase 1 — Setup complete.**\n\n"
        "Model is NOT trained yet.\n"
        "Sentiment results are placeholders only.",
        icon="⚠️"
    )

    st.divider()

    st.markdown("### 👩‍💻 About")
    st.markdown(
        "B.Tech CSE (AI Specialization), 3rd Year\n\n"
        f"Version: `{Config.VERSION}`"
    )


# ════════════════════════════════════════════════════════════════════════════
# MAIN PAGE CONTENT
# ════════════════════════════════════════════════════════════════════════════

# ── Header ────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">🎭 IndicSentM</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Multimodal Sentiment Analysis for Indian-Language Memes'
    ' &nbsp;•&nbsp; Hindi &nbsp;•&nbsp; English &nbsp;•&nbsp; Hinglish</div>',
    unsafe_allow_html=True
)

# ── Project Description ───────────────────────────────────────────────────
with st.expander("📖 What does this project do? (click to expand)", expanded=False):
    st.markdown("""
    **IndicSentM** analyzes Indian memes (Hindi, English, Hinglish) and predicts
    whether the sentiment is **Positive 😊**, **Negative 😡**, or **Neutral 😐**.

    It does this in 4 steps:
    1. **OCR** — Reads the text written inside the meme image (using EasyOCR)
    2. **Text Encoder** — Converts the multilingual text into numbers (XLM-RoBERTa)
    3. **Image Encoder** — Extracts visual features from the image (ResNet-18)
    4. **Fusion Classifier** — Combines both and predicts sentiment

    > ⚠️ **The model is not trained yet.** This app shows the full pipeline — training
    > happens in the next phase after collecting a labeled meme dataset.
    """)

st.divider()

# ── Main Layout: Two Columns ───────────────────────────────────────────────
col_upload, col_result = st.columns([1, 1], gap="large")

# ══════════════════════════════════════════════════════
# LEFT COLUMN: Upload & Image Preview
# ══════════════════════════════════════════════════════
with col_upload:
    st.markdown("### 📤 Upload a Meme")
    st.markdown(
        "Upload a meme image in **JPG, PNG, or JPEG** format. "
        "It can contain Hindi, English, or Hinglish text."
    )

    # st.file_uploader shows a drag-and-drop upload box
    uploaded_file = st.file_uploader(
        label="Choose a meme image",
        type=["jpg", "jpeg", "png"],
        help="Supported formats: JPG, JPEG, PNG."
    )

    if uploaded_file is not None:
        # Open as PIL Image so we can pass it to OCR and encoders
        image = Image.open(uploaded_file)

        # Display the image
        st.image(image, caption=f"📌 {uploaded_file.name}", use_container_width=True)

        # Show image metadata
        st.markdown(
            f'<div class="info-box">'
            f'📐 Size: <b>{image.size[0]} × {image.size[1]} px</b> &nbsp;|&nbsp; '
            f'🎨 Mode: <b>{image.mode}</b> &nbsp;|&nbsp; '
            f'📁 File: <b>{uploaded_file.name}</b>'
            f'</div>',
            unsafe_allow_html=True
        )

    else:
        # Placeholder shown before any image is uploaded
        st.markdown(
            '<div style="border: 2px dashed #aaa; border-radius: 10px; '
            'padding: 60px 20px; text-align: center; color: #aaa;">'
            '🖼️<br><br>Drag & drop a meme image here<br>'
            '<small>or click "Browse files" above</small>'
            '</div>',
            unsafe_allow_html=True
        )

# ══════════════════════════════════════════════════════
# RIGHT COLUMN: Analysis & Results
# ══════════════════════════════════════════════════════
with col_result:
    st.markdown("### 🔍 Analysis Results")

    if uploaded_file is None:
        # Nothing uploaded yet — show instructions
        st.info("👈 Upload a meme image on the left to begin analysis.", icon="ℹ️")

    else:
        # An image has been uploaded — run the pipeline

        # ── Step 1: OCR Text Extraction ────────────────────────────────
        st.markdown("#### 📝 Extracted Text (via OCR)")

        with st.spinner("🔍 Reading text from meme..."):
            extracted_text = run_ocr(image)

        if extracted_text and extracted_text.strip():
            st.text_area(
                label="Text found in the meme:",
                value=extracted_text,
                height=100,
                disabled=True,     # Read-only display
                help="Extracted automatically using EasyOCR (supports Hindi + English)."
            )
        else:
            if extracted_text == "":
                # Only show this if OCR ran but found nothing
                # (The function already shows a message if EasyOCR isn't installed)
                pass

        st.divider()

        # ── Step 2: Sentiment Prediction ──────────────────────────────
        st.markdown("#### 🎯 Sentiment Prediction")

        with st.spinner("🤔 Analyzing sentiment..."):
            prediction = run_prediction(image, extracted_text)

        # ── Warning: Model not trained ─────────────────────────────────
        st.warning(
            "⚠️ **Demo Mode** — The model is not trained yet. "
            "The result below is a placeholder, not a real prediction.",
            icon="⚠️"
        )

        # ── Colored result card ────────────────────────────────────────
        label = prediction["label"]

        # Map each label to its emoji, CSS class, and display text
        display_map = {
            "Positive": ("😊", "result-positive", "Positive Sentiment"),
            "Negative": ("😡", "result-negative", "Negative Sentiment"),
            "Neutral":  ("😐", "result-neutral",  "Neutral Sentiment"),
        }
        emoji, css_class, display_text = display_map.get(
            label, ("❓", "info-box", label)
        )

        st.markdown(
            f'<div class="{css_class}">'
            f'<h2 style="margin:0">{emoji} {display_text}</h2>'
            f'<p style="margin:5px 0 0; font-size:0.85rem; opacity:0.7;">'
            f'(Placeholder — model not trained)</p>'
            f'</div>',
            unsafe_allow_html=True
        )

        # ── Confidence Bars ────────────────────────────────────────────
        st.markdown("**Confidence Breakdown:**")
        probs = prediction.get("probabilities", {})

        label_emojis = {"Positive": "😊", "Negative": "😡", "Neutral": "😐"}

        for lbl, prob in probs.items():
            lbl_emoji = label_emojis.get(lbl, "")
            st.markdown(f"{lbl_emoji} **{lbl}**")
            # st.progress accepts a float from 0.0 to 1.0
            st.progress(float(prob), text=f"{prob:.1%}")

        st.divider()

        # ── Pipeline Details (expandable) ──────────────────────────────
        st.markdown("#### 🔬 Pipeline Details")
        with st.expander("Show full analysis details (developer view)"):
            st.json({
                "ocr_extracted_text": extracted_text or "(none detected)",
                "text_model":         Config.TEXT_MODEL_NAME,
                "image_model":        Config.IMAGE_MODEL_NAME,
                "image_input_size":   f"{Config.IMAGE_SIZE[0]}×{Config.IMAGE_SIZE[1]}",
                "text_feature_dim":   Config.TEXT_FEATURE_DIM,
                "image_feature_dim":  Config.IMAGE_FEATURE_DIM,
                "fusion_input_dim":   Config.FUSION_DIM,
                "num_classes":        Config.NUM_CLASSES,
                "labels":             Config.LABELS,
                "prediction":         prediction,
            })


# ════════════════════════════════════════════════════════════════════════════
# FOOTER
# ════════════════════════════════════════════════════════════════════════════
st.divider()
st.markdown(
    '<div style="text-align:center; color:#888; font-size:0.85rem;">'
    '🎭 <b>IndicSentM</b> — Multimodal Sentiment Analysis for Indian-Language Memes<br>'
    'B.Tech CSE (AI Specialization) · Phase 1: Project Setup ✅<br>'
    '<small>Built with PyTorch · XLM-RoBERTa · ResNet-18 · EasyOCR · Streamlit</small>'
    '</div>',
    unsafe_allow_html=True
)

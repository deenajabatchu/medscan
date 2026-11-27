import html
import json

import pandas as pd
import streamlit as st
from PIL import Image

from src.extract import analyze
from src.ocr import EngineMissing, read_text
from src.preprocess import pil_to_bgr, preprocess

st.set_page_config(page_title="MedScan", page_icon="💊", layout="wide")


def show_image(img, **kw):
    """Works on both new Streamlit (width='stretch') and older versions."""
    try:
        st.image(img, width="stretch", **kw)
    except Exception:
        st.image(img, use_container_width=True, **kw)

# ---------- Palette ----------
# Deep teal #0E5A5F | Mint mist #E4F2EF | Paper #F6FAF9 | Ink #11292E
# Coral #E4684F (warnings) | Amber #E0A526 (low confidence)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700&family=DM+Sans:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; color: #11292E; }
.block-container { padding-top: 1.6rem; max-width: 1150px; }
header[data-testid="stHeader"] { background: transparent; }

.hero { background: linear-gradient(120deg, #0E5A5F 0%, #137A78 100%); color: #F6FAF9;
        padding: 1.8rem 2rem; border-radius: 18px; margin-bottom: 1.4rem; }
.hero h1 { font-family: 'Bricolage Grotesque', sans-serif; font-size: 2.3rem; margin: 0 0 .3rem; color: #fff; }
.hero p { margin: 0; font-size: 1.02rem; color: #D5ECE7; max-width: 620px; line-height: 1.5; }

.card { background: #fff; border: 1px solid #D3E6E2; border-radius: 14px; padding: 1.1rem 1.3rem; margin-bottom: .9rem; }
.card h4 { font-family: 'Bricolage Grotesque', sans-serif; margin: 0 0 .5rem; font-size: 1.05rem; color: #0E5A5F; }
.med { display: flex; justify-content: space-between; align-items: center; padding: .65rem 0; border-bottom: 1px solid #E4F2EF; }
.med:last-child { border-bottom: none; }
.med-name { font-weight: 600; font-size: 1.08rem; }
.med-sub { font-size: .85rem; color: #4D6A70; }
.pill { display: inline-block; padding: .2rem .65rem; border-radius: 999px; font-size: .8rem; font-weight: 600; margin: .15rem .3rem .15rem 0; }
.pill.teal { background: #E4F2EF; color: #0E5A5F; }
.pill.good { background: #DDF1E4; color: #1F6B3A; }
.pill.mid { background: #FBEFD0; color: #8A6410; }
.pill.warn { background: #FCE3DD; color: #A8412D; }
.note { background: #FCE3DD; border-left: 4px solid #E4684F; padding: .7rem 1rem; border-radius: 8px;
        font-size: .9rem; color: #7A2E1F; margin-top: .6rem; }
.empty { color: #4D6A70; font-style: italic; }

div.stButton > button, div[data-testid="stDownloadButton"] > button {
    background: #0E5A5F; color: #fff; border: none; border-radius: 10px; padding: .55rem 1.2rem; font-weight: 600; }
div.stButton > button:hover, div[data-testid="stDownloadButton"] > button:hover { background: #0A4348; color: #fff; }
button[data-baseweb="tab"][aria-selected="true"] { color: #0E5A5F; }
:focus-visible { outline: 3px solid #E0A526 !important; outline-offset: 2px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>MedScan</h1>
  <p>Take a photo of a medicine strip, box or printed prescription. MedScan reads it and lists the medicine,
  dose and timing in plain language.</p>
</div>
""", unsafe_allow_html=True)

# ---------- Sidebar ----------
with st.sidebar:
    st.header("Settings")
    engine = st.radio("Text reader", ["Tesseract", "EasyOCR"],
                      help="Tesseract is fast. EasyOCR is slower but often better on curved or shiny strips.")
    show_steps = st.checkbox("Show image cleaning steps", value=True)
    st.caption("Tip: good light, no glare, text filling most of the frame.")

# ---------- Input ----------
tab_up, tab_cam = st.tabs(["Upload a photo", "Use camera"])
with tab_up:
    uploaded = st.file_uploader("Medicine strip, box or printed prescription",
                                type=["png", "jpg", "jpeg", "webp"])
with tab_cam:
    shot = st.camera_input("Hold the label steady and take a photo")
source = uploaded or shot

if source is None:
    st.markdown('<p class="empty">Add a photo above to get started.</p>', unsafe_allow_html=True)
    st.stop()

image = Image.open(source)
left, right = st.columns([1, 1.25], gap="large")

with left:
    st.markdown('<div class="card"><h4>Your photo</h4></div>', unsafe_allow_html=True)
    show_image(image)

with right:
    with st.spinner("Cleaning the image and reading the text..."):
        try:
            result = preprocess(pil_to_bgr(image))
            lines = read_text(result["gray"], result["binary"], engine)
            info = analyze(lines)
        except EngineMissing as e:
            st.error(str(e))
            st.stop()
        except Exception as e:
            st.error(f"Could not read this image: {e}")
            st.stop()

    # Medicines
    meds = info["medicines"]
    body = ""
    if meds:
        for m in meds:
            tone = "good" if m["confidence"] >= 92 else "mid"
            dose = html.escape(m["dosage"]) if m["dosage"] else "dose not found"
            body += (f'<div class="med"><div><div class="med-name">{html.escape(m["name"])}</div>'
                     f'<div class="med-sub">{dose} · read as "{html.escape(m["seen_as"])}"</div></div>'
                     f'<span class="pill {tone}">{m["confidence"]}% match</span></div>')
    else:
        body = '<p class="empty">No known medicine name found. Try a closer, brighter photo.</p>'
    st.markdown(f'<div class="card"><h4>Medicines found</h4>{body}</div>', unsafe_allow_html=True)

    # Usage details
    def pills(items, cls="teal"):
        return "".join(f'<span class="pill {cls}">{html.escape(i)}</span>' for i in items) \
            or '<span class="empty">Not found</span>'

    st.markdown(f"""
    <div class="card"><h4>How to take it</h4>
      <div class="med-sub">Doses seen</div>{pills(info["dosages"])}
      <div class="med-sub" style="margin-top:.5rem">How often</div>{pills(info["frequency"])}
      <div class="med-sub" style="margin-top:.5rem">When</div>{pills(info["timing"])}
    </div>
    <div class="card"><h4>Label details</h4>
      <div class="med-sub">Expiry</div>{pills([info["expiry"]] if info["expiry"] else [], "warn")}
      <div class="med-sub" style="margin-top:.5rem">Batch</div>{pills([info["batch"]] if info["batch"] else [])}
    </div>
    <div class="note">MedScan can misread text. Always check the result against the label and follow
    your doctor's or pharmacist's advice. This is not medical advice.</div>
    """, unsafe_allow_html=True)

    # Downloads
    st.write("")
    c1, c2 = st.columns(2)
    if meds:
        df = pd.DataFrame(meds)[["name", "dosage", "confidence"]]
        c1.download_button("Download CSV", df.to_csv(index=False), "medicines.csv", "text/csv")
    c2.download_button("Download JSON", json.dumps(info, indent=2), "medscan_result.json", "application/json")

# ---------- Under the hood ----------
st.divider()
with st.expander("Raw text from the image"):
    st.code("\n".join(lines) or "(nothing read)")
if show_steps:
    with st.expander("How the image was cleaned (OpenCV)", expanded=False):
        cols = st.columns(len(result["stages"]))
        for col, (title, img) in zip(cols, result["stages"].items()):
            with col:
                show_image(img, caption=title, channels="BGR" if img.ndim == 3 else "GRAY")

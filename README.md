# 💊 MedScan: Medicine Strip & Prescription Reader

Take a photo of a medicine strip, box or printed prescription. MedScan reads it and shows the
**medicine name, dose, how often, when to take it, expiry date and batch number** in plain language.

Built with **OpenCV, OCR (Tesseract), NLP (regex + fuzzy matching) and Streamlit**. No model training or GPU needed.

> ⚠️ Learning project, not medical advice. OCR can misread text. Always check the label and follow your doctor's or pharmacist's advice.

![MedScan demo](docs/screenshots/demo.png)

## Why this project
Medicine labels are small, shiny and full of abbreviations. Elderly patients and caregivers can misread them,
and medication mistakes are a real safety risk. MedScan turns a messy photo into a clear, structured list.

## How it works

| Step | What happens | Tools |
|---|---|---|
| 1. Clean | Resize, grayscale, contrast boost, denoise, auto-straighten, black-and-white threshold | OpenCV, NumPy |
| 2. Read | Convert the cleaned image to text lines | Tesseract (or EasyOCR) |
| 3. Understand | Regex finds doses, frequency, timing, expiry, batch. Fuzzy matching fixes OCR typos against a drug list | `re`, RapidFuzz |
| 4. Show | Result cards, confidence scores, CSV / JSON download | Streamlit, pandas |

Example: OCR reads `Paracetarnol 500 mg`, fuzzy matching corrects it to **Paracetamol** (87% match).

## Project structure
```
medscan/
├─ app.py              Streamlit web app
├─ src/
│  ├─ preprocess.py    OpenCV image cleaning
│  ├─ ocr.py           Tesseract / EasyOCR text reading
│  └─ extract.py       NLP: regex + fuzzy matching
├─ data/drugs.txt      Medicine name dictionary (~150 names)
├─ samples/            5 test images (easy, medium, hard)
├─ tools/make_samples.py  Generates the sample images
├─ docs/screenshots/   Screenshots for this README
└─ requirements.txt
```

## Setup

1. Install **Python 3.10 to 3.12**.
2. Install **Tesseract** (a separate program, not a pip package):
   - Windows: https://github.com/UB-Mannheim/tesseract/wiki (tick "Add to PATH")
   - Ubuntu: `sudo apt install tesseract-ocr`
   - macOS: `brew install tesseract`
3. Clone and install:
```bash
git clone https://github.com/deenajabatchu/medscan.git
cd medscan
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```
Open http://localhost:8501 and upload an image from `samples/`.

## Sample results

| Image | Difficulty | Result |
|---|---|---|
| `1_easy_paracetamol_box` | Easy | All fields correct |
| `2_medium_azithromycin_strip_tilted` | Medium | Names, dose, expiry, batch correct |
| `3_medium_prescription_multi` | Medium | All 4 medicines and doses correct |
| `4_hard_metformin_lowlight_noisy` | Hard | Name found, dose missed |
| `5_hard_amoxicillin_glare_blur` | Hard | Name, dose, expiry, batch correct |

## Troubleshooting
- **"tesseract is not installed"**: install the Tesseract program, restart the terminal, check `tesseract --version`.
  You can also set the `TESSERACT_CMD` environment variable to its path.
- **"No module named easyocr"**: `pip install easyocr`, or choose Tesseract in the sidebar.
- **"No module named ..."**: activate the virtual environment and run `pip install -r requirements.txt`.

## Limitations
- Printed text only. Handwriting is not supported yet.
- The drug list is small and hand-made. Extend `data/drugs.txt` for better coverage.
- A strength written without a unit (for example "Dolo 650") can get the wrong dose.
- Frequency and timing are listed in general, not matched to each medicine.

## Future work
- Larger drug list (for example the Kaggle "A-Z Medicine Dataset of India")
- Match frequency and timing to each medicine
- Handwriting support with TrOCR
- Medicine reminders and multi-language OCR
- Measure accuracy on 50+ real photos

## Tech stack
Python · OpenCV · NumPy · Pillow · Tesseract · RapidFuzz · pandas · Streamlit

## Author
Deena Jabatchu · [GitHub](https://github.com/deenajabatchu)

## License
MIT

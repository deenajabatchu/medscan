"""Step 2 - Text extraction (OCR). Tesseract by default, EasyOCR optional."""
import os
import shutil

import pytesseract

_easy_reader = None

TESSERACT_HELP = (
    "Tesseract is not installed (or not on PATH). Windows: install it from "
    "https://github.com/UB-Mannheim/tesseract/wiki, tick 'Add to PATH', then restart the terminal "
    "and the app. Or pick the EasyOCR engine in the sidebar (needs: pip install easyocr)."
)
EASYOCR_HELP = "EasyOCR is not installed. Run: pip install easyocr  (or switch to Tesseract in the sidebar)."


class EngineMissing(Exception):
    """Raised with a beginner-friendly message when an OCR engine is not available."""


def _setup_tesseract():
    env = os.environ.get("TESSERACT_CMD")            # optional manual override
    candidates = [env] if env else []
    if not shutil.which("tesseract"):
        candidates += [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                       r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                       "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/usr/bin/tesseract"]
    for path in candidates:
        if path and os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            break
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        raise EngineMissing(TESSERACT_HELP)


def _tesseract(gray, binary):
    _setup_tesseract()
    # psm 6 = a block of text, psm 11 = scattered text (great for medicine strips)
    return [
        pytesseract.image_to_string(binary, config="--oem 3 --psm 6"),
        pytesseract.image_to_string(gray, config="--oem 3 --psm 11"),
    ]


def _easyocr(gray):
    global _easy_reader
    try:
        import easyocr  # imported lazily so the app runs without it
    except ImportError:
        raise EngineMissing(EASYOCR_HELP)
    if _easy_reader is None:
        _easy_reader = easyocr.Reader(["en"], gpu=False)
    return ["\n".join(_easy_reader.readtext(gray, detail=0, paragraph=False))]


def read_text(gray, binary, engine="Tesseract"):
    texts = _easyocr(gray) if engine == "EasyOCR" else _tesseract(gray, binary)
    seen, lines = set(), []
    for block in texts:                       # merge the passes, drop duplicate lines
        for line in block.splitlines():
            clean = " ".join(line.split())
            if len(clean) >= 2 and clean.lower() not in seen:
                seen.add(clean.lower())
                lines.append(clean)
    return lines

"""Step 3 - NLP: turn noisy OCR lines into structured medicine information."""
import re
from pathlib import Path
from rapidfuzz import fuzz, process

DRUGS = [d.strip().lower() for d in
         (Path(__file__).parent.parent / "data" / "drugs.txt").read_text().splitlines() if d.strip()]

DOSAGE_RE = re.compile(r"\b(\d{1,4}(?:[.,]\d{1,2})?)\s?(mg|mcg|µg|g|ml|iu|%)(?![a-z])", re.I)
EXPIRY_RE = re.compile(r"\b(?:exp(?:iry)?\.?\s*(?:date)?\s*[:\-]?\s*)?((?:0?[1-9]|1[0-2])[/\-.](?:20)?\d{2})\b", re.I)
BATCH_RE = re.compile(r"\b(?:b\.?\s?no\.?|batch(?:\s?no\.?)?)\s*[:\-]?\s*([A-Z0-9\-]{3,})", re.I)

FREQUENCY_PATTERNS = [
    (r"\b(once|1\s*(?:time|x))\s*(a\s*)?(daily|day)\b|\bod\b", "Once a day"),
    (r"\b(twice|2\s*(?:times|x))\s*(a\s*)?(daily|day)\b|\bbd\b|\bbid\b", "Twice a day"),
    (r"\b(thrice|three\s*times|3\s*(?:times|x))\s*(a\s*)?(daily|day)\b|\btds\b|\btid\b", "Three times a day"),
    (r"\b(four\s*times|4\s*(?:times|x))\s*(a\s*)?(daily|day)\b|\bqid\b", "Four times a day"),
    (r"\b(1\s*-\s*0\s*-\s*0)\b", "Morning only"),
    (r"\b(0\s*-\s*0\s*-\s*1)\b", "Night only"),
    (r"\b(1\s*-\s*0\s*-\s*1)\b", "Morning and night"),
    (r"\b(1\s*-\s*1\s*-\s*1)\b", "Morning, afternoon and night"),
    (r"\bat\s*night\b|\bbedtime\b|\bhs\b", "At bedtime"),
    (r"\bevery\s*(\d{1,2})\s*(?:hours|hrs|h)\b", "Every {0} hours"),
]
TIMING_PATTERNS = [
    (r"\b(after|post)\s*(food|meals?)\b|\bpc\b", "After food"),
    (r"\b(before|pre)\s*(food|meals?)\b|\bac\b", "Before food"),
    (r"\bempty\s*stomach\b", "On an empty stomach"),
    (r"\bwith\s*(food|meals?|water)\b", "With food or water"),
]


def _clean_token(tok):
    return re.sub(r"[^a-z]", "", tok.lower())


def find_dosage(lines, i, lookahead=2):
    """Look on the same line first, then the next couple of lines."""
    for j in range(i, min(i + lookahead + 1, len(lines))):
        m = DOSAGE_RE.search(lines[j])
        if m:
            return f"{m.group(1).replace(',', '.')} {m.group(2).lower()}"
    return None


def find_medicines(lines, cutoff=84):
    found = {}
    for i, line in enumerate(lines):
        for raw in re.split(r"[\s,;/()\-]+", line):
            tok = _clean_token(raw)
            if len(tok) < 4:
                continue
            match = process.extractOne(tok, DRUGS, scorer=fuzz.ratio, score_cutoff=cutoff)
            if match:
                name, score, _ = match
                if name not in found or score > found[name]["confidence"]:
                    found[name] = {"name": name.title(), "confidence": round(score),
                                   "dosage": find_dosage(lines, i), "seen_as": raw}
    return sorted(found.values(), key=lambda d: -d["confidence"])


def find_patterns(text, patterns):
    hits = []
    for regex, label in patterns:
        m = re.search(regex, text, re.I)
        if m:
            groups = [g for g in m.groups() if g and g.isdigit()]
            hits.append(label.format(*groups) if "{" in label else label)
    return hits


def analyze(lines):
    text = "\n".join(lines)
    expiry = EXPIRY_RE.search(text)
    batch = BATCH_RE.search(text)
    return {
        "medicines": find_medicines(lines),
        "dosages": sorted({f"{a.replace(',', '.')} {b.lower()}" for a, b in DOSAGE_RE.findall(text)}),
        "frequency": find_patterns(text, FREQUENCY_PATTERNS),
        "timing": find_patterns(text, TIMING_PATTERNS),
        "expiry": expiry.group(1) if expiry else None,
        "batch": batch.group(1) if batch else None,
    }

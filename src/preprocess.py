"""Step 1 - Image preprocessing with OpenCV.
Goal: turn a messy phone photo into clean, high-contrast text for OCR."""
import cv2
import numpy as np


def pil_to_bgr(pil_image):
    rgb = np.array(pil_image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def resize_for_ocr(img, target=1800, max_side=2600):
    """OCR works best when text is big enough. Upscale small images, shrink huge ones."""
    longest = max(img.shape[:2])
    if longest < target:
        scale = target / longest
        return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if longest > max_side:
        scale = max_side / longest
        return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img


def estimate_skew(gray, limit=10, step=0.5):
    """Try small rotations and keep the one that makes text rows most 'peaky'."""
    small = cv2.resize(gray, None, fx=0.35, fy=0.35, interpolation=cv2.INTER_AREA)
    binary = cv2.threshold(small, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    h, w = binary.shape
    center = (w // 2, h // 2)
    best_angle, best_score = 0.0, -1.0
    for angle in np.arange(-limit, limit + step, step):
        M = cv2.getRotationMatrix2D(center, float(angle), 1.0)
        rotated = cv2.warpAffine(binary, M, (w, h), flags=cv2.INTER_NEAREST)
        score = np.var(rotated.sum(axis=1))
        if score > best_score:
            best_angle, best_score = float(angle), score
    return best_angle


def rotate(img, angle):
    if abs(angle) < 0.3:
        return img
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    border = 255 if img.ndim == 2 else (255, 255, 255)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def preprocess(bgr):
    """Returns the cleaned image plus every intermediate stage (to show in the UI)."""
    stages = {}
    img = resize_for_ocr(bgr)
    stages["1. Resized"] = img

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    stages["2. Grayscale"] = gray

    # CLAHE boosts local contrast - helps with glare and shiny foil
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    denoised = cv2.fastNlMeansDenoising(gray, None, h=12, templateWindowSize=7, searchWindowSize=21)
    stages["3. Denoised + contrast"] = denoised

    angle = estimate_skew(denoised)
    deskewed = rotate(denoised, angle)
    stages[f"4. Deskewed ({angle:+.1f}°)"] = deskewed

    # Adaptive threshold handles uneven lighting better than a single global value
    binary = cv2.adaptiveThreshold(deskewed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 31, 11)
    stages["5. Binarized"] = binary
    return {"gray": deskewed, "binary": binary, "stages": stages, "angle": angle}

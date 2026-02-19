import numpy as np
import cv2
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from services.image_service import pil_to_cv2, cv2_to_pil


def apply_filter(image: Image.Image, filter_name: str, intensity: float = 1.0) -> Image.Image:
    """Apply a named filter to the image. Intensity 0.0–1.0 (or higher for some)."""
    img = image.convert("RGBA")
    rgb = img.convert("RGB")

    handlers = {
        # Basic
        "grayscale": _grayscale,
        "sepia": _sepia,
        "invert": _invert,
        "black_white": _black_white,
        # Adjustments
        "brightness": _brightness,
        "contrast": _contrast,
        "saturation": _saturation,
        "sharpness": _sharpness,
        # Blur
        "gaussian_blur": _gaussian_blur,
        "motion_blur": _motion_blur,
        "box_blur": _box_blur,
        # Artistic
        "sketch": _sketch,
        "emboss": _emboss,
        "edge_detect": _edge_detect,
        "watercolor": _watercolor,
        "oil_paint": _oil_paint,
        # Vintage
        "vignette": _vignette,
        "film_grain": _film_grain,
        "faded": _faded,
        "cross_process": _cross_process,
        # Color grading
        "warm": _warm,
        "cool": _cool,
        "duotone": _duotone,
        "fade": _fade,
        # Special
        "pixelate": _pixelate,
        "noise": _noise,
        "posterize": _posterize,
        "solarize": _solarize,
        "hdr": _hdr,
        "lomo": _lomo,
    }

    handler = handlers.get(filter_name)
    if handler is None:
        return image

    result_rgb = handler(rgb, intensity)
    # Preserve alpha
    result_rgba = result_rgb.convert("RGBA")
    r, g, b, _ = result_rgba.split()
    _, _, _, a = img.split()
    return Image.merge("RGBA", (r, g, b, a))


# ── Basic ──────────────────────────────────────────────────────────────────────

def _grayscale(img: Image.Image, intensity: float) -> Image.Image:
    gray = ImageOps.grayscale(img).convert("RGB")
    return Image.blend(img, gray, intensity)


def _sepia(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    r = arr[:, :, 0] * 0.393 + arr[:, :, 1] * 0.769 + arr[:, :, 2] * 0.189
    g = arr[:, :, 0] * 0.349 + arr[:, :, 1] * 0.686 + arr[:, :, 2] * 0.168
    b = arr[:, :, 0] * 0.272 + arr[:, :, 1] * 0.534 + arr[:, :, 2] * 0.131
    sepia = np.stack([r, g, b], axis=2).clip(0, 255).astype(np.uint8)
    sepia_img = Image.fromarray(sepia)
    return Image.blend(img, sepia_img, intensity)


def _invert(img: Image.Image, intensity: float) -> Image.Image:
    inv = ImageOps.invert(img)
    return Image.blend(img, inv, intensity)


def _black_white(img: Image.Image, intensity: float) -> Image.Image:
    gray = ImageOps.grayscale(img)
    bw = gray.point(lambda x: 0 if x < 128 else 255).convert("RGB")
    return Image.blend(img, bw, intensity)


# ── Adjustments ───────────────────────────────────────────────────────────────

def _brightness(img: Image.Image, intensity: float) -> Image.Image:
    factor = 1.0 + (intensity - 0.5) * 2  # 0→0, 0.5→1.0, 1→2.0
    return ImageEnhance.Brightness(img).enhance(max(0.1, factor))


def _contrast(img: Image.Image, intensity: float) -> Image.Image:
    factor = 1.0 + (intensity - 0.5) * 2
    return ImageEnhance.Contrast(img).enhance(max(0.1, factor))


def _saturation(img: Image.Image, intensity: float) -> Image.Image:
    factor = intensity * 3.0  # 0→desaturate, 1→normal, 3→vivid
    return ImageEnhance.Color(img).enhance(factor)


def _sharpness(img: Image.Image, intensity: float) -> Image.Image:
    factor = intensity * 4.0
    return ImageEnhance.Sharpness(img).enhance(factor)


# ── Blur ──────────────────────────────────────────────────────────────────────

def _gaussian_blur(img: Image.Image, intensity: float) -> Image.Image:
    radius = max(1, int(intensity * 15))
    return img.filter(ImageFilter.GaussianBlur(radius=radius))


def _motion_blur(img: Image.Image, intensity: float) -> Image.Image:
    cv_img = pil_to_cv2(img)
    size = max(3, int(intensity * 30))
    if size % 2 == 0:
        size += 1
    kernel = np.zeros((size, size))
    kernel[size // 2, :] = np.ones(size) / size
    blurred = cv2.filter2D(cv_img, -1, kernel)
    return cv2_to_pil(blurred)


def _box_blur(img: Image.Image, intensity: float) -> Image.Image:
    radius = max(1, int(intensity * 10))
    return img.filter(ImageFilter.BoxBlur(radius))


# ── Artistic ──────────────────────────────────────────────────────────────────

def _sketch(img: Image.Image, intensity: float) -> Image.Image:
    cv_img = pil_to_cv2(img)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (21, 21), 0)
    sketch = cv2.divide(gray, 255 - blur, scale=256)
    sketch_rgb = cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)
    sketch_pil = cv2_to_pil(sketch_rgb)
    return Image.blend(img, sketch_pil, intensity)


def _emboss(img: Image.Image, intensity: float) -> Image.Image:
    embossed = img.filter(ImageFilter.EMBOSS)
    return Image.blend(img, embossed, intensity)


def _edge_detect(img: Image.Image, intensity: float) -> Image.Image:
    edges = img.filter(ImageFilter.FIND_EDGES)
    return Image.blend(img, edges, intensity)


def _watercolor(img: Image.Image, intensity: float) -> Image.Image:
    cv_img = pil_to_cv2(img)
    # Bilateral filter for watercolor effect
    for _ in range(3):
        cv_img = cv2.bilateralFilter(cv_img, 9, 75, 75)
    edges = cv2.adaptiveThreshold(
        cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY),
        255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 2
    )
    edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    result = cv2.bitwise_and(cv_img, edges_bgr)
    result_pil = cv2_to_pil(result)
    return Image.blend(img, result_pil, intensity)


def _oil_paint(img: Image.Image, intensity: float) -> Image.Image:
    cv_img = pil_to_cv2(img)
    # Simulate oil paint with stylization
    result = cv2.stylization(cv_img, sigma_s=60, sigma_r=0.45)
    result_pil = cv2_to_pil(result)
    return Image.blend(img, result_pil, intensity)


# ── Vintage ───────────────────────────────────────────────────────────────────

def _vignette(img: Image.Image, intensity: float) -> Image.Image:
    w, h = img.size
    arr = np.array(img, dtype=np.float32)
    x = np.linspace(-1, 1, w)
    y = np.linspace(-1, 1, h)
    xv, yv = np.meshgrid(x, y)
    mask = 1 - np.sqrt(xv**2 + yv**2) * intensity * 0.8
    mask = np.clip(mask, 0, 1)[:, :, np.newaxis]
    result = (arr * mask).clip(0, 255).astype(np.uint8)
    return Image.fromarray(result)


def _film_grain(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    noise = np.random.normal(0, intensity * 30, arr.shape)
    result = (arr + noise).clip(0, 255).astype(np.uint8)
    return Image.fromarray(result)


def _faded(img: Image.Image, intensity: float) -> Image.Image:
    # Lift shadows and reduce contrast for faded look
    arr = np.array(img, dtype=np.float32)
    arr = arr * (1 - intensity * 0.3) + intensity * 40
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def _cross_process(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32) / 255.0
    # Boost reds and blues, reduce greens
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.3, 0, 1)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.8, 0, 1)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 1.2, 0, 1)
    result = Image.fromarray((arr * 255).astype(np.uint8))
    return Image.blend(img, result, intensity)


# ── Color Grading ─────────────────────────────────────────────────────────────

def _warm(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] + intensity * 30, 0, 255)  # R+
    arr[:, :, 2] = np.clip(arr[:, :, 2] - intensity * 20, 0, 255)  # B-
    return Image.fromarray(arr.astype(np.uint8))


def _cool(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] - intensity * 20, 0, 255)  # R-
    arr[:, :, 2] = np.clip(arr[:, :, 2] + intensity * 30, 0, 255)  # B+
    return Image.fromarray(arr.astype(np.uint8))


def _duotone(img: Image.Image, intensity: float) -> Image.Image:
    gray = ImageOps.grayscale(img).convert("RGB")
    arr = np.array(gray, dtype=np.float32) / 255.0
    # Purple shadows, gold highlights
    shadow = np.array([75, 0, 130], dtype=np.float32)
    highlight = np.array([255, 215, 0], dtype=np.float32)
    result = (arr * highlight + (1 - arr) * shadow).clip(0, 255).astype(np.uint8)
    duotone_img = Image.fromarray(result)
    return Image.blend(img, duotone_img, intensity)


def _fade(img: Image.Image, intensity: float) -> Image.Image:
    white = Image.new("RGB", img.size, (255, 255, 255))
    return Image.blend(img, white, intensity * 0.5)


# ── Special ───────────────────────────────────────────────────────────────────

def _pixelate(img: Image.Image, intensity: float) -> Image.Image:
    w, h = img.size
    factor = max(2, int(intensity * 30))
    small = img.resize((w // factor, h // factor), Image.NEAREST)
    return small.resize((w, h), Image.NEAREST)


def _noise(img: Image.Image, intensity: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    noise = np.random.randint(-int(intensity * 50), int(intensity * 50) + 1, arr.shape)
    return Image.fromarray((arr + noise).clip(0, 255).astype(np.uint8))


def _posterize(img: Image.Image, intensity: float) -> Image.Image:
    bits = max(1, int(4 - intensity * 3))
    return ImageOps.posterize(img, bits)


def _solarize(img: Image.Image, intensity: float) -> Image.Image:
    threshold = int(255 * (1 - intensity))
    return ImageOps.solarize(img, threshold)


def _hdr(img: Image.Image, intensity: float) -> Image.Image:
    cv_img = pil_to_cv2(img)
    # Tone mapping for HDR look
    result = cv2.detailEnhance(cv_img, sigma_s=12, sigma_r=0.15)
    result_pil = cv2_to_pil(result)
    return Image.blend(img, result_pil, intensity)


def _lomo(img: Image.Image, intensity: float) -> Image.Image:
    # High contrast + vignette + warm shadows
    img = _cross_process(img, intensity * 0.5)
    img = _vignette(img, intensity)
    img = _warm(img, intensity * 0.3)
    return img

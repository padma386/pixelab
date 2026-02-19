import uuid
import os
import io
import base64
from typing import Optional
import numpy as np
import cv2
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageFont, ImageOps
import math


UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_image(image: Image.Image, image_id: str = None) -> str:
    if image_id is None:
        image_id = str(uuid.uuid4())
    path = os.path.join(UPLOAD_DIR, f"{image_id}.png")
    image.save(path, "PNG")
    return image_id


def load_image(image_id: str) -> Image.Image:
    path = os.path.join(UPLOAD_DIR, f"{image_id}.png")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Image {image_id} not found")
    return Image.open(path).convert("RGBA")


def image_to_base64(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def pil_to_cv2(pil_img: Image.Image) -> np.ndarray:
    img = pil_img.convert("RGB")
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def cv2_to_pil(cv2_img: np.ndarray) -> Image.Image:
    rgb = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def add_text_to_image(
    image: Image.Image,
    text: str,
    x: float,
    y: float,
    font_size: int = 40,
    color: str = "#FFFFFF",
    font_name: str = "default",
    bold: bool = False,
    italic: bool = False,
    opacity: float = 1.0,
    rotation: float = 0.0,
    stroke_width: int = 0,
    stroke_color: str = "#000000",
    shadow: bool = False,
) -> Image.Image:
    """Add styled text overlay to an image."""
    img = image.copy().convert("RGBA")
    w, h = img.size

    # Create a transparent layer for text
    txt_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(txt_layer)

    # Try to load a font
    font = None
    font_paths = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, font_size)
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    # Parse color
    def hex_to_rgba(hex_color: str, alpha: float = 1.0):
        hex_color = hex_color.lstrip("#")
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        return (r, g, b, int(alpha * 255))

    fill_color = hex_to_rgba(color, opacity)
    stroke_c = hex_to_rgba(stroke_color)

    px = int(x * w)
    py = int(y * h)

    # Shadow
    if shadow:
        shadow_offset = max(2, font_size // 20)
        draw.text(
            (px + shadow_offset, py + shadow_offset),
            text,
            font=font,
            fill=(0, 0, 0, 120),
        )

    # Draw text with optional stroke
    draw.text(
        (px, py),
        text,
        font=font,
        fill=fill_color,
        stroke_width=stroke_width,
        stroke_fill=stroke_c if stroke_width > 0 else None,
    )

    # Rotate text layer if needed
    if rotation != 0:
        txt_layer = txt_layer.rotate(-rotation, expand=False, center=(px, py))

    # Composite
    result = Image.alpha_composite(img, txt_layer)
    return result

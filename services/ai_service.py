import io
import os
import base64
import numpy as np
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


def _get_gemini_client():
    """Initialize Gemini client."""
    import google.generativeai as genai
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not set in .env file")
    genai.configure(api_key=GEMINI_API_KEY)
    return genai


def _pil_to_gemini_part(image: Image.Image):
    """Convert PIL image to Gemini-compatible image part."""
    import google.generativeai as genai
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return {"mime_type": "image/jpeg", "data": buf.read()}


def analyze_image(image: Image.Image) -> dict:
    """Use Gemini Vision to analyze image content and suggest filters/text."""
    try:
        genai = _get_gemini_client()
        model = genai.GenerativeModel("gemini-2.0-flash")
        img_part = _pil_to_gemini_part(image)
        prompt = """Analyze this image and provide:
1. A brief description (1-2 sentences)
2. The dominant mood/atmosphere (e.g., vibrant, moody, calm, dramatic)
3. Top 3 recommended photo filters from this list: grayscale, sepia, warm, cool, vignette, hdr, lomo, watercolor, sketch, duotone, film_grain, cross_process
4. 3 creative text overlay suggestions that would look great on this image
5. Best text position: top-left, top-center, top-right, center, bottom-left, bottom-center, bottom-right

Respond in JSON format:
{
  "description": "...",
  "mood": "...",
  "recommended_filters": ["filter1", "filter2", "filter3"],
  "text_suggestions": ["text1", "text2", "text3"],
  "best_text_position": "bottom-center"
}"""
        response = model.generate_content([prompt, img_part])
        import json, re
        text = response.text.strip()
        # Extract JSON from response
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {"description": text, "mood": "unknown", "recommended_filters": [], "text_suggestions": [], "best_text_position": "bottom-center"}
    except Exception as e:
        return {"error": str(e), "description": "Analysis unavailable", "mood": "unknown", "recommended_filters": [], "text_suggestions": [], "best_text_position": "bottom-center"}


def generate_caption(image: Image.Image, style: str = "creative") -> str:
    """Use Gemini to generate a caption for the image."""
    try:
        genai = _get_gemini_client()
        model = genai.GenerativeModel("gemini-2.0-flash")
        img_part = _pil_to_gemini_part(image)
        style_prompts = {
            "creative": "Write a short, creative and poetic caption (max 10 words) for this image. Just the caption, no quotes.",
            "motivational": "Write a short motivational quote (max 10 words) inspired by this image. Just the quote, no quotes.",
            "funny": "Write a short, witty and funny caption (max 10 words) for this image. Just the caption, no quotes.",
            "minimal": "Write a single powerful word or very short phrase (max 5 words) that captures this image. Just the text.",
            "hashtag": "Generate 5 relevant Instagram hashtags for this image. Just the hashtags separated by spaces.",
        }
        prompt = style_prompts.get(style, style_prompts["creative"])
        response = model.generate_content([prompt, img_part])
        return response.text.strip().strip('"').strip("'")
    except Exception as e:
        return f"Caption unavailable: {str(e)}"


def suggest_filter_for_mood(mood: str) -> list:
    """Use Gemini to suggest filters based on a mood description."""
    try:
        genai = _get_gemini_client()
        model = genai.GenerativeModel("gemini-2.0-flash")
        prompt = f"""Given the mood/style "{mood}", suggest the best 3 photo filters from this list:
grayscale, sepia, invert, black_white, brightness, contrast, saturation, sharpness,
gaussian_blur, motion_blur, sketch, emboss, edge_detect, watercolor, oil_paint,
vignette, film_grain, faded, cross_process, warm, cool, duotone, fade,
pixelate, noise, posterize, solarize, hdr, lomo

Respond with just a JSON array of 3 filter names, e.g.: ["warm", "vignette", "film_grain"]"""
        response = model.generate_content(prompt)
        import json, re
        match = re.search(r'\[.*?\]', response.text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return []
    except Exception as e:
        return []


def describe_edit(original: Image.Image, edited: Image.Image) -> str:
    """Use Gemini to describe what changed between two images."""
    try:
        genai = _get_gemini_client()
        model = genai.GenerativeModel("gemini-2.0-flash")
        orig_part = _pil_to_gemini_part(original)
        edit_part = _pil_to_gemini_part(edited)
        prompt = "Briefly describe in one sentence what visual changes were applied to transform the first image into the second image."
        response = model.generate_content([prompt, orig_part, edit_part])
        return response.text.strip()
    except Exception as e:
        return "Edit applied"


# ── Local AI fallbacks (no API key needed) ────────────────────────────────────

def remove_background(image: Image.Image) -> Image.Image:
    """Remove image background using rembg."""
    try:
        from rembg import remove
        buf_in = io.BytesIO()
        image.save(buf_in, format="PNG")
        buf_in.seek(0)
        output = remove(buf_in.read())
        return Image.open(io.BytesIO(output)).convert("RGBA")
    except Exception as e:
        return image


def detect_text_regions(image: Image.Image) -> list:
    """Detect text regions in image using easyocr."""
    try:
        import easyocr
        reader = easyocr.Reader(['en'], gpu=False)
        img_array = np.array(image.convert("RGB"))
        results = reader.readtext(img_array)
        regions = []
        for (bbox, text, confidence) in results:
            if confidence > 0.3:
                x_coords = [p[0] for p in bbox]
                y_coords = [p[1] for p in bbox]
                regions.append({
                    "text": text,
                    "confidence": float(confidence),
                    "x": int(min(x_coords)),
                    "y": int(min(y_coords)),
                    "width": int(max(x_coords) - min(x_coords)),
                    "height": int(max(y_coords) - min(y_coords)),
                    "bbox": [[int(p[0]), int(p[1])] for p in bbox],
                })
        return regions
    except Exception as e:
        return []


def inpaint_region(image: Image.Image, x: int, y: int, width: int, height: int) -> Image.Image:
    """Remove/inpaint a rectangular region from the image."""
    try:
        import cv2
        img_cv = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
        mask = np.zeros(img_cv.shape[:2], dtype=np.uint8)
        pad = 5
        x1, y1 = max(0, x - pad), max(0, y - pad)
        x2, y2 = min(img_cv.shape[1], x + width + pad), min(img_cv.shape[0], y + height + pad)
        mask[y1:y2, x1:x2] = 255
        result = cv2.inpaint(img_cv, mask, 3, cv2.INPAINT_TELEA)
        return Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB)).convert("RGBA")
    except Exception as e:
        return image

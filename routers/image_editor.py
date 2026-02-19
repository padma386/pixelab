import uuid
import os
import io
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from PIL import Image

from services.image_service import save_image, load_image, image_to_base64, add_text_to_image
from services.filter_service import apply_filter
from services.ai_service import (
    remove_background, detect_text_regions, inpaint_region,
    analyze_image, generate_caption, suggest_filter_for_mood
)

router = APIRouter(prefix="/api", tags=["image-editor"])


class TextRequest(BaseModel):
    image_id: str
    text: str
    x: float = 0.1          # 0.0–1.0 relative position
    y: float = 0.1
    font_size: int = 40
    color: str = "#FFFFFF"
    font_name: str = "default"
    bold: bool = False
    italic: bool = False
    opacity: float = 1.0
    rotation: float = 0.0
    stroke_width: int = 0
    stroke_color: str = "#000000"
    shadow: bool = False


class FilterRequest(BaseModel):
    image_id: str
    filter_name: str
    intensity: float = 1.0


class InpaintRequest(BaseModel):
    image_id: str
    x: int
    y: int
    width: int
    height: int


class BgRemoveRequest(BaseModel):
    image_id: str


@router.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """Upload an image and return its ID."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    contents = await file.read()
    try:
        image = Image.open(io.BytesIO(contents)).convert("RGBA")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Limit max size for performance
    max_dim = 2000
    if max(image.size) > max_dim:
        image.thumbnail((max_dim, max_dim), Image.LANCZOS)

    image_id = str(uuid.uuid4())
    save_image(image, image_id)

    w, h = image.size
    preview_b64 = image_to_base64(image)

    return {
        "image_id": image_id,
        "width": w,
        "height": h,
        "preview": f"data:image/png;base64,{preview_b64}",
    }


@router.get("/image/{image_id}")
async def get_image(image_id: str):
    """Retrieve a processed image by ID."""
    try:
        image = load_image(image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


@router.post("/text/add")
async def add_text(req: TextRequest):
    """Add styled text overlay to an image."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    result = add_text_to_image(
        image=image,
        text=req.text,
        x=req.x,
        y=req.y,
        font_size=req.font_size,
        color=req.color,
        font_name=req.font_name,
        bold=req.bold,
        italic=req.italic,
        opacity=req.opacity,
        rotation=req.rotation,
        stroke_width=req.stroke_width,
        stroke_color=req.stroke_color,
        shadow=req.shadow,
    )

    new_id = str(uuid.uuid4())
    save_image(result, new_id)
    preview = image_to_base64(result)

    return {
        "image_id": new_id,
        "preview": f"data:image/png;base64,{preview}",
    }


@router.post("/filter/apply")
async def apply_image_filter(req: FilterRequest):
    """Apply a filter to an image."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    result = apply_filter(image, req.filter_name, req.intensity)

    new_id = str(uuid.uuid4())
    save_image(result, new_id)
    preview = image_to_base64(result)

    return {
        "image_id": new_id,
        "preview": f"data:image/png;base64,{preview}",
    }


@router.post("/ai/remove-background")
async def api_remove_background(req: BgRemoveRequest):
    """Remove image background using AI."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    result = remove_background(image)
    new_id = str(uuid.uuid4())
    save_image(result, new_id)
    preview = image_to_base64(result)

    return {
        "image_id": new_id,
        "preview": f"data:image/png;base64,{preview}",
    }


@router.post("/ai/detect-text")
async def api_detect_text(req: BgRemoveRequest):
    """Detect text regions in an image."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    regions = detect_text_regions(image)
    return {"regions": regions}


@router.post("/ai/inpaint")
async def api_inpaint(req: InpaintRequest):
    """Remove/inpaint a region of the image."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    result = inpaint_region(image, req.x, req.y, req.width, req.height)
    new_id = str(uuid.uuid4())
    save_image(result, new_id)
    preview = image_to_base64(result)

    return {
        "image_id": new_id,
        "preview": f"data:image/png;base64,{preview}",
    }


@router.get("/download/{image_id}")
async def download_image(image_id: str, format: str = "png"):
    """Download the final processed image."""
    try:
        image = load_image(image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")

    fmt = format.lower()
    if fmt not in ("png", "jpg", "jpeg", "webp"):
        fmt = "png"

    buf = io.BytesIO()
    if fmt in ("jpg", "jpeg"):
        image = image.convert("RGB")
        image.save(buf, format="JPEG", quality=95)
        media_type = "image/jpeg"
    elif fmt == "webp":
        image.save(buf, format="WEBP", quality=90)
        media_type = "image/webp"
    else:
        image.save(buf, format="PNG")
        media_type = "image/png"

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename=pixelab_edit.{fmt}"},
    )


@router.get("/filters/list")
async def list_filters():
    """Return all available filters with metadata."""
    filters = [
        # Basic
        {"id": "grayscale", "name": "Grayscale", "category": "Basic", "icon": "🔲"},
        {"id": "sepia", "name": "Sepia", "category": "Basic", "icon": "🟤"},
        {"id": "invert", "name": "Invert", "category": "Basic", "icon": "🔄"},
        {"id": "black_white", "name": "B&W", "category": "Basic", "icon": "⬛"},
        # Adjustments
        {"id": "brightness", "name": "Brightness", "category": "Adjust", "icon": "☀️"},
        {"id": "contrast", "name": "Contrast", "category": "Adjust", "icon": "🌓"},
        {"id": "saturation", "name": "Saturation", "category": "Adjust", "icon": "🎨"},
        {"id": "sharpness", "name": "Sharpen", "category": "Adjust", "icon": "🔍"},
        # Blur
        {"id": "gaussian_blur", "name": "Blur", "category": "Blur", "icon": "💨"},
        {"id": "motion_blur", "name": "Motion", "category": "Blur", "icon": "💫"},
        {"id": "box_blur", "name": "Soft Blur", "category": "Blur", "icon": "🌫️"},
        # Artistic
        {"id": "sketch", "name": "Sketch", "category": "Artistic", "icon": "✏️"},
        {"id": "emboss", "name": "Emboss", "category": "Artistic", "icon": "🗿"},
        {"id": "edge_detect", "name": "Edges", "category": "Artistic", "icon": "🔲"},
        {"id": "watercolor", "name": "Watercolor", "category": "Artistic", "icon": "🖌️"},
        {"id": "oil_paint", "name": "Oil Paint", "category": "Artistic", "icon": "🎭"},
        # Vintage
        {"id": "vignette", "name": "Vignette", "category": "Vintage", "icon": "🔮"},
        {"id": "film_grain", "name": "Film Grain", "category": "Vintage", "icon": "📷"},
        {"id": "faded", "name": "Faded", "category": "Vintage", "icon": "🌅"},
        {"id": "cross_process", "name": "Cross Process", "category": "Vintage", "icon": "🎞️"},
        {"id": "lomo", "name": "Lomo", "category": "Vintage", "icon": "📸"},
        # Color
        {"id": "warm", "name": "Warm", "category": "Color", "icon": "🔥"},
        {"id": "cool", "name": "Cool", "category": "Color", "icon": "❄️"},
        {"id": "duotone", "name": "Duotone", "category": "Color", "icon": "🎨"},
        {"id": "fade", "name": "Fade", "category": "Color", "icon": "🌤️"},
        # Special
        {"id": "pixelate", "name": "Pixelate", "category": "Special", "icon": "🟦"},
        {"id": "noise", "name": "Noise", "category": "Special", "icon": "📡"},
        {"id": "posterize", "name": "Posterize", "category": "Special", "icon": "🖼️"},
        {"id": "solarize", "name": "Solarize", "category": "Special", "icon": "🌞"},
        {"id": "hdr", "name": "HDR", "category": "Special", "icon": "✨"},
    ]
    return {"filters": filters}


# ── Gemini AI Endpoints ────────────────────────────────────────────────────────

class CaptionRequest(BaseModel):
    image_id: str
    style: str = "creative"  # creative | motivational | funny | minimal | hashtag


class MoodRequest(BaseModel):
    mood: str


@router.post("/ai/analyze")
async def api_analyze_image(req: BgRemoveRequest):
    """Use Gemini Vision to analyze image and get smart suggestions."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    result = analyze_image(image)
    return result


@router.post("/ai/caption")
async def api_generate_caption(req: CaptionRequest):
    """Use Gemini to generate a caption for the image."""
    try:
        image = load_image(req.image_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    caption = generate_caption(image, req.style)
    return {"caption": caption}


@router.post("/ai/suggest-filters")
async def api_suggest_filters(req: MoodRequest):
    """Use Gemini to suggest filters based on a mood/style description."""
    filters = suggest_filter_for_mood(req.mood)
    return {"filters": filters}

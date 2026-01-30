from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from PIL import Image, ImageDraw, ImageFont

from app.core.config import get_settings
from app.services.container import get_session_store

router = APIRouter()

MIN_FONT_SIZE = 12
LINE_SPACING = 4


def _load_font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size=size)
    except OSError:
        return ImageFont.load_default()


def _draw_blocks(image: Image.Image, blocks, padding: int = 6) -> Image.Image:
    draw = ImageDraw.Draw(image)
    for block in blocks:
        x, y, width, height = block.bbox
        text = (block.translated_text or block.original_text or "").strip()
        if not text:
            continue

        rect = (
            max(0, x - padding),
            max(0, y - padding),
            min(image.width, x + width + padding),
            min(image.height, y + height + padding),
        )
        draw.rectangle(rect, fill="white")
        _draw_text_within(draw, text, rect, padding=padding)
    return image


def _draw_text_within(
    draw: ImageDraw.ImageDraw,
    text: str,
    rect: tuple[int, int, int, int],
    padding: int,
) -> None:
    x0, y0, x1, y1 = rect
    width = max(10, x1 - x0 - padding * 2)
    height = max(10, y1 - y0 - padding * 2)
    max_size = max(MIN_FONT_SIZE, int(min(height * 0.85, width * 0.3)))

    for size in range(max_size, MIN_FONT_SIZE - 1, -2):
        font = _load_font(size)
        lines = _wrap_text(text, font, width)
        if not lines:
            continue
        required_height = len(lines) * _line_height(font) + (len(lines) - 1) * LINE_SPACING
        if required_height <= height:
            draw.multiline_text(
                (x0 + padding, y0 + padding),
                "\n".join(lines),
                fill="black",
                font=font,
                spacing=LINE_SPACING,
            )
            return

    font = _load_font(MIN_FONT_SIZE)
    lines = _wrap_text(text, font, width)
    draw.multiline_text(
        (x0 + padding, y0 + padding),
        "\n".join(lines),
        fill="black",
        font=font,
        spacing=LINE_SPACING,
    )


def _wrap_text(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            lines.append("")
            continue

        current = ""
        for char in paragraph:
            candidate = current + char
            if _measure_text(font, candidate) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = char
        if current:
            lines.append(current)
    return lines if lines else [text]


def _measure_text(font: ImageFont.ImageFont, text: str) -> int:
    bbox = font.getbbox(text or " ")
    return bbox[2] - bbox[0]


def _line_height(font: ImageFont.ImageFont) -> int:
    ascent, descent = font.getmetrics()
    return ascent + descent


@router.post("/{session_id}")
async def export_pdf(session_id: str) -> FileResponse:
    session_store = get_session_store()
    session = session_store.get(session_id)
    if not session or not session.pages:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nothing to export")

    settings = get_settings()
    output_path = settings.storage_dir / session_id / "translated.pdf"

    composed_pages: List[Image.Image] = []
    for page in session.pages:
        base_image = Image.open(page.image_path).convert("RGB")
        composed_pages.append(_draw_blocks(base_image, page.blocks))

    first, *rest = composed_pages
    first.save(output_path, save_all=bool(rest), append_images=rest, format="PDF")

    return FileResponse(path=output_path, media_type="application/pdf", filename=f"{session_id}.pdf")

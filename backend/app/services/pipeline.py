from __future__ import annotations

from pathlib import Path
from typing import List
from uuid import uuid4

from pdf2image import convert_from_bytes
from PIL import Image

from statistics import median

from app.services.detectors import BoundingBox, DetectedText, TesseractTextDetector, TextDetector
from app.services.store import BlockState, PageState
from app.services.translator import EchoTranslator, Translator


class TranslationPipeline:
    def __init__(
        self,
        text_detector: TextDetector | None = None,
        translator: Translator | None = None,
    ) -> None:
        self.text_detector = text_detector or TesseractTextDetector()
        self.translator = translator or EchoTranslator()

    def process_pdf(self, pdf_bytes: bytes, session_dir: Path) -> List[PageState]:
        images = convert_from_bytes(pdf_bytes, fmt="png")
        page_states: List[PageState] = []
        for index, image in enumerate(images):
            image_path = session_dir / f"page-{index + 1}.png"
            image.save(image_path, format="PNG")
            blocks = self._extract_blocks(image)
            page_states.append(PageState(page_index=index, image_path=image_path, blocks=blocks))
        return page_states

    def _extract_blocks(self, image: Image.Image) -> List[BlockState]:
        detections = _group_lines(self.text_detector.detect(image))
        blocks: List[BlockState] = []
        for detection in detections:
            translated = self.translator.translate(detection.text)
            blocks.append(
                BlockState(
                    block_id=uuid4().hex,
                    bbox=detection.bbox.as_tuple,
                    original_text=detection.text,
                    translated_text=translated,
                )
            )
        if not blocks:
            # Ensure the UI has at least one editable block even if OCR fails
            blocks.append(
                BlockState(
                    block_id=uuid4().hex,
                    bbox=(0, 0, image.width, image.height),
                    original_text="",
                    translated_text="",
                )
            )
        return blocks

    def regenerate_translation(
        self,
        block: BlockState,
        target_lang: str = "en",
        source_text: str | None = None,
    ) -> BlockState:
        original_text = source_text if source_text is not None else block.original_text
        return BlockState(
            block_id=block.block_id,
            bbox=block.bbox,
            original_text=original_text,
            translated_text=self.translator.translate(original_text, target_lang=target_lang),
        )


def _group_lines(detections: List[DetectedText]) -> List[DetectedText]:
    if not detections:
        return []

    heights = [det.bbox.height for det in detections if det.bbox.height > 0]
    avg_height = median(heights) if heights else 20
    max_gap = max(15, int(avg_height * 1.2))

    lines = sorted(detections, key=lambda det: (det.bbox.top, det.bbox.left))
    groups: list[list[DetectedText]] = []
    current: list[DetectedText] = []

    def commit_group() -> None:
        if current:
            groups.append(current.copy())
            current.clear()

    last_bbox: BoundingBox | None = None
    for det in lines:
        if not current:
            current.append(det)
            last_bbox = det.bbox
            continue

        assert last_bbox is not None
        vertical_gap = det.bbox.top - last_bbox.bottom
        horizontal_overlap = _horizontal_overlap_ratio(last_bbox, det.bbox)

        if vertical_gap > max_gap or horizontal_overlap < 0.2:
            commit_group()
            current.append(det)
        else:
            current.append(det)
        last_bbox = det.bbox

    commit_group()

    merged: list[DetectedText] = []
    for group in groups:
        if not group:
            continue
        text = "\n".join(det.text for det in group if det.text).strip()
        if not text:
            continue
        left = min(det.bbox.left for det in group)
        top = min(det.bbox.top for det in group)
        right = max(det.bbox.right for det in group)
        bottom = max(det.bbox.bottom for det in group)
        bbox = BoundingBox(left=left, top=top, width=right - left, height=bottom - top)
        merged.append(DetectedText(bbox=bbox, text=text))

    merged.sort(key=lambda det: (det.bbox.top, det.bbox.left))
    return merged


def _horizontal_overlap_ratio(a: BoundingBox, b: BoundingBox) -> float:
    overlap = max(0, min(a.right, b.right) - max(a.left, b.left))
    union = max(a.right, b.right) - min(a.left, b.left)
    if union == 0:
        return 0.0
    return overlap / union

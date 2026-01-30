from __future__ import annotations

from dataclasses import dataclass
from typing import List, Protocol, Tuple

from PIL import Image
import pytesseract


@dataclass
class BoundingBox:
    left: int
    top: int
    width: int
    height: int

    @property
    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.left, self.top, self.width, self.height)

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height


@dataclass
class DetectedText:
    bbox: BoundingBox
    text: str


class TextDetector(Protocol):
    def detect(self, image: Image.Image) -> List[DetectedText]: ...


class TesseractTextDetector:
    def __init__(self, language: str = "jpn", min_confidence: int = 55) -> None:
        self.language = language
        self.min_confidence = min_confidence

    def detect(self, image: Image.Image) -> List[DetectedText]:
        data = pytesseract.image_to_data(
            image,
            lang=self.language,
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )

        groups: dict[Tuple[int, int, int], dict[str, object]] = {}
        num_items = len(data.get("text", []))

        for idx in range(num_items):
            text = data["text"][idx].strip()
            if not text:
                continue
            try:
                conf = int(data["conf"][idx])
            except ValueError:
                conf = -1
            if conf < self.min_confidence:
                continue

            block_num = int(data["block_num"][idx])
            par_num = int(data["par_num"][idx])
            line_num = int(data["line_num"][idx])
            word_num = int(data["word_num"][idx])
            key = (block_num, par_num, line_num)

            left = int(data["left"][idx])
            top = int(data["top"][idx])
            width = int(data["width"][idx])
            height = int(data["height"][idx])
            right = left + width
            bottom = top + height

            entry = groups.setdefault(
                key,
                {
                    "segments": [],
                    "left": left,
                    "top": top,
                    "right": right,
                    "bottom": bottom,
                },
            )
            entry["segments"].append(
                {
                    "text": text,
                    "line_num": line_num,
                    "word_num": word_num,
                }
            )
            entry["left"] = min(entry["left"], left)  # type: ignore[index]
            entry["top"] = min(entry["top"], top)  # type: ignore[index]
            entry["right"] = max(entry["right"], right)  # type: ignore[index]
            entry["bottom"] = max(entry["bottom"], bottom)  # type: ignore[index]

        results: List[DetectedText] = []
        for entry in groups.values():
            segments = sorted(
                entry["segments"],  # type: ignore[arg-type]
                key=lambda seg: seg["word_num"],
            )
            words = [seg["text"] for seg in segments]
            text = " ".join(words).strip()
            if not text:
                continue

            left = int(entry["left"])  # type: ignore[index]
            top = int(entry["top"])  # type: ignore[index]
            right = int(entry["right"])  # type: ignore[index]
            bottom = int(entry["bottom"])  # type: ignore[index]
            bbox = BoundingBox(
                left=left,
                top=top,
                width=right - left,
                height=bottom - top,
            )
            results.append(DetectedText(bbox=bbox, text=text))

        results.sort(key=lambda item: (item.bbox.top, item.bbox.left))
        return results

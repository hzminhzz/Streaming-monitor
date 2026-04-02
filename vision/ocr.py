from __future__ import annotations

import importlib
from typing import Protocol

import cv2
import numpy as np

from app.config import OCRConfig
from app.types import OCRResult


class OCRBackend(Protocol):
    def read_text(self, image: np.ndarray) -> OCRResult: ...


class EasyOCRBackend:
    def __init__(self, languages: list[str], gpu: bool) -> None:
        easyocr_module = importlib.import_module("easyocr")
        self.reader = easyocr_module.Reader(languages, gpu=gpu)

    def read_text(self, image: np.ndarray) -> OCRResult:
        rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB) if len(image.shape) == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        raw = self.reader.readtext(rgb, detail=1)
        if not raw:
            return OCRResult(text="", confidence=0.0, lines=[])
        texts: list[str] = []
        confidences: list[float] = []
        for item in raw:
            if isinstance(item, (list, tuple)) and len(item) >= 3:
                texts.append(str(item[1]).strip())
                confidences.append(float(item[2]))
        text = " ".join(part for part in texts if part)
        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(text=text, confidence=confidence, lines=texts)


class PaddleOCRBackend:
    def __init__(self, use_angle_cls: bool) -> None:
        paddleocr_module = importlib.import_module("paddleocr")
        paddle_ocr_class = getattr(paddleocr_module, "PaddleOCR")
        self.reader = paddle_ocr_class(use_angle_cls=use_angle_cls, lang="en")

    def read_text(self, image: np.ndarray) -> OCRResult:
        raw = self.reader.ocr(image, cls=False)
        lines = []
        confidences = []
        for block in raw or []:
            for item in block or []:
                if len(item) >= 2:
                    text, confidence = item[1]
                    lines.append(str(text).strip())
                    confidences.append(float(confidence))
        text = " ".join(part for part in lines if part)
        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(text=text, confidence=confidence, lines=lines)


class FallbackOCRBackend:
    def __init__(self, primary: OCRBackend, secondary: OCRBackend, min_confidence: float) -> None:
        self.primary = primary
        self.secondary = secondary
        self.min_confidence = min_confidence

    def read_text(self, image: np.ndarray) -> OCRResult:
        first = self.primary.read_text(image)
        if first.text.strip() and first.confidence >= self.min_confidence:
            return first
        second = self.secondary.read_text(image)
        return second if second.confidence >= first.confidence else first


def build_ocr_backend(config: OCRConfig) -> OCRBackend:
    primary: OCRBackend
    if config.backend == "easyocr":
        primary = EasyOCRBackend(config.languages, config.gpu)
    else:
        primary = PaddleOCRBackend(config.use_angle_cls)

    if not config.fallback_backend or config.fallback_backend == config.backend:
        return primary

    if config.fallback_backend == "easyocr":
        secondary = EasyOCRBackend(config.languages, config.gpu)
    else:
        secondary = PaddleOCRBackend(config.use_angle_cls)
    return FallbackOCRBackend(primary, secondary, config.min_confidence)

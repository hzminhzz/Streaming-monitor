from __future__ import annotations

import re

from app.config import InferenceConfig
from app.types import ParsedPosition


OCR_CORRECTIONS = {
    "iong": "long",
    "1ong": "long",
    "sh0rt": "short",
    "shoit": "short",
}


class PositionParser:
    def __init__(self, config: InferenceConfig) -> None:
        self.config = config

    def normalize(self, text: str) -> str:
        normalized = text.lower().strip()
        normalized = re.sub(r"[^a-z0-9.\-\s]", " ", normalized)
        for source, target in OCR_CORRECTIONS.items():
            normalized = normalized.replace(source, target)
        normalized = re.sub(r"\s+", " ", normalized)
        return normalized

    def parse(self, text: str) -> ParsedPosition:
        normalized = self.normalize(text)
        qty_match = re.search(r"(-?\d+(?:\.\d+)?)", normalized)
        qty = float(qty_match.group(1)) if qty_match else None

        side = "UNKNOWN"
        confidence = 0.1 if normalized else 0.0
        matched_keyword = None

        for keyword in self.config.long_keywords:
            if keyword in normalized:
                side = "LONG"
                confidence = 0.9
                matched_keyword = keyword
                break
        if side == "UNKNOWN":
            for keyword in self.config.short_keywords:
                if keyword in normalized:
                    side = "SHORT"
                    confidence = 0.9
                    matched_keyword = keyword
                    break
        if side == "UNKNOWN":
            if not normalized:
                side = "UNKNOWN"
                confidence = 0.0
            else:
                for keyword in self.config.flat_keywords:
                    if keyword in normalized or (keyword == "0" and qty == 0):
                        side = "FLAT"
                        confidence = 0.8
                        matched_keyword = keyword
                        break

        if qty is not None and side in {"LONG", "SHORT"}:
            confidence = min(1.0, confidence + 0.05)

        return ParsedPosition(raw_text=text, side=side, qty=qty, confidence=confidence, matched_keyword=matched_keyword)

    @staticmethod
    def combine_confidence(ocr_confidence: float, parse_confidence: float, persistence_bonus: float) -> float:
        return min(1.0, 0.5 * ocr_confidence + 0.4 * parse_confidence + 0.1 * persistence_bonus)

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Literal, Optional

import numpy as np


Side = Literal["FLAT", "LONG", "SHORT", "UNKNOWN"]
EventType = Literal["ENTER_LONG", "ENTER_SHORT", "EXIT_POSITION"]


@dataclass(slots=True)
class OCRResult:
    text: str
    confidence: float
    lines: List[str] = field(default_factory=list)


@dataclass(slots=True)
class ROIObservation:
    name: str
    text: str
    confidence: float
    profile: str
    crop: np.ndarray
    processed: np.ndarray


@dataclass(slots=True)
class ParsedPosition:
    raw_text: str
    side: Side
    qty: Optional[float]
    confidence: float
    matched_keyword: Optional[str] = None


@dataclass(slots=True)
class FrameObservation:
    frame_id: int
    captured_at: str
    roi_observations: Dict[str, ROIObservation]
    symbol_text: str
    parsed_position: ParsedPosition
    final_confidence: float
    missing_data: bool = False


@dataclass(slots=True)
class AlertEvent:
    event_type: EventType
    timestamp: str
    symbol: str
    side: Side
    qty: Optional[float]
    confidence: float
    screenshot_path: Optional[Path]
    observation_path: Optional[Path]
    reason: str


@dataclass(slots=True)
class StateSnapshot:
    stable_side: Side = "UNKNOWN"
    candidate_side: Side = "UNKNOWN"
    candidate_count: int = 0
    missing_count: int = 0
    last_event_type: Optional[EventType] = None
    last_event_ts: Optional[float] = None

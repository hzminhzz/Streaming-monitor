from __future__ import annotations

from typing import Dict, Optional

import cv2
import numpy as np

from app.config import ROIConfig
from app.types import ROIObservation


def annotate_frame(frame: np.ndarray, rois: Dict[str, ROIConfig], observations: Optional[Dict[str, ROIObservation]] = None) -> np.ndarray:
    annotated = frame.copy()
    for name, roi in rois.items():
        cv2.rectangle(annotated, (roi.x, roi.y), (roi.x + roi.width, roi.y + roi.height), (0, 255, 0), 2)
        label = name
        if observations and name in observations:
            obs = observations[name]
            label = f"{name}: {obs.text[:30]} ({obs.confidence:.2f})"
        cv2.putText(annotated, label, (roi.x, max(18, roi.y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1, cv2.LINE_AA)
    return annotated

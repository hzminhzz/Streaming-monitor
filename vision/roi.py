from __future__ import annotations

from typing import Dict

import numpy as np

from app.config import PreprocessProfile, ROIConfig
from app.types import ROIObservation
from vision.preprocess import preprocess_image


def crop_roi(frame: np.ndarray, roi: ROIConfig) -> np.ndarray:
    return frame[roi.y : roi.y + roi.height, roi.x : roi.x + roi.width].copy()


def collect_roi_observations(frame: np.ndarray, rois: Dict[str, ROIConfig], profiles: Dict[str, PreprocessProfile], backend) -> Dict[str, ROIObservation]:
    observations: Dict[str, ROIObservation] = {}
    for name, roi in rois.items():
        if not roi.enabled:
            continue
        crop = crop_roi(frame, roi)
        processed = preprocess_image(crop, profiles[roi.preprocess_profile])
        result = backend.read_text(processed)
        observations[name] = ROIObservation(
            name=name,
            text=result.text,
            confidence=result.confidence,
            profile=roi.preprocess_profile,
            crop=crop,
            processed=processed,
        )
    return observations

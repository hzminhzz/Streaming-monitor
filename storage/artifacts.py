from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np

from app.config import StorageConfig
from app.types import FrameObservation


class ArtifactStore:
    def __init__(self, config: StorageConfig) -> None:
        self.config = config
        self.root = config.artifact_root
        self.root.mkdir(parents=True, exist_ok=True)

    def inspect_dir(self) -> Path:
        output = self.root / "inspect"
        output.mkdir(parents=True, exist_ok=True)
        return output

    def save_event_bundle(self, frame: np.ndarray, observation: FrameObservation, event_type: str) -> Tuple[Path, Path]:
        output = self.root / observation.captured_at.replace(":", "-")
        output.mkdir(parents=True, exist_ok=True)

        frame_path = output / f"{event_type.lower()}_frame.png"
        cv2.imwrite(str(frame_path), frame)

        for name, roi in observation.roi_observations.items():
            if self.config.save_roi_crops:
                cv2.imwrite(str(output / f"{name}_crop.png"), roi.crop)
            if self.config.save_preprocessed_rois:
                cv2.imwrite(str(output / f"{name}_processed.png"), roi.processed)

        payload = {
            "frame_id": observation.frame_id,
            "captured_at": observation.captured_at,
            "symbol_text": observation.symbol_text,
            "parsed_position": {
                "raw_text": observation.parsed_position.raw_text,
                "side": observation.parsed_position.side,
                "qty": observation.parsed_position.qty,
                "confidence": observation.parsed_position.confidence,
                "matched_keyword": observation.parsed_position.matched_keyword,
            },
            "final_confidence": observation.final_confidence,
            "rois": {
                name: {"text": roi.text, "confidence": roi.confidence, "profile": roi.profile}
                for name, roi in observation.roi_observations.items()
            },
        }
        observation_path = output / "observation.json"
        observation_path.write_text(json.dumps(payload, indent=2))
        return frame_path, observation_path

from __future__ import annotations

import cv2
import mss
import numpy as np

from app.config import CaptureConfig


class ScreenCapture:
    def __init__(self, config: CaptureConfig) -> None:
        self.config = config

    def grab_frame(self) -> np.ndarray:
        with mss.mss() as sct:
            sct.with_cursor = self.config.with_cursor
            if self.config.monitor >= len(sct.monitors):
                raise ValueError(f"Monitor {self.config.monitor} is unavailable; found {len(sct.monitors) - 1} monitor(s)")
            monitor = sct.monitors[self.config.monitor]
            region = {
                "left": monitor["left"] + self.config.region.x,
                "top": monitor["top"] + self.config.region.y,
                "width": self.config.region.width,
                "height": self.config.region.height,
            }
            shot = sct.grab(region)
        frame = np.array(shot)
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

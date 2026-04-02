from __future__ import annotations

import cv2
import numpy as np

from app.config import PreprocessProfile


def preprocess_image(image: np.ndarray, profile: PreprocessProfile) -> np.ndarray:
    processed = image.copy()
    if profile.upscale > 1.0:
        processed = cv2.resize(processed, None, fx=profile.upscale, fy=profile.upscale, interpolation=cv2.INTER_CUBIC)
    if profile.grayscale:
        processed = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
    processed = cv2.convertScaleAbs(processed, alpha=profile.contrast_alpha, beta=profile.contrast_beta)
    if profile.blur:
        processed = cv2.GaussianBlur(processed, (3, 3), 0)
    if profile.sharpen:
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
        processed = cv2.filter2D(processed, -1, kernel)
    if profile.threshold:
        _, processed = cv2.threshold(processed, profile.threshold_value, 255, cv2.THRESH_BINARY)
    return processed

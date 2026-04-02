from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


Side = Literal["FLAT", "LONG", "SHORT", "UNKNOWN"]
OCRBackendName = Literal["easyocr", "paddleocr"]


class RegionConfig(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class CaptureConfig(BaseModel):
    monitor: int = Field(default=1, ge=1)
    region: RegionConfig
    interval_seconds: float = Field(default=1.0, gt=0)
    with_cursor: bool = False


class OCRConfig(BaseModel):
    backend: OCRBackendName = "easyocr"
    languages: List[str] = Field(default_factory=lambda: ["en"])
    gpu: bool = False
    min_confidence: float = Field(default=0.2, ge=0.0, le=1.0)
    fallback_backend: Optional[OCRBackendName] = None
    use_angle_cls: bool = False


class PreprocessProfile(BaseModel):
    upscale: float = Field(default=2.0, ge=1.0)
    grayscale: bool = True
    contrast_alpha: float = Field(default=1.2, ge=0.0)
    contrast_beta: int = 0
    threshold: bool = True
    threshold_value: int = Field(default=160, ge=0, le=255)
    sharpen: bool = True
    blur: bool = False


class ROIConfig(RegionConfig):
    preprocess_profile: str = "default"
    enabled: bool = True


class InferenceConfig(BaseModel):
    persistence_frames: int = Field(default=2, ge=1)
    alert_cooldown_seconds: int = Field(default=30, ge=0)
    max_missing_frames: int = Field(default=4, ge=1)
    long_keywords: List[str] = Field(default_factory=lambda: ["long", "buy", "bought"])
    short_keywords: List[str] = Field(default_factory=lambda: ["short", "sell", "sold"])
    flat_keywords: List[str] = Field(default_factory=lambda: ["flat", "none", "0"])
    unknown_symbol: str = "UNKNOWN"


class AlertsConfig(BaseModel):
    console: bool = True
    discord_webhook_url: str = ""
    telegram_webhook_url: str = ""
    save_artifacts: bool = True


class StorageConfig(BaseModel):
    artifact_root: Path = Path("artifacts")
    sqlite_path: Optional[Path] = None
    save_roi_crops: bool = True
    save_preprocessed_rois: bool = True


class AppConfig(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    capture: CaptureConfig
    ocr: OCRConfig = Field(default_factory=OCRConfig)
    preprocess: Dict[str, PreprocessProfile] = Field(default_factory=lambda: {"default": PreprocessProfile()})
    inference: InferenceConfig = Field(default_factory=InferenceConfig)
    alerts: AlertsConfig = Field(default_factory=AlertsConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    rois: Dict[str, ROIConfig]

    @model_validator(mode="after")
    def validate_profiles(self) -> "AppConfig":
        if "default" not in self.preprocess:
            raise ValueError("preprocess.default profile is required")

        capture_width = self.capture.region.width
        capture_height = self.capture.region.height
        for name, roi in self.rois.items():
            if roi.preprocess_profile not in self.preprocess:
                raise ValueError(f"ROI '{name}' references unknown preprocess profile '{roi.preprocess_profile}'")
            if roi.x + roi.width > capture_width or roi.y + roi.height > capture_height:
                raise ValueError(f"ROI '{name}' extends outside the configured capture region")
        return self


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    data = yaml.safe_load(config_path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"Config at {config_path} must be a YAML mapping")
    return AppConfig.model_validate(data)

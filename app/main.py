from __future__ import annotations

import argparse
import json
import time

import cv2
from mss.exception import ScreenShotError

from alerts.console import ConsoleAlertSink
from alerts.webhook import DiscordWebhookSink, TelegramWebhookSink
from app.config import AppConfig, load_config
from app.types import AlertEvent, FrameObservation
from capture.screen_capture import ScreenCapture
from inference.parser import PositionParser
from inference.state_machine import TradeStateMachine
from storage.artifacts import ArtifactStore
from storage.db import SQLiteLogger
from utils.logging import get_logger
from vision.annotate import annotate_frame
from vision.ocr import build_ocr_backend
from vision.roi import collect_roi_observations


LOGGER = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Discord trade stream tracker MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command in ("run", "inspect"):
        command_parser = subparsers.add_parser(command)
        command_parser.add_argument("--config", required=True, help="Path to YAML config")

    test_ocr = subparsers.add_parser("test-ocr")
    test_ocr.add_argument("--config", required=True, help="Path to YAML config")
    test_ocr.add_argument("--image", help="Optional image path instead of a live capture")
    return parser


def build_alert_sinks(config: AppConfig):
    sinks = []
    if config.alerts.console:
        sinks.append(ConsoleAlertSink())
    if config.alerts.discord_webhook_url:
        sinks.append(DiscordWebhookSink(config.alerts.discord_webhook_url))
    if config.alerts.telegram_webhook_url:
        sinks.append(TelegramWebhookSink(config.alerts.telegram_webhook_url))
    return sinks


def inspect_command(config: AppConfig) -> int:
    capture = ScreenCapture(config.capture)
    frame = capture.grab_frame()
    output_dir = ArtifactStore(config.storage).inspect_dir()
    annotated = annotate_frame(frame, config.rois)
    output_path = output_dir / "inspect.png"
    cv2.imwrite(str(output_path), annotated)
    LOGGER.info("Saved inspect image to %s", output_path)
    return 0


def test_ocr_command(config: AppConfig, image_path: str | None) -> int:
    if image_path:
        frame = cv2.imread(image_path)
        if frame is None:
            raise FileNotFoundError(f"Could not read image at {image_path}")
    else:
        capture = ScreenCapture(config.capture)
        frame = capture.grab_frame()

    backend = build_ocr_backend(config.ocr)
    observations = collect_roi_observations(frame, config.rois, config.preprocess, backend)
    payload = {
        name: {
            "text": obs.text,
            "confidence": obs.confidence,
            "profile": obs.profile,
        }
        for name, obs in observations.items()
    }
    print(json.dumps(payload, indent=2))

    output_dir = ArtifactStore(config.storage).inspect_dir()
    annotated = annotate_frame(frame, config.rois, observations)
    output_path = output_dir / "test_ocr.png"
    cv2.imwrite(str(output_path), annotated)
    LOGGER.info("Saved OCR debug image to %s", output_path)
    return 0


def run_command(config: AppConfig) -> int:
    capture = ScreenCapture(config.capture)
    backend = build_ocr_backend(config.ocr)
    parser = PositionParser(config.inference)
    state_machine = TradeStateMachine(config.inference)
    artifacts = ArtifactStore(config.storage)
    sinks = build_alert_sinks(config)
    db_logger = SQLiteLogger(config.storage.sqlite_path) if config.storage.sqlite_path else None

    frame_id = 0
    while True:
        frame_id += 1
        loop_started = time.time()
        frame = capture.grab_frame()
        observations = collect_roi_observations(frame, config.rois, config.preprocess, backend)
        symbol_observation = observations.get("symbol")
        position_observation = observations.get("position")
        symbol_text = symbol_observation.text if symbol_observation else config.inference.unknown_symbol
        position_text = position_observation.text if position_observation else ""
        parsed_position = parser.parse(position_text)
        missing_data = not bool(position_observation and position_observation.text.strip())
        ocr_confidence = position_observation.confidence if position_observation else 0.0
        final_confidence = parser.combine_confidence(ocr_confidence, parsed_position.confidence, state_machine.persistence_bonus(parsed_position.side))

        observation = FrameObservation(
            frame_id=frame_id,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(loop_started)),
            roi_observations=observations,
            symbol_text=symbol_text or config.inference.unknown_symbol,
            parsed_position=parsed_position,
            final_confidence=final_confidence,
            missing_data=missing_data,
        )

        if db_logger:
            db_logger.log_observation(observation)

        LOGGER.info(
            "frame=%s symbol=%s position_text=%r side=%s conf=%.2f stable=%s",
            frame_id,
            observation.symbol_text,
            parsed_position.raw_text,
            parsed_position.side,
            final_confidence,
            state_machine.snapshot.stable_side,
        )

        event = state_machine.step(observation, time.time())
        if event:
            screenshot_path = None
            observation_path = None
            if config.alerts.save_artifacts:
                screenshot_path, observation_path = artifacts.save_event_bundle(frame, observation, event.event_type)
            alert = AlertEvent(
                event_type=event.event_type,
                timestamp=observation.captured_at,
                symbol=observation.symbol_text,
                side=parsed_position.side,
                qty=parsed_position.qty,
                confidence=observation.final_confidence,
                screenshot_path=screenshot_path,
                observation_path=observation_path,
                reason=event.reason,
            )
            if db_logger:
                db_logger.log_event(alert)
            for sink in sinks:
                sink.send(alert)

        elapsed = time.time() - loop_started
        sleep_for = max(0.0, config.capture.interval_seconds - elapsed)
        time.sleep(sleep_for)


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(args.config)
    try:
        if args.command == "inspect":
            return inspect_command(config)
        if args.command == "test-ocr":
            return test_ocr_command(config, getattr(args, "image", None))
        return run_command(config)
    except ScreenShotError as exc:
        LOGGER.error("Screen capture failed: %s. Make sure a desktop session is active and $DISPLAY is set.", exc)
        return 1
    except KeyboardInterrupt:
        LOGGER.info("Stopping monitor loop")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

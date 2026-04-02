from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.types import AlertEvent, FrameObservation


class SQLiteLogger:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.db_path)
        self._init_tables()

    def _init_tables(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS observations (
                frame_id INTEGER PRIMARY KEY,
                captured_at TEXT NOT NULL,
                symbol_text TEXT NOT NULL,
                side TEXT NOT NULL,
                qty REAL,
                final_confidence REAL NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                qty REAL,
                confidence REAL NOT NULL,
                screenshot_path TEXT NOT NULL,
                observation_path TEXT NOT NULL,
                reason TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def log_observation(self, observation: FrameObservation) -> None:
        payload = {
            "rois": {
                name: {"text": roi.text, "confidence": roi.confidence}
                for name, roi in observation.roi_observations.items()
            }
        }
        self.connection.execute(
            "INSERT OR REPLACE INTO observations(frame_id, captured_at, symbol_text, side, qty, final_confidence, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                observation.frame_id,
                observation.captured_at,
                observation.symbol_text,
                observation.parsed_position.side,
                observation.parsed_position.qty,
                observation.final_confidence,
                json.dumps(payload),
            ),
        )
        self.connection.commit()

    def log_event(self, event: AlertEvent) -> None:
        self.connection.execute(
            "INSERT INTO events(timestamp, event_type, symbol, side, qty, confidence, screenshot_path, observation_path, reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event.timestamp,
                event.event_type,
                event.symbol,
                event.side,
                event.qty,
                event.confidence,
                str(event.screenshot_path),
                str(event.observation_path),
                event.reason,
            ),
        )
        self.connection.commit()

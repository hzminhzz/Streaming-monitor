from __future__ import annotations

from dataclasses import dataclass

from app.config import InferenceConfig
from app.types import EventType, FrameObservation, Side, StateSnapshot
from inference.rules import infer_event


@dataclass(slots=True)
class StateTransition:
    event_type: EventType
    reason: str


class TradeStateMachine:
    def __init__(self, config: InferenceConfig) -> None:
        self.config = config
        self.snapshot = StateSnapshot()

    def persistence_bonus(self, side: Side) -> float:
        if side == self.snapshot.candidate_side and self.config.persistence_frames > 0:
            return min(1.0, self.snapshot.candidate_count / self.config.persistence_frames)
        return 0.0

    def step(self, observation: FrameObservation, now_ts: float) -> StateTransition | None:
        side = observation.parsed_position.side
        if observation.missing_data or side == "UNKNOWN":
            self.snapshot.missing_count += 1
            if self.snapshot.missing_count >= self.config.max_missing_frames:
                self.snapshot.candidate_side = "UNKNOWN"
                self.snapshot.candidate_count = 0
            return None

        self.snapshot.missing_count = 0
        if side == self.snapshot.candidate_side:
            self.snapshot.candidate_count += 1
        else:
            self.snapshot.candidate_side = side
            self.snapshot.candidate_count = 1

        if self.snapshot.candidate_count < self.config.persistence_frames:
            return None

        if side == self.snapshot.stable_side:
            return None

        event_type = infer_event(self.snapshot.stable_side, side)
        previous_side = self.snapshot.stable_side
        self.snapshot.stable_side = side
        self.snapshot.candidate_count = self.config.persistence_frames

        if event_type is None:
            return None

        if self.snapshot.last_event_type == event_type and self.snapshot.last_event_ts is not None:
            if now_ts - self.snapshot.last_event_ts < self.config.alert_cooldown_seconds:
                return None

        self.snapshot.last_event_type = event_type
        self.snapshot.last_event_ts = now_ts
        return StateTransition(event_type=event_type, reason=f"stable state changed from {previous_side} to {side}")

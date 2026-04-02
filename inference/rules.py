from __future__ import annotations

from app.types import EventType, Side


def infer_event(previous_side: Side, new_side: Side) -> EventType | None:
    if previous_side in {"FLAT", "UNKNOWN"} and new_side == "LONG":
        return "ENTER_LONG"
    if previous_side in {"FLAT", "UNKNOWN"} and new_side == "SHORT":
        return "ENTER_SHORT"
    if previous_side in {"LONG", "SHORT"} and new_side == "FLAT":
        return "EXIT_POSITION"
    return None

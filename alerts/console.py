from __future__ import annotations

from app.types import AlertEvent


class ConsoleAlertSink:
    def send(self, event: AlertEvent) -> None:
        print(
            f"[{event.timestamp}] {event.event_type} symbol={event.symbol} side={event.side} qty={event.qty} "
            f"confidence={event.confidence:.2f} screenshot={event.screenshot_path}"
        )

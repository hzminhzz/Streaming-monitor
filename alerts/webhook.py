from __future__ import annotations

import requests

from app.types import AlertEvent


class DiscordWebhookSink:
    def __init__(self, webhook_url: str) -> None:
        self.webhook_url = webhook_url

    def send(self, event: AlertEvent) -> None:
        payload = {
            "content": (
                f"{event.event_type} | symbol={event.symbol} | side={event.side} | qty={event.qty} | "
                f"confidence={event.confidence:.2f} | screenshot={event.screenshot_path}"
            )
        }
        requests.post(self.webhook_url, json=payload, timeout=10)


class TelegramWebhookSink:
    def __init__(self, webhook_url: str) -> None:
        self.webhook_url = webhook_url

    def send(self, event: AlertEvent) -> None:
        payload = {
            "text": (
                f"{event.event_type}\nsymbol={event.symbol}\nside={event.side}\nqty={event.qty}\n"
                f"confidence={event.confidence:.2f}\nscreenshot={event.screenshot_path}"
            )
        }
        requests.post(self.webhook_url, json=payload, timeout=10)

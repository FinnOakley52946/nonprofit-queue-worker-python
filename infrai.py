"""Small, envelope-aware Infrai queue client used by the worker."""
import os
import time
from typing import Any

import requests


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


class InfraiClient:
    def __init__(self, session: requests.Session | None = None):
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("INFRAI_API_KEY is required")
        self.session = session or requests.Session()
        self.headers = {"Authorization": f"Bearer {key}"}

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        for attempt in range(5):
            response = self.session.request(
                method=method, url=f"{BASE_URL}{path}", json=body,
                headers=self.headers, timeout=30,
            )
            envelope = response.json()
            if response.status_code == 429:
                delay = response.headers.get("Retry-After")
                time.sleep(float(delay) if delay else 2 ** attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            return envelope.get("data") or {}
        raise RuntimeError("queue request did not complete")

    def create_queue(self, name: str, dead_letter_queue: str | None = None, max_retries: int | None = None) -> dict:
        body: dict[str, Any] = {"name": name}
        if dead_letter_queue is not None:
            body["dead_letter_queue"] = dead_letter_queue
        if max_retries is not None:
            body["max_retries"] = max_retries
        return self._request("POST", "/v1/queue/create", body)

    def publish(self, queue: str, payload: dict) -> dict:
        return self._request("POST", "/v1/queue/publish", {"queue": queue, "payload": payload})

    def consume(self, queue: str, max_messages: int = 1, visibility_timeout: int = 30) -> dict:
        return self._request("POST", "/v1/queue/consume", {
            "queue": queue, "max_messages": max_messages, "visibility_timeout": visibility_timeout,
        })

    def ack(self, queue: str, message_id: str) -> dict:
        return self._request("POST", "/v1/queue/ack", {"queue": queue, "message_id": message_id})

    def nack(self, queue: str, message_id: str) -> dict:
        return self._request("POST", "/v1/queue/nack", {"queue": queue, "message_id": message_id})


class QueueNamespace:
    def __init__(self, client: InfraiClient):
        self.client = client

    def create(self, **kwargs: Any) -> dict:
        return self.client.create_queue(**kwargs)

    def publish(self, **kwargs: Any) -> dict:
        return self.client.publish(**kwargs)

    def consume(self, **kwargs: Any) -> dict:
        return self.client.consume(**kwargs)

    def ack(self, **kwargs: Any) -> dict:
        return self.client.ack(**kwargs)

    def nack(self, **kwargs: Any) -> dict:
        return self.client.nack(**kwargs)


class Infrai:
    def __init__(self, client: InfraiClient):
        self.queue = QueueNamespace(client)


def infrai() -> Infrai:
    return Infrai(InfraiClient())

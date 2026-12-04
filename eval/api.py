
"""Call one multimodal chat API at temperature 0. Uses the standard library only."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request


PROVIDERS = {
    "openai": {
        "env": ("OPENAI_API_KEY",),
        "model": "gpt-4o"
    },
    "anthropic": {
        "env": ("ANTHROPIC_API_KEY",),
        "model": "claude-sonnet-4-5"
    },
    "gemini": {
        "env": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "model": "gemini-3.8-flash"
    },
    "compat": {
        "env": ("COMPAT_API_KEY",),
        "model": ""
    },
}


class ImageRejected(RuntimeError):
    """The model refused the screenshot."""


class EmptyResponse(RuntimeError):
    """The model did not return valid text."""


def provider_key(provider: str) -> str | None:
    for name in PROVIDERS[provider]["env"]:
        value = os.environ.get(name)
        if value:
            return value
    return None


def _compat_base() -> str:
    base = os.environ.get(
        "COMPAT_BASE_URL", ""
    ).strip().rstrip("/")

    if base.endswith("/chat/completions"):
        base = base[:-len("/chat/completions")]

    if not base:
        raise RuntimeError("compat needs COMPAT_BASE_URL")

    return base


def compat_endpoint() -> str:
    return _compat_base() + "/chat/completions"


def models_endpoint() -> str:
    return _compat_base() + "/models"


_ROUTER_IDS = frozenset({"openrouter/free"})


def _zero_price(pricing: object) -> bool:
    if not isinstance(pricing, dict) or not pricing:
        return False

    for value in pricing.values():
        try:
            amount = float(value)
        except (TypeError, ValueError):
            return False

        if amount != 0.0:
            return False

    return True


def free_vision_ids(payload: object) -> list[str]:
    rows = payload.get("data") if isinstance(payload, dict) else payload

    if not isinstance(rows, list):
        raise RuntimeError("models response has no data list")

    found = []
    seen = set()

    for row in rows:
        if not isinstance(row, dict):
            continue

        model_id = row.get("id")

        if (
            not isinstance(model_id, str)
            or not model_id
            or model_id in _ROUTER_IDS
            or model_id in seen
        ):
            continue

        architecture = row.get("architecture")

        if not isinstance(architecture, dict):
            architecture = {}

        modalities = architecture.get("input_modalities")

        if not isinstance(modalities, list):
            continue

        if "image" not in modalities:
            continue

        if not _zero_price(row.get("pricing")):
            continue

        seen.add(model_id)
        found.append(model_id)

    return found


def fetch_model_catalog() -> object:
    key = provider_key("compat")

    if not key:
        raise RuntimeError("compat needs COMPAT_API_KEY")

    request = urllib.request.Request(
        models_endpoint(),
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request, timeout=60
        ) as response:
            return json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(
            "utf-8", errors="replace"
        )[:300]

        raise RuntimeError(
            f"compat HTTP {exc.code}: {detail}"
        ) from exc


def rejects_images(status: int, detail: str) -> bool:
    if status not in (400, 415, 422):
        return False

    text = detail.lower()

    return any(
        word in text
        for word in (
            "image",
            "vision",
            "multimodal",
            "image_url",
        )
    )


def request_body(
    provider: str,
    model: str,
    prompt: str,
    image: bytes
) -> dict:

    encoded = base64.standard_b64encode(
        image
    ).decode("ascii")

    if provider in ("openai", "compat"):
        return {
            "model": model,
            "temperature": 0,
            "max_tokens": 8192 if provider == "compat" else 128,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": (
                                    f"data:image/png;base64,{encoded}"
                                )
                            },
                        },
                    ],
                }
            ],
        }

    if provider == "anthropic":
        return {
            "model": model,
            "temperature": 0,
            "max_tokens": 128,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": encoded,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt
                        },
                    ],
                }
            ],
        }

    if provider == "gemini":
        return {
            "generationConfig": {
                "temperature": 0,
                "maxOutputTokens": 128,
            },
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": encoded,
                            }
                        },
                    ]
                }
            ],
        }

    raise RuntimeError(f"unknown provider {provider}")


def response_text(provider: str, payload: dict) -> str:

    if payload.get("error"):
        raise RuntimeError(
            f"API error: {payload['error']}"
        )

    if provider in ("openai", "compat"):

        choices = payload.get("choices")

        if not choices:
            raise EmptyResponse("No choices in API response")

        choice = choices[0]
        message = choice.get("message") or {}
        content = message.get("content")
        finish_reason = choice.get("finish_reason")

        if isinstance(content, str):
            if content.strip():
                return content

        if isinstance(content, list):
            text = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict)
            )

            if text.strip():
                return text

        raise EmptyResponse(
            f"Empty model response. Finish reason: {finish_reason}"
        )

    if provider == "anthropic":

        text = "".join(
            part.get("text", "")
            for part in (payload.get("content") or [])
            if part.get("type") == "text"
        )

        if text.strip():
            return text

        raise EmptyResponse("Anthropic returned empty text")

    if provider == "gemini":

        candidates = payload.get("candidates") or []

        if not candidates:
            raise EmptyResponse("Gemini returned no candidates")

        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []

        visible = [
            part.get("text", "")
            for part in parts
            if not part.get("thought")
        ]

        text = "".join(visible)

        if text.strip():
            return text

        raise EmptyResponse("Gemini returned empty text")

    raise RuntimeError(f"unknown provider {provider}")


def call_model(
    provider: str,
    model: str,
    prompt: str,
    image: bytes,
    timeout: float = 90
) -> str:

    key = provider_key(provider)

    if not key:
        names = ", ".join(PROVIDERS[provider]["env"])
        raise RuntimeError(f"{provider} needs {names}")

    body = request_body(provider, model, prompt, image)

    if provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    elif provider == "compat":
        url = compat_endpoint()

        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    elif provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"

        headers = {
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    else:
        url = (
            "https://generativelanguage.googleapis.com/"
            f"v1beta/models/{model}:generateContent?key={key}"
        )

        headers = {
            "Content-Type": "application/json"
        }

    payload_bytes = json.dumps(body).encode("utf-8")

    wait = 4.0
    last_error = f"{provider} request failed"

    for attempt in range(6):

        request = urllib.request.Request(
            url,
            data=payload_bytes,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=timeout
            ) as response:

                payload = json.loads(
                    response.read().decode("utf-8")
                )

            return response_text(provider, payload)

        except urllib.error.HTTPError as exc:

            detail = exc.read().decode(
                "utf-8", errors="replace"
            )[:300]

            if rejects_images(exc.code, detail):
                raise ImageRejected(
                    f"{model} does not accept images. "
                    f"Server said: {detail}"
                ) from exc

            last_error = (
                f"{provider} HTTP {exc.code}: {detail}"
            )

            retry = (
                exc.code in (429, 500, 502, 503, 504)
                and attempt < 5
            )

        except EmptyResponse as exc:

            last_error = str(exc)
            retry = attempt < 5

        except (
            TimeoutError,
            urllib.error.URLError,
            OSError,
            json.JSONDecodeError,
        ) as exc:

            last_error = f"{provider} request failed: {exc}"
            retry = attempt < 5

        if not retry:
            raise RuntimeError(last_error)

        print(
            f"[Retry {attempt + 1}/5] "
            f"{model}: {last_error}. "
            f"Waiting {wait:.0f} seconds...",
            flush=True,
        )

        time.sleep(wait)
        wait = min(wait * 2, 60)

    raise RuntimeError(last_error)

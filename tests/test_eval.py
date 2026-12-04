"""The scorer counts only strict replies, and API bodies stay at temperature 0."""

import io
import json
import urllib.error

import pytest

from eval.api import (
    ImageRejected,
    call_model,
    compat_endpoint,
    free_vision_ids,
    models_endpoint,
    rejects_images,
    request_body,
    response_text,
)
from eval.manual import read_answer_file
from eval.parse import answers_match, build_prompt, parse_reply
from eval.score import score_models


def _task(ident: str, kind: str, answer, options=None, flaw="low_contrast", difficulty="easy") -> dict:
    return {
        "id": ident,
        "image": f"data/raw/{ident}.png",
        "question": "Question?",
        "options": options,
        "answer": answer,
        "flaw_type": flaw,
        "difficulty": difficulty,
        "format": kind,
    }


def test_strict_parser_rejects_extra_words():
    integer_task = _task("a", "integer", 1)
    yes_task = _task("b", "yes_no", "yes", ["yes", "no"])
    choice_task = _task("c", "multiple_choice", "$48 / month", ["$48 / month", "Sign in"])
    assert parse_reply(integer_task, "1") == (True, 1)
    assert parse_reply(integer_task, "1 flaw")[0] is False
    assert parse_reply(yes_task, "YES") == (True, "yes")
    assert parse_reply(yes_task, "yes.")[0] is False
    assert parse_reply(choice_task, "$48 / month")[0] is True
    assert parse_reply(choice_task, "$48")[0] is False
    assert answers_match(integer_task, 1) is True
    assert answers_match(integer_task, None) is False


def test_prompt_lists_the_options_and_asks_for_the_answer_alone():
    task = _task("c", "multiple_choice", "Text is below 4.5:1 contrast", ["Text is below 4.5:1 contrast", "There is no flaw"])
    prompt = build_prompt(task)
    assert "Reply with the answer alone" in prompt
    assert "Text is below 4.5:1 contrast" in prompt
    assert "There is no flaw" in prompt
    count = _task("a", "integer", 0)
    assert "one integer" in build_prompt(count)


def test_score_needs_two_models_and_ranks_misses():
    tasks = [
        _task("easy-hit", "integer", 1, flaw="low_contrast", difficulty="easy"),
        _task("hard-miss", "yes_no", "no", ["yes", "no"], flaw="none", difficulty="hard"),
        _task("split", "integer", 0, flaw="text_overflow", difficulty="medium"),
    ]
    replies = {
        "ModelA": {
            "easy-hit": {"raw": "1"},
            "hard-miss": {"raw": "yes"},
            "split": {"raw": "0"},
        },
        "ModelB": {
            "easy-hit": {"raw": "1"},
            "hard-miss": {"raw": "There might be a flaw"},
            "split": {"raw": "1"},
        },
    }
    report = score_models(tasks, replies)
    assert report["summary"]["ModelA"]["correct"] == 2
    assert report["summary"]["ModelB"]["correct"] == 1
    assert report["summary"]["ModelA"]["by_flaw"]["none"] == {"correct": 0, "total": 1, "accuracy": 0.0}
    assert report["summary"]["ModelB"]["by_difficulty"]["medium"]["correct"] == 0
    assert [row["id"] for row in report["most_missed"]] == ["hard-miss", "split"]
    with pytest.raises(RuntimeError):
        score_models(tasks, {"ModelA": replies["ModelA"]})


def test_paste_and_csv_import(tmp_path):
    csv_path = tmp_path / "filled.csv"
    csv_path.write_text("id,answer\neasy-hit,1\nhard-miss,\n", encoding="utf-8")
    assert read_answer_file(csv_path) == {"easy-hit": "1", "hard-miss": ""}
    paste_path = tmp_path / "paste.txt"
    paste_path.write_text("# chat paste\nid: easy-hit\n1\nid: split\nanswer: 0\n", encoding="utf-8")
    assert read_answer_file(paste_path) == {"easy-hit": "1", "split": "0"}


def test_api_body_is_temperature_zero_and_hides_the_key():
    body = request_body("openai", "gpt-4o", "Question?", b"png")
    assert body["temperature"] == 0
    assert "api_key" not in json.dumps(body).lower()
    anthropic = request_body("anthropic", "claude-sonnet-4-5", "Question?", b"png")
    gemini = request_body("gemini", "gemini-2.5-flash", "Question?", b"png")
    assert anthropic["temperature"] == 0
    assert gemini["generationConfig"]["temperature"] == 0
    assert response_text("openai", {"choices": [{"message": {"content": "1"}}]}) == "1"
    assert response_text("anthropic", {"content": [{"type": "text", "text": "no"}]}) == "no"
    assert response_text("gemini", {"candidates": [{"content": {"parts": [{"text": "yes"}]}}]}) == "yes"
    thought = {"candidates": [{"content": {"parts": [{"thought": True, "text": "checking"}, {"text": "1"}]}}]}
    assert response_text("gemini", thought) == "1"
    compat = request_body("compat", "local-vlm", "Question?", b"png")
    assert compat["model"] == "local-vlm"
    assert compat["temperature"] == 0
    image_url = compat["messages"][0]["content"][1]["image_url"]["url"]
    assert image_url.startswith("data:image/png;base64,")
    assert response_text("compat", {"choices": [{"message": {"content": "1"}}]}) == "1"


def test_free_vision_ids_skip_paid_text_and_the_free_router():
    payload = {
        "data": [
            {
                "id": "vendor/free-vision",
                "pricing": {"prompt": "0", "completion": "0", "image": "0"},
                "architecture": {"input_modalities": ["text", "image"]},
            },
            {
                "id": "vendor/free-text",
                "pricing": {"prompt": "0", "completion": "0"},
                "architecture": {"input_modalities": ["text"]},
            },
            {
                "id": "vendor/paid-vision",
                "pricing": {"prompt": "0", "completion": "0", "image": "0.01"},
                "architecture": {"input_modalities": ["image"]},
            },
            {
                "id": "openrouter/free",
                "pricing": {"prompt": "0", "completion": "0"},
                "architecture": {"input_modalities": ["text", "image"]},
            },
            {
                "id": "vendor/free-vision",
                "pricing": {"prompt": 0, "completion": 0},
                "architecture": {"input_modalities": ["image"]},
            },
        ]
    }
    assert free_vision_ids(payload) == ["vendor/free-vision"]


def test_models_endpoint_uses_the_compat_base(monkeypatch):
    monkeypatch.setenv("COMPAT_BASE_URL", "https://example.test/v1/chat/completions")
    assert models_endpoint() == "https://example.test/v1/models"
    assert compat_endpoint() == "https://example.test/v1/chat/completions"


def test_compat_endpoint_and_image_rejection(monkeypatch):
    monkeypatch.setenv("COMPAT_BASE_URL", "https://example.test/v1/")
    assert compat_endpoint() == "https://example.test/v1/chat/completions"
    monkeypatch.setenv("COMPAT_BASE_URL", "https://example.test/v1/chat/completions")
    assert compat_endpoint() == "https://example.test/v1/chat/completions"
    assert rejects_images(400, "This model does not support image input")
    assert rejects_images(400, "model not found") is False
    assert rejects_images(429, "image quota") is False

    monkeypatch.setenv("COMPAT_API_KEY", "secret")
    seen = {}
    sleeps = []

    def boom(request, timeout):
        seen["url"] = request.full_url
        seen["auth"] = request.get_header("Authorization")
        seen["body"] = request.data.decode("utf-8")
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "bad",
            hdrs=None,
            fp=io.BytesIO(b'{"error":"does not support images"}'),
        )

    monkeypatch.setattr("eval.api.urllib.request.urlopen", boom)
    monkeypatch.setattr("eval.api.time.sleep", lambda seconds: sleeps.append(seconds))
    with pytest.raises(ImageRejected, match="does not accept images"):
        call_model("compat", "text-only", "Question?", b"png")
    assert seen["url"] == "https://example.test/v1/chat/completions"
    assert seen["auth"] == "Bearer secret"
    assert "data:image/png;base64," in seen["body"]
    assert "secret" not in seen["body"]
    assert sleeps == []

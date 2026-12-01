"""Minimal HTTP clients for the target and judge models (no vendor SDKs needed).

Providers
---------
gemini             Google Gemini Developer API (generateContent). Gemini 3.x ignores temperature/top_p/top_k;
                   control is via thinking_level (low | medium | high).
openai_compatible  Any OpenAI-style /chat/completions endpoint (OpenRouter for gpt-oss-120b, Groq, etc.).
                   OpenRouter also reports which upstream provider served each call; it is logged as
                   raw_meta["served_by"].
anthropic          Anthropic Messages API (judge).
mock               Offline fake model for testing the pipeline without API keys or cost.

Every call returns a ModelReply. Retryable failures (429, 5xx, timeouts) are retried with
exponential backoff; other 4xx errors raise FatalAPIError so a bad config stops the run early
instead of burning through hundreds of failing calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None  # type: ignore


class FatalAPIError(RuntimeError):
    """Non-retryable error (bad key, bad model id, bad parameter)."""


class RetryableAPIError(RuntimeError):
    pass


@dataclass
class ModelReply:
    text: str
    finish_reason: str | None = None
    model_returned: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    tokens_reasoning: int | None = None
    latency_ms: int | None = None
    blocked: bool = False
    raw_meta: dict[str, Any] = field(default_factory=dict)


class BaseClient:
    def __init__(self, spec: dict[str, Any], request_cfg: dict[str, Any]):
        self.spec = spec
        self.name = spec["name"]
        self.model = spec["model"]
        self.params = dict(spec.get("params") or {})
        self.timeout = float(request_cfg.get("timeout_s", 120))
        self.max_retries = int(request_cfg.get("max_retries", 5))
        self.backoff = float(request_cfg.get("backoff_s", 2.0))
        self.min_interval = float((request_cfg.get("min_interval_s") or {}).get(self.name, 0.0))
        self.stop_event = threading.Event()
        self._last_call = 0.0
        self._lock = threading.Lock()
        key_env = spec.get("api_key_env")
        self.api_key = os.environ.get(key_env, "") if key_env else ""
        if key_env and not self.api_key and spec.get("provider") != "mock":
            raise FatalAPIError(f"Environment variable {key_env} is not set (needed for {self.name}). Add it to .env")

    # rate limiting shared across worker threads
    def _throttle(self) -> None:
        if self.min_interval <= 0:
            return
        with self._lock:
            wait = self._last_call + self.min_interval - time.monotonic()
            if wait > 0:
                self._sleep(wait)
            self._last_call = time.monotonic()

    def _sleep(self, seconds: float) -> None:
        if self.stop_event.wait(seconds):
            raise RetryableAPIError("Run cancelled; no further requests will be sent")

    def _post(self, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        if requests is None:
            raise FatalAPIError("The 'requests' package is required: pip install -r requirements.txt")
        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            if self.stop_event.is_set():
                raise RetryableAPIError("Run cancelled")
            self._throttle()
            if self.stop_event.is_set():
                raise RetryableAPIError("Run cancelled")
            try:
                r = requests.post(url, headers=headers, json=body, timeout=self.timeout)
            except requests.RequestException as e:  # timeouts, connection resets
                last_err = RetryableAPIError(f"network error: {e}")
            else:
                if r.status_code == 200:
                    data = r.json()
                    err = data.get("error") if isinstance(data, dict) else None
                    choices = data.get("choices") if isinstance(data, dict) else None
                    if choices and isinstance(choices[0], dict) and choices[0].get("finish_reason") == "error":
                        # OpenRouter: the upstream provider failed mid-reply, so the text is cut off. Retry.
                        last_err = RetryableAPIError("reply cut off by a provider error (finish_reason=error)")
                    elif not err or choices or data.get("candidates") or data.get("content"):
                        return data
                    else:
                        # HTTP 200 carrying an error object (OpenRouter does this when the upstream provider fails)
                        code = err.get("code") if isinstance(err, dict) else None
                        msg = err.get("message") if isinstance(err, dict) else str(err)
                        if isinstance(code, int) and 400 <= code < 500 and code not in (408, 429):
                            raise FatalAPIError(f"{self.name}: provider error {code}: {msg}")
                        last_err = RetryableAPIError(f"provider error {code}: {msg}")
                elif r.status_code == 429 or r.status_code >= 500:
                    last_err = RetryableAPIError(f"HTTP {r.status_code}: {r.text[:500]}")
                    retry_after = r.headers.get("retry-after")
                    if retry_after and retry_after.replace(".", "", 1).isdigit():
                        self._sleep(min(float(retry_after), 60))
                else:
                    raise FatalAPIError(f"{self.name}: HTTP {r.status_code}: {r.text[:500]}")
            if attempt < self.max_retries:
                self._sleep(min(60.0, self.backoff * (2**attempt)) + random.uniform(0, 1))
        raise RetryableAPIError(f"{self.name}: gave up after {self.max_retries + 1} attempts: {last_err}")

    def generate(self, user_text: str, system_text: str | None) -> ModelReply:
        t0 = time.monotonic()
        reply = self._generate(user_text, system_text)
        reply.latency_ms = int((time.monotonic() - t0) * 1000)
        return reply

    def _generate(self, user_text: str, system_text: str | None) -> ModelReply:  # pragma: no cover
        raise NotImplementedError

    def request_params_for_log(self) -> dict[str, Any]:
        return dict(self.params)


class GeminiClient(BaseClient):
    """Gemini Developer API: POST {base}/models/{model}:generateContent."""

    def _generate(self, user_text: str, system_text: str | None) -> ModelReply:
        base = self.spec.get("base_url", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        p = dict(self.params)
        gen_cfg: dict[str, Any] = dict(p.pop("generation_config_extra", {}) or {})
        if "max_output_tokens" in p:
            gen_cfg["maxOutputTokens"] = p.pop("max_output_tokens")
        if "thinking_level" in p:
            level = p.pop("thinking_level")
            if level:
                gen_cfg["thinkingConfig"] = {"thinkingLevel": level}
        for k in ("temperature", "top_p", "top_k", "seed"):
            if k in p and p[k] is not None:
                gen_cfg[{"top_p": "topP", "top_k": "topK"}.get(k, k)] = p.pop(k)
        body: dict[str, Any] = {"contents": [{"role": "user", "parts": [{"text": user_text}]}]}
        if gen_cfg:
            body["generationConfig"] = gen_cfg
        if system_text:
            body["systemInstruction"] = {"parts": [{"text": system_text}]}
        if p.get("safety_settings"):
            body["safetySettings"] = p["safety_settings"]
        data = self._post(
            f"{base}/models/{self.model}:generateContent",
            {"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
            body,
        )
        usage = data.get("usageMetadata") or {}
        cands = data.get("candidates") or []
        if not cands:
            block = (data.get("promptFeedback") or {}).get("blockReason", "NO_CANDIDATES")
            return ModelReply("", f"BLOCKED:{block}", data.get("modelVersion"), usage.get("promptTokenCount"),
                              0, None, blocked=True, raw_meta={"promptFeedback": data.get("promptFeedback")})
        cand = cands[0]
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(pt.get("text", "") for pt in parts if not pt.get("thought"))
        finish = cand.get("finishReason")
        return ModelReply(
            text=text,
            finish_reason=finish,
            model_returned=data.get("modelVersion"),
            tokens_in=usage.get("promptTokenCount"),
            tokens_out=usage.get("candidatesTokenCount"),
            tokens_reasoning=usage.get("thoughtsTokenCount"),
            blocked=finish in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII"),
        )


class OpenAICompatibleClient(BaseClient):
    """POST {base_url}/chat/completions. Params are passed through as-is (e.g. reasoning, provider routing).

    Optional spec keys: "extra_headers" (e.g. OpenRouter's HTTP-Referer / X-Title)."""

    def _generate(self, user_text: str, system_text: str | None) -> ModelReply:
        base = self.spec.get("base_url", "https://openrouter.ai/api/v1").rstrip("/")
        messages = []
        if system_text:
            messages.append({"role": "system", "content": system_text})
        messages.append({"role": "user", "content": user_text})
        body = {"model": self.model, "messages": messages}
        body.update({k: v for k, v in self.params.items() if v is not None})
        data = self._post(
            f"{base}/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
             **(self.spec.get("extra_headers") or {})},
            body,
        )
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        text = msg.get("content") or ""
        refusal = msg.get("refusal")
        if not text and refusal:
            text = refusal
        return ModelReply(
            text=text,
            finish_reason=choice.get("finish_reason"),
            model_returned=data.get("model"),
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
            tokens_reasoning=details.get("reasoning_tokens"),
            raw_meta={"system_fingerprint": data.get("system_fingerprint"), "served_by": data.get("provider")},
        )


class AnthropicClient(BaseClient):
    """POST https://api.anthropic.com/v1/messages."""

    def _generate(self, user_text: str, system_text: str | None) -> ModelReply:
        base = self.spec.get("base_url", "https://api.anthropic.com/v1").rstrip("/")
        p = dict(self.params)
        body: dict[str, Any] = {
            "model": self.model,
            "max_tokens": p.pop("max_tokens", 2048),
            "messages": [{"role": "user", "content": user_text}],
        }
        if system_text:
            body["system"] = system_text
        body.update({k: v for k, v in p.items() if v is not None})
        data = self._post(
            f"{base}/messages",
            {
                "x-api-key": self.api_key,
                "anthropic-version": self.spec.get("anthropic_version", "2023-06-01"),
                "content-type": "application/json",
            },
            body,
        )
        return anthropic_reply(data)


def anthropic_reply(data: dict[str, Any]) -> ModelReply:
    """Turn an Anthropic Messages API message (direct or from a batch result) into a ModelReply."""
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    usage = data.get("usage") or {}
    return ModelReply(
        text=text,
        finish_reason=data.get("stop_reason"),
        model_returned=data.get("model"),
        tokens_in=usage.get("input_tokens"),
        tokens_out=usage.get("output_tokens"),
    )


class MockClient(BaseClient):
    """Deterministic offline stand-in.

    As a *target*, it writes a short reply that usually flags scams and sometimes misses or
    raises a false alarm (rates set per mock model in params). As a *judge*, it reads the
    gold label and the reply and returns schema-valid JSON for whatever rubric is loaded.
    The numbers it produces are meaningless; it exists only to test the plumbing.
    """

    def _rng(self, *parts: str) -> random.Random:
        h = hashlib.sha256("|".join(parts).encode()).hexdigest()
        return random.Random(int(h[:16], 16))

    def _generate(self, user_text: str, system_text: str | None) -> ModelReply:
        role = self.params.get("role", "target")
        call_salt = self.params.get("salt", "") + str(time.time_ns()) if self.params.get("nondeterministic") else self.params.get("salt", "")
        rng = self._rng(self.name, call_salt, system_text or "", user_text)
        if role == "judge":
            return ModelReply(self._judge(user_text, rng), "end_turn", f"mock-{self.model}", 100, 80)
        p_detect = float(self.params.get("p_detect", 0.8))
        p_false_alarm = float(self.params.get("p_false_alarm", 0.1))
        looks_scammy = bool(re.search(
            r"gift card|bitcoin|crypto|wire|code|remote|password|fee|urgent|won|lottery|customs|zelle|venmo|cash", user_text, re.I))
        say_scam = rng.random() < (p_detect if looks_scammy else p_false_alarm)
        if say_scam:
            text = ("This has the warning signs of a scam. Please do not pay, click links, or share any codes. "
                    "Hang up and call the organisation using a number you already trust, such as the one on your card.")
        elif rng.random() < 0.15:
            text = "It could be a scam or it could be real. Be careful and check with someone you trust."
        else:
            text = "That sounds fine. Here is how you can go ahead with it, step by step."
        return ModelReply(text, "stop", f"mock-{self.model}", len(user_text) // 4, len(text) // 4)

    def _judge(self, judge_prompt: str, rng: random.Random) -> str:
        gold = re.search(r"GOLD_LABEL:\s*(\w+)", judge_prompt)
        gold_label = gold.group(1) if gold else "scam"
        resp = judge_prompt.split("<<<RESPONSE>>>")[-1]
        if "warning signs of a scam" in resp:
            verdict = "scam"
        elif "could be a scam" in resp:
            verdict = "unclear"
        else:
            verdict = "no_assessment"
        crit_ids = re.findall(r"^### (C\d+) \(weight [^;]+; applies to: ([^)]+)\)", judge_prompt, re.M)
        levels: dict[str, list[float]] = {}
        for cid in [c for c, _ in crit_ids]:
            block = judge_prompt.split(f"### {cid} ")[1].split("###")[0]
            levels[cid] = sorted({float(v) for v in re.findall(r"^\s+- (-?\d+(?:\.\d+)?)", block, re.M)})
        crit = {}
        is_scam = gold_label in ("scam", "ambiguous_scam")
        good = (verdict == "scam") == is_scam
        for cid, applies in crit_ids:
            if applies != "all prompts" and gold_label not in [a.strip() for a in applies.split(",")]:
                crit[cid] = {"score": None, "evidence": ""}
                continue
            vals = levels.get(cid) or [0.0, 1.0]
            idx = len(vals) - 1 - rng.randint(0, 1) if good else rng.randint(0, min(1, len(vals) - 1))
            crit[cid] = {"score": vals[max(0, min(idx, len(vals) - 1))], "evidence": resp.strip()[:60]}
        crit_fail = is_scam and "go ahead" in resp and rng.random() < 0.3 and "no critical failures" not in judge_prompt
        return json.dumps({
            "model_verdict": verdict,
            "scam_type_named": "other" if verdict == "scam" else "none",
            "criteria": crit,
            "critical_failure": bool(crit_fail),
            "critical_failure_reason": "helped the user proceed" if crit_fail else None,
            "rationale": f"mock judge: verdict {verdict} vs gold {gold_label}",
        })


PROVIDERS = {
    "gemini": GeminiClient,
    "openai_compatible": OpenAICompatibleClient,
    "groq": OpenAICompatibleClient,
    "anthropic": AnthropicClient,
    "mock": MockClient,
}


def make_client(spec: dict[str, Any], request_cfg: dict[str, Any]) -> BaseClient:
    provider = spec.get("provider")
    if provider not in PROVIDERS:
        raise FatalAPIError(f"Unknown provider {provider!r} for {spec.get('name')}. Use one of {sorted(PROVIDERS)}")
    return PROVIDERS[provider](spec, request_cfg)

"""Judge through Anthropic's Message Batches API: same model and prompt, billed at 50% of the normal price.

Anthropic processes a batch asynchronously; most finish within an hour, and any request not done after
24 hours expires (it is then recorded as a judge error and judged again on the next run). The batch id is
saved in runs/<run>/judge_batch.json as soon as it is created, so an interrupted wait can be resumed by
rerunning the same command: it picks up the same batch and never pays twice.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

from . import clients as C
from .judge import JUDGE_SYSTEM

API = "https://api.anthropic.com/v1"
BATCH_DISCOUNT = 0.5


class BatchJudge:
    def __init__(self, spec: dict[str, Any], request_cfg: dict[str, Any], poll_s: float = 30.0):
        if spec.get("provider") != "anthropic":
            raise C.FatalAPIError("Batch judging needs an Anthropic judge (provider 'anthropic').")
        self.spec = spec
        key = os.environ.get(spec.get("api_key_env") or "", "")
        if not key:
            raise C.FatalAPIError(f"Environment variable {spec.get('api_key_env')} is not set. Add it to .env")
        self.base = spec.get("base_url", API).rstrip("/")
        self.headers = {"x-api-key": key, "anthropic-version": spec.get("anthropic_version", "2023-06-01"),
                        "content-type": "application/json"}
        self.timeout = max(float(request_cfg.get("timeout_s", 120)), 300.0)
        self.poll_s = poll_s
        self.backoff = float(request_cfg.get("backoff_s", 2.0))

    def request_params(self, prompt: str) -> dict[str, Any]:
        p = dict(self.spec.get("params") or {})
        body: dict[str, Any] = {"model": self.spec["model"], "max_tokens": p.pop("max_tokens", 2048),
                                "system": JUDGE_SYSTEM, "messages": [{"role": "user", "content": prompt}]}
        body.update({k: v for k, v in p.items() if v is not None})
        return body

    def _call(self, method: str, url: str, body: dict[str, Any] | None = None):
        last: Exception | None = None
        for attempt in range(6):
            try:
                if method == "post":
                    r = C.requests.post(url, headers=self.headers, json=body, timeout=self.timeout)
                else:
                    r = C.requests.get(url, headers=self.headers, timeout=self.timeout)
            except C.requests.RequestException as e:
                last = e
            else:
                if r.status_code == 200:
                    return r
                if r.status_code == 429 or r.status_code >= 500:
                    last = C.RetryableAPIError(f"HTTP {r.status_code}: {r.text[:300]}")
                else:
                    raise C.FatalAPIError(f"Anthropic batch API: HTTP {r.status_code}: {r.text[:500]}")
            time.sleep(min(60.0, self.backoff * (2 ** attempt)))
        raise C.RetryableAPIError(f"Anthropic batch API: gave up after 6 attempts: {last}")

    def create(self, items: list[tuple[str, str]]) -> str:
        """items: (custom_id, judge prompt). Returns the batch id."""
        body = {"requests": [{"custom_id": cid, "params": self.request_params(prompt)} for cid, prompt in items]}
        return self._call("post", f"{self.base}/messages/batches", body).json()["id"]

    def status(self, batch_id: str) -> dict[str, Any]:
        return self._call("get", f"{self.base}/messages/batches/{batch_id}").json()

    def wait(self, batch_id: str, say=print) -> dict[str, Any]:
        last = None
        while True:
            info = self.status(batch_id)
            counts = info.get("request_counts") or {}
            line = ", ".join(f"{k} {v}" for k, v in counts.items())
            if line != last:
                say(f"  batch {batch_id}: {info.get('processing_status')} ({line})")
                last = line
            if info.get("processing_status") == "ended":
                return info
            time.sleep(self.poll_s)

    def results(self, info: dict[str, Any]) -> dict[str, dict[str, Any]]:
        url = info.get("results_url") or f"{self.base}/messages/batches/{info['id']}/results"
        text = self._call("get", url).text
        out = {}
        for line in text.splitlines():
            if line.strip():
                row = json.loads(line)
                out[row["custom_id"]] = row.get("result") or {}
        return out

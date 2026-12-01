"""Config loading, .env loading, JSONL helpers, hashing and run manifests."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import threading
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def project_path(p: str | Path) -> Path:
    """Resolve a path from the config relative to the project root."""
    p = Path(p)
    return p if p.is_absolute() else PROJECT_ROOT / p


def load_env(env_file: str | Path = ".env") -> None:
    """Load KEY=VALUE lines from .env into os.environ (no override)."""
    path = project_path(env_file)
    if not path.exists():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(path, override=False)
        return
    except ImportError:
        pass
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config(path: str | Path) -> dict[str, Any]:
    cfg_path = project_path(path)
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["_config_path"] = str(cfg_path)
    return cfg


def run_dir(cfg: dict[str, Any], run_name: str | None = None, create: bool = False) -> Path:
    """Select a named run, or atomically allocate a new numbered collection run."""
    base = project_path(cfg.get("output_dir", "runs"))
    if create:
        base.mkdir(parents=True, exist_ok=True)
        if run_name:
            if Path(run_name).name != run_name or run_name in (".", ".."):
                raise SystemExit("--run-name must be a folder name, not a path")
            d = base / run_name
            try:
                d.mkdir()
            except FileExistsError:
                raise SystemExit(f"Run {run_name} already exists. Omit --run-name to create a new numbered run.")
            return d
        numbers = [int(p.name[4:]) for p in base.iterdir()
                   if p.name.startswith("run_") and p.name[4:].isdigit()]
        number = max(numbers, default=0) + 1
        while True:
            d = base / f"run_{number}"
            try:
                d.mkdir()
                return d
            except FileExistsError:
                number += 1
    if not run_name:
        raise SystemExit("Choose the experiment explicitly: --run-name run_1 (or another existing run).")
    if Path(run_name).name != run_name or run_name in (".", ".."):
        raise SystemExit("--run-name must be a folder name, not a path")
    d = base / run_name
    if not d.is_dir():
        raise SystemExit(f"Run folder {d} does not exist. Collect replies first, then use the printed --run-name.")
    return d


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(project_path(path), "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit() -> str | None:
    """Commit hash if the project happens to live in a git checkout; else None."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=5
        )
        return out.stdout.strip() or None if out.returncode == 0 else None
    except Exception:
        return None


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}: invalid JSON on line {i}; repair the interrupted tail before continuing") from e
    return rows


class JsonlWriter:
    """Thread-safe append-only JSONL writer (flushes every record, so runs are resumable)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        # Preserve a partial trailing write separately before appending a new record.
        if self.path.exists():
            data = self.path.read_bytes()
            if data and not data.endswith(b"\n"):
                start = data.rfind(b"\n") + 1
                try:
                    json.loads(data[start:])
                except (ValueError, UnicodeDecodeError):
                    backup = self.path.with_name(self.path.name + f".partial.{uuid.uuid4().hex}")
                    backup.write_bytes(data[start:])
                    with open(self.path, "r+b") as f:
                        f.truncate(start)
                        f.flush()
                        os.fsync(f.fileno())
                    print(f"[warn] Recovered interrupted tail; preserved bytes in {backup.name}")
                else:
                    with open(self.path, "ab") as f:
                        f.write(b"\n")
                        f.flush()
                        os.fsync(f.fileno())
        read_jsonl(self.path)  # Corruption in complete lines must never be silently ignored.

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, ensure_ascii=False)
        with self._lock, open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())


def latest_by_key(rows: Iterable[dict[str, Any]], key: str = "key") -> dict[str, dict[str, Any]]:
    """Keep the last record per key (later attempts supersede earlier ones)."""
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        out[r[key]] = r
    return out


def write_json(path: str | Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(path, json.dumps(obj, indent=2, ensure_ascii=False))


def write_text_atomic(path: str | Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def environment_info() -> dict[str, Any]:
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": git_commit(),
    }


def iter_progress(items: list[Any], label: str) -> Iterator[Any]:
    """Minimal progress printing without a tqdm dependency."""
    n = len(items)
    step = max(1, n // 20)
    for i, item in enumerate(items, 1):
        if i == 1 or i % step == 0 or i == n:
            print(f"  {label}: {i}/{n}", flush=True)
        yield item

"""
SPECTRA trace emitter for TaskWeaver sink instrumentation.

Emits JSONL events to a configurable path. Controlled by env vars:
  - SPECTRA_TRACE_ENABLED: "1" to enable, "0" to disable (default "1")
  - SPECTRA_TRACE_PATH: output file path (default "./spectra_traces.jsonl")

Thread-safe append-only writer.
"""

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict

_LOCK = threading.Lock()
_TRACE_PATH = Path(os.environ.get("SPECTRA_TRACE_PATH", "./spectra_traces.jsonl"))
_ENABLED = os.environ.get("SPECTRA_TRACE_ENABLED", "1") == "1"


def trace_emit(event: Dict[str, Any]) -> None:
    """Append a single trace event as one JSON line. Safe to call concurrently."""
    if not _ENABLED:
        return
    try:
        with _LOCK:
            _TRACE_PATH.parent.mkdir(parents=True, exist_ok=True)
            with _TRACE_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
    except Exception:
        # never let tracing break execution
        pass
"""Tamper-evident, hash-chained audit log (privacy-by-design / 'immutable audit log').

Each entry stores the SHA-256 of (index | timestamp | payload | previous hash).
Altering or deleting any past entry breaks every later hash, which ``verify``
detects. This is tamper-EVIDENT (not blockchain consensus) and is the simple,
dependency-free way to deliver the audit-log requirement.
"""
from __future__ import annotations

import hashlib
import json

GENESIS = "0" * 64


def entry_hash(index: int, ts: str, payload: dict | str, prev_hash: str) -> str:
    body = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{index}|{ts}|{body}|{prev_hash}".encode()).hexdigest()


def verify(entries: list[dict]) -> dict:
    """entries: ordered dicts with index, ts, payload (dict|str), prev_hash, hash."""
    prev = GENESIS
    for e in entries:
        if e["prev_hash"] != prev or entry_hash(e["index"], e["ts"], e["payload"], e["prev_hash"]) != e["hash"]:
            return {"ok": False, "first_bad_index": e["index"], "checked": len(entries)}
        prev = e["hash"]
    return {"ok": True, "first_bad_index": None, "checked": len(entries)}

#!/usr/bin/env python3
"""Validate datasets.yaml against the repo schema.

Run:  python scripts/validate.py
Exit code 0 = valid, 1 = errors found. CI runs this on every PR.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "datasets.yaml"

REQUIRED = [
    "id", "name", "hours", "task", "speech_type", "domain", "sample_rate",
    "labels", "license", "commercial_ok", "access", "url", "hf", "paper",
    "year", "verified", "notes",
]
OPTIONAL = ["hours_unlabeled"]

TASKS = {"asr", "tts", "s2tt", "speaker-id", "ser", "dialect-id", "diarization"}
SPEECH_TYPES = {
    "read", "spontaneous", "conversational", "audiobook",
    "broadcast", "mixed", "synthesized",
}
LABELS = {"human", "pseudo", "mixed", "none", None}
ACCESS = {"open", "registration", "request"}

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def validate() -> list[str]:
    errors: list[str] = []
    data = yaml.safe_load(DATA_FILE.read_text(encoding="utf-8"))

    if not isinstance(data, dict) or "datasets" not in data:
        return ["datasets.yaml must be a mapping with a top-level `datasets:` key"]

    entries = data["datasets"]
    seen_ids: set[str] = set()

    for i, e in enumerate(entries):
        tag = f"[{i}] {e.get('id', '<no id>')}"

        missing = [k for k in REQUIRED if k not in e]
        if missing:
            errors.append(f"{tag}: missing keys: {', '.join(missing)}")

        unknown = [k for k in e if k not in REQUIRED + OPTIONAL]
        if unknown:
            errors.append(f"{tag}: unknown keys: {', '.join(unknown)}")

        ds_id = e.get("id", "")
        if not ID_RE.match(str(ds_id)):
            errors.append(f"{tag}: id must match [a-z0-9-]+")
        if ds_id in seen_ids:
            errors.append(f"{tag}: duplicate id")
        seen_ids.add(ds_id)

        tasks = e.get("task") or []
        if not isinstance(tasks, list) or not tasks:
            errors.append(f"{tag}: `task` must be a non-empty list")
        else:
            bad = set(tasks) - TASKS
            if bad:
                errors.append(f"{tag}: unknown task(s): {', '.join(sorted(bad))}")

        if e.get("speech_type") not in SPEECH_TYPES:
            errors.append(f"{tag}: speech_type must be one of {sorted(SPEECH_TYPES)}")
        if e.get("labels") not in LABELS:
            errors.append(f"{tag}: labels must be one of {sorted(x for x in LABELS if x)}")
        if e.get("access") not in ACCESS:
            errors.append(f"{tag}: access must be one of {sorted(ACCESS)}")

        for key in ("hours", "hours_unlabeled"):
            v = e.get(key)
            if v is not None and not isinstance(v, (int, float)):
                errors.append(f"{tag}: {key} must be a number or null")

        if e.get("commercial_ok") not in (True, False, None):
            errors.append(f"{tag}: commercial_ok must be true, false, or null")
        if not isinstance(e.get("verified"), bool):
            errors.append(f"{tag}: verified must be true or false")

        year = e.get("year")
        if not isinstance(year, int) or not (1990 <= year <= 2100):
            errors.append(f"{tag}: year must be a sensible integer")

        url = e.get("url") or ""
        if not str(url).startswith("http"):
            errors.append(f"{tag}: url must be an absolute http(s) link")

        notes = (e.get("notes") or "").strip()
        if len(notes) < 40:
            errors.append(f"{tag}: notes too short — say something a practitioner needs")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print(f"❌ {len(errors)} problem(s) in datasets.yaml:\n")
        for err in errors:
            print(f"  - {err}")
        return 1

    data = yaml.safe_load(DATA_FILE.read_text(encoding="utf-8"))
    n = len(data["datasets"])
    verified = sum(1 for e in data["datasets"] if e["verified"])
    print(f"✅ datasets.yaml is valid — {n} entries ({verified} verified, {n - verified} need confirmation)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

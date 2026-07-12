#!/usr/bin/env python3
"""Regenerate the tables in README.md from datasets.yaml.

The script replaces everything between the AUTOGEN markers, so hand-written prose
outside the markers is preserved.

Run:  python scripts/gen_readme.py
      python scripts/gen_readme.py --check   # CI: fail if README is stale
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "datasets.yaml"
README = ROOT / "README.md"

START = "<!-- AUTOGEN:START — edit datasets.yaml, then run scripts/gen_readme.py -->"
END = "<!-- AUTOGEN:END -->"

SECTIONS = [
    ("Large-scale general ASR", ["gigaspeech2-vi", "phoaudiobook", "vietspeech",
                                 "vivoice", "viet-bud500", "yodas-vi", "lsvsc"]),
    ("Conversational / spontaneous", ["vietsuperspeech"]),
    ("Read / studio speech (clean baselines)", ["vivos", "fosd", "infore",
                                                "fleurs-vi", "common-voice-vi"]),
    ("Domain-specific & shared tasks", ["vietmed", "vlsp2020-asr", "vlsp2021-asr",
                                        "vlsp2023-asr", "vlsp2025-asr-ser"]),
    ("Speech translation", ["phost"]),
    ("Dialect, speaker & paralinguistics", ["vimd", "vietnam-celeb", "visec"]),
    ("TTS-oriented", ["viet-tts-dataset"]),
]

ACCESS_ICON = {"open": "🟢 open", "registration": "🟡 register", "request": "🟠 request"}
LABEL_ICON = {"human": "human", "pseudo": "⚠️ pseudo", "mixed": "mixed", "none": "—"}


def fmt_hours(e: dict) -> str:
    h, hu = e.get("hours"), e.get("hours_unlabeled")
    if h is None and hu is None:
        return "?"
    parts = []
    if h is not None:
        parts.append(f"{h:g}h")
    if hu is not None:
        parts.append(f"+{hu:g}h unlab.")
    return " ".join(parts)


def fmt_commercial(e: dict) -> str:
    return {True: "✅", False: "❌", None: "❓"}[e["commercial_ok"]]


def fmt_name(e: dict) -> str:
    name = f"[{e['name']}]({e['url']})"
    if not e["verified"]:
        name += " ¹"
    return name


def build() -> str:
    data = yaml.safe_load(DATA_FILE.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in data["datasets"]}

    listed = {i for _, ids in SECTIONS for i in ids}
    missing = set(by_id) - listed
    if missing:
        raise SystemExit(
            f"❌ Entries not assigned to a README section: {', '.join(sorted(missing))}\n"
            f"   Add them to SECTIONS in scripts/gen_readme.py."
        )

    total = sum(e["hours"] or 0 for e in by_id.values())
    lines: list[str] = [
        START,
        "",
        f"**{len(by_id)} datasets — roughly {total:,.0f} labeled hours catalogued.**",
        "",
        "Legend: **Comm.** = usable commercially (✅ yes / ❌ no / ❓ unclear — always read the "
        "licence yourself). **Labels** ⚠️ pseudo = machine-generated transcripts, expect "
        "systematic errors. ¹ = figures come from a secondary source and need confirming "
        "([help wanted](CONTRIBUTING.md)).",
        "",
    ]

    for title, ids in SECTIONS:
        lines += [
            f"### {title}",
            "",
            "| Dataset | Hours | Type | Domain | Labels | Licence | Comm. | Access |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for ds_id in ids:
            e = by_id[ds_id]
            lines.append(
                f"| {fmt_name(e)} | {fmt_hours(e)} | {e['speech_type']} | {e['domain']} "
                f"| {LABEL_ICON.get(e['labels'], '—')} | {e['license']} "
                f"| {fmt_commercial(e)} | {ACCESS_ICON[e['access']]} |"
            )
        lines.append("")

    lines += [
        "### Notes on each dataset",
        "",
        "The table is deliberately terse. The caveats are where the value is —"
        " read these before you download 100 GB.",
        "",
    ]
    for title, ids in SECTIONS:
        for ds_id in ids:
            e = by_id[ds_id]
            note = " ".join((e["notes"] or "").split())
            hf = f" · `{e['hf']}`" if e["hf"] else ""
            paper = f" · [paper]({e['paper']})" if e["paper"] else ""
            lines.append(f"- **{e['name']}** ({e['year']}){hf}{paper}  \n  {note}")
    lines += ["", END]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true",
                        help="fail if README.md is out of date (used in CI)")
    args = parser.parse_args()

    block = build()
    text = README.read_text(encoding="utf-8")

    if START not in text or END not in text:
        raise SystemExit("❌ README.md is missing the AUTOGEN markers.")

    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new_text = head + block + tail

    if args.check:
        if new_text != text:
            print("❌ README.md is stale. Run: python scripts/gen_readme.py")
            return 1
        print("✅ README.md is up to date with datasets.yaml")
        return 0

    README.write_text(new_text, encoding="utf-8")
    print("✅ README.md regenerated from datasets.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())

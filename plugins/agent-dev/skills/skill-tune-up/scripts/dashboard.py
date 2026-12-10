#!/usr/bin/env python3
"""dashboard.py — render skill-tune-up findings as one self-contained HTML file.

Why a script: the page has the same layout for every skill, so the model writes only the
findings as JSON and this script writes the HTML. The page then looks the same on every
run, and the model spends no tokens on markup.

Requires: Python 3.9+, stdlib only. The page loads nothing from the network.

Usage:
  dashboard.py FINDINGS.json OUT.html   write the dashboard (FINDINGS may be - for stdin)
  dashboard.py --example                print an example FINDINGS.json and exit

Finding ids are <pass>.<row>, counted from 1: "2.3" is the third row of eval_cost.
Text in backticks renders as code. All text is HTML-escaped.

Exit codes: 0 written, 2 bad input (the message names the key to fix).
"""

import html
import json
import re
import sys

PASSES = [
    ("determinism", "1. Determinism", ["where", "change", "why", "size"]),
    ("eval_cost", "2. Eval cost and determinism", ["where", "change", "why", "size"]),
    ("real_world", "3. Evals with no real-world use case", ["eval", "problem", "fix"]),
]
HEADS = {"where": "Where", "change": "Change", "why": "Why", "size": "Size", "eval": "Eval", "problem": "Problem", "fix": "Rewrite or remove"}
EXAMPLE = {
    "skill": "my-skill",
    "read": "SKILL.md (120 lines), 1 script, 2 references, 6 evals with 30 assertions (18 graded by a program, 12 by a model).",
    "determinism": [{"where": "Step 3: \"format as needed\"", "change": "Name the formatter and its flags.", "why": "Each run picks its own.", "size": "S"}],
    "eval_cost": [{"where": "e2, assertion 4", "change": "Grade the `image:` key with a script.", "why": "A program never flips its verdict.", "size": "M"}],
    "real_world": [{"eval": "e5 `quiz-flags`", "problem": "The prompt is a quiz.", "fix": "Rewrite: \"our build is slow, fix the Dockerfile\" with a real Dockerfile."}],
    "notes": {"determinism": "The done-when list is already checked by one command."},
    "do_first": ["3.1", "1.1", "2.1"],
}
CSS = """
:root{color-scheme:light dark;--bg:#fff;--fg:#1c1c1c;--mut:#666;--line:#ddd;--card:#f6f6f6;--acc:#db631b}
@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--mut:#aaa;--line:#333;--card:#222}}
body{font:15px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--fg);max-width:1100px;margin:2rem auto;padding:0 1rem}
h1{margin:0 0 .25rem}h2{margin:2rem 0 .5rem;border-bottom:2px solid var(--acc);padding-bottom:.25rem}
.read,.note{color:var(--mut)}.tiles{display:flex;gap:.75rem;flex-wrap:wrap;margin:1rem 0}
.tile{background:var(--card);border-radius:8px;padding:.6rem 1rem;min-width:6rem}.tile b{display:block;font-size:1.6rem}
table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid var(--line);padding:.5rem;text-align:left;vertical-align:top}
th{font-size:.8rem;text-transform:uppercase;color:var(--mut)}td.id{white-space:nowrap;color:var(--mut)}
code{background:var(--card);padding:0 .25rem;border-radius:4px;font-size:.9em}
.size{font-weight:700;border-radius:4px;padding:0 .45rem;color:#fff}.S{background:#2e8540}.M{background:#b8860b}.L{background:#b3261e}
ol.first li{margin:.4rem 0}a{color:var(--acc)}
"""


def fail(message):
    print(f"dashboard.py: {message}", file=sys.stderr)
    sys.exit(2)


def text(value):
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(str(value)))


def render(data):
    for key in ("skill", "read", "do_first"):
        if key not in data:
            fail(f"missing key {key!r}; run --example for the shape")
    rows, sections, sizes = {}, [], {"S": 0, "M": 0, "L": 0}
    for number, (key, title, columns) in enumerate(PASSES, 1):
        findings = data.get(key)
        if not isinstance(findings, list):
            fail(f"{key!r} must be a list (use [] when the pass found nothing)")
        body = []
        for index, finding in enumerate(findings, 1):
            missing = [c for c in columns if not finding.get(c)]
            if missing:
                fail(f"{key}[{index - 1}] is missing {missing}")
            if "size" in columns:
                if finding["size"] not in sizes:
                    fail(f"{key}[{index - 1}].size must be S, M, or L")
                sizes[finding["size"]] += 1
            ident = f"{number}.{index}"
            rows[ident] = finding
            cells = "".join(
                f'<td><span class="size {finding[c]}">{finding[c]}</span></td>' if c == "size" else f"<td>{text(finding[c])}</td>"
                for c in columns
            )
            body.append(f'<tr id="f{ident}"><td class="id">{ident}</td>{cells}</tr>')
        head = "<th>#</th>" + "".join(f"<th>{HEADS[c]}</th>" for c in columns)
        table = f"<table><tr>{head}</tr>{''.join(body)}</table>" if body else "<p>None found.</p>"
        note = data.get("notes", {}).get(key)
        sections.append(f"<h2>{title}</h2>{table}" + (f'<p class="note">{text(note)}</p>' if note else ""))
    first = []
    for ident in data["do_first"]:
        if ident not in rows:
            fail(f"do_first names {ident!r}, which is not a finding id; ids here are {sorted(rows)}")
        finding = rows[ident]
        label = finding.get("change") or finding["fix"]
        first.append(f'<li><a href="#f{ident}">{ident}</a> {text(finding.get("where") or finding["eval"])}: {text(label)}</li>')
    tiles = [("Findings", len(rows)), ("Small", sizes["S"]), ("Medium", sizes["M"]), ("Large", sizes["L"]), ("Evals flagged", len(data["real_world"]))]
    tile_html = "".join(f'<div class="tile"><b>{count}</b>{name}</div>' for name, count in tiles)
    skill = html.escape(str(data["skill"]))
    return (
        f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Tune-up: {skill}</title><style>{CSS}</style>"
        f'<h1>Tune-up: {skill}</h1><p class="read">{text(data["read"])}</p><div class="tiles">{tile_html}</div>'
        f'<h2>Do first</h2><ol class="first">{"".join(first)}</ol>{"".join(sections)}</html>\n'
    )


def main(argv):
    if argv == ["--example"]:
        print(json.dumps(EXAMPLE, indent=2))
        return
    if len(argv) != 2 or argv[0].startswith("--"):
        sys.exit(__doc__.strip() if argv in (["--help"], ["-h"]) else "usage: dashboard.py FINDINGS.json OUT.html | --example | --help")
    try:
        data = json.load(sys.stdin if argv[0] == "-" else open(argv[0], encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail(f"cannot read {argv[0]}: {error}")
    page = render(data)
    with open(argv[1], "w", encoding="utf-8") as out:
        out.write(page)
    print(f"wrote {argv[1]}")


if __name__ == "__main__":
    main(sys.argv[1:])

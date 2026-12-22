#!/usr/bin/env python3
"""Rebuild the auto section of README.md from progress.csv and labs/*/README.md."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
START, END = "<!-- AUTO:START -->", "<!-- AUTO:END -->"


def cell(text):
    return " ".join(text.split()).replace("|", "\\|")


def section(text, name):
    """First paragraph under a '## name' heading."""
    m = re.search(rf"^## {name}[ \t]*\n+(.*?)(?=\n\s*\n|\n## |\Z)", text, re.M | re.S)
    return cell(m.group(1)) if m else ""


def progress():
    with open(ROOT / "progress.csv", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("Lab topic") or "").strip()]
    if not rows:
        raise SystemExit("progress.csv has no labs; check the column names")
    areas = {}
    for r in rows:
        done = (r["Status"] or "").strip().lower() == "done"
        a = areas.setdefault(r["Area"].strip(), [0, 0])
        a[0] += done
        a[1] += 1
    total = sum(a[0] for a in areas.values())
    out = ["## Progress", "",
           f"**Labs completed: {total} / {len(rows)} ({total * 100 // len(rows)}%)**", "",
           "| Area | Done |", "| --- | --- |"]
    out += [f"| {cell(n)} | {d} / {t} |" for n, (d, t) in areas.items()]
    return out


def labs():
    found = []
    for path in (ROOT / "labs").glob("*/README.md"):
        text = path.read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", text, re.M)
        date = re.search(r"^Date:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
        if not (title and date):
            print(f"skipped {path.parent.name}: needs a '# title' and a 'Date: YYYY-MM-DD' line")
            continue
        found.append({
            "date": date.group(1),
            "link": f"[{cell(title.group(1))}](labs/{path.parent.name}/README.md)",
            "problem": section(text, "Ticket"),
            "cause": section(text, "Root cause"),
            "learned": section(text, "What I learned"),
            "featured": bool(re.search(r"^Featured:\s*yes", text, re.M | re.I)),
        })
    return sorted(found, key=lambda lab: (lab["date"], lab["link"]), reverse=True)


def main():
    all_labs = labs()
    out = progress()
    out += ["", "## Featured troubleshooting stories", "",
            "| Lab | Problem | Root cause |", "| --- | --- | --- |"]
    out += [f"| {x['link']} | {x['problem']} | {x['cause']} |" for x in all_labs if x["featured"]]
    out += ["", "## Latest labs", "",
            "| Date | Lab | What I learned |", "| --- | --- | --- |"]
    out += [f"| {x['date']} | {x['link']} | {x['learned']} |" for x in all_labs[:5]]

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit("README.md is missing the AUTO markers")
    head, rest = text.split(START, 1)
    tail = rest.split(END, 1)[1]
    readme.write_text(f"{head}{START}\n" + "\n".join(out) + f"\n{END}{tail}", encoding="utf-8")


if __name__ == "__main__":
    main()

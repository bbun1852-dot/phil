#!/usr/bin/env python3
"""Speaker-only word counts over transcript pages (read-only, moves no probability).

Usage: python3 strategy/tools/wordcount.py --speaker TRUMP --terms "a;b|c;d" URL [URL ...]
  terms are split on ';', alternatives inside a term on '|', all matched case-insensitively
  at a word start ('chemical weapon' also counts 'chemical weapons').

Why (cycle 2027-01-02 08Z): word markets resolve on what the SPEAKER says, and the playbook
asks for speaker-only counts from consecutive transcripts (2026-09-16, 2026-10-21 notes).
Prints, per page: speaker labels seen (check them), speaker words, and count per term.
If no label matches, it prints whole-page counts and says so; do not use those as a base.
Pages are fetched in parallel, 25 s each at most.
"""
import argparse
import collections
import html
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (compatible; paper-trader-research)"
BLOCK = re.compile(r"</?(?:p|br|div|li|h[1-6]|tr|td)\b[^>]*>", re.I)
# govinfo prints "The President. text", "Q. text", "Secretary Hegseth. text".
GOVLABEL = re.compile(r"^\s*(Q|The President|(?:Secretary|Vice President|General|Gen|Director|Chairman|Deputy)"
                      r"[A-Za-z .,'-]{0,60}?)\.\s")
LABEL = re.compile(r"^\s*((?:[A-Z][\w.'’-]*\s*){1,6}(?:\([^)]{0,12}\))?)\s*[:(]")


def fetch(url):
    out = subprocess.run(["curl", "-sL", "--max-time", "25", "-A", UA, url],
                         capture_output=True, timeout=30)
    return out.stdout.decode("utf-8", "replace")


def lines_of(page):
    page = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", page)
    text = html.unescape(re.sub(r"<[^>]+>", "", BLOCK.sub("\n", page)))
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def report(url, speaker, terms):
    try:
        lines = lines_of(fetch(url))
    except Exception as e:  # network or timeout
        return f"{url}\n  ERROR {e}"
    labels, mine, current = collections.Counter(), [], None
    for ln in lines:
        m = GOVLABEL.match(ln) or LABEL.match(ln)
        if m and len(m.group(1)) < 70:
            current = m.group(1).strip()
            labels[current] += 1
            ln = ln[m.end(1):]
        if current and re.search(speaker, current, re.I):
            mine.append(ln)
    scope = "speaker-only"
    if not mine:
        mine, scope = lines, "WHOLE PAGE, no label matched"
    text = " ".join(mine)
    res = [f"{url}", f"  {scope}; words {len(text.split())}; labels {labels.most_common(8)}"]
    for t in terms:
        # A trailing '$' asks for the whole word, so 'hell$' does not count 'hello'.
        alts = [a.strip() for a in t.split("|")]
        pat = r"\b(?:" + "|".join(re.escape(a[:-1]) + r"\b" if a.endswith("$") else re.escape(a)
                                  for a in alts) + ")"
        res.append(f"  {len(re.findall(pat, text, re.I)):4d}  {t}")
    return "\n".join(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--speaker", required=True)
    ap.add_argument("--terms", required=True)
    ap.add_argument("urls", nargs="+")
    a = ap.parse_args()
    terms = [t for t in a.terms.split(";") if t.strip()]
    with ThreadPoolExecutor(6) as ex:
        for block in ex.map(lambda u: report(u, a.speaker, terms), a.urls):
            print(block)


if __name__ == "__main__":
    main()

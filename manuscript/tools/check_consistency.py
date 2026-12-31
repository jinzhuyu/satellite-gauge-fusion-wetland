"""Automated consistency checks for the manuscript.

1. Every \\val{key} used in main.tex, sections/*.tex and supplementary.tex is defined in macros.tex.
2. Every macro value equals the displayed value recorded in audit/numerical_claims.csv (single source of truth).
3. Every claim key is unique.
4. Every \\includegraphics and \\input target exists.
5. Language rules: banned words/phrases (style guide) and forbidden references to the project history or tools
   in the scientific text (the proposed AI-use declaration in 08_declarations.tex is exempt for tool names).
6. Bare numbers in the text that are not produced by \\val are listed for manual review (audit/hardcoded_numbers.txt).
7. Citation keys used in the text exist in main.bib.
Exit code 1 if any of checks 1-5 or 7 fails.
"""
import re, sys, pathlib
import pandas as pd

M = pathlib.Path(__file__).resolve().parents[1]
files = [M / "main.tex", M / "supplementary.tex", M / "highlights.tex"] + sorted((M / "sections").glob("*.tex"))
macros = dict(re.findall(r"\\csname val@(.+?)\\endcsname\{(.*?)\}\n", (M / "macros.tex").read_text(encoding="utf-8")))
claims = pd.read_csv(M / "audit" / "numerical_claims.csv", dtype=str)
fail = []

used = {}
for f in files:
    for k in re.findall(r"\\val\{([^}]+)\}", f.read_text(encoding="utf-8")):
        used.setdefault(k, set()).add(f.name)
missing = sorted(k for k in used if k not in macros)
if missing:
    fail.append(f"undefined \\val keys: {missing}")

dup = claims.key[claims.key.duplicated()].tolist()
if dup:
    fail.append(f"duplicate claim keys: {dup}")
cl = claims.drop_duplicates("key").set_index("key")
norm = lambda s: str(s).replace("$-$", "-").replace("\u2212", "-").strip()
mism = [(k, v, cl.loc[k, "value"]) for k, v in macros.items() if k in cl.index and norm(cl.loc[k, "value"]) != norm(v)]
if mism:
    fail.append(f"macro/claims mismatches: {mism[:10]}")
nosrc = [k for k in macros if k not in cl.index]
if nosrc:
    fail.append(f"macros without a claims record: {nosrc[:10]}")

for f in files:
    t = f.read_text(encoding="utf-8")
    for g in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", t):
        if not any((M / d / (g + ext)).exists() for d in ("figures", "figures/supp") for ext in ("", ".pdf", ".png")):
            fail.append(f"{f.name}: missing figure {g}")
    for g in re.findall(r"\\input\{([^}]+)\}", t):
        if not ((M / g).exists() or (M / (g + ".tex")).exists()):
            fail.append(f"{f.name}: missing input {g}")

BANNED = [r"\bnovel\b", r"(?<!cluster-)\brobust(ly|ness)?\b", r"\bunderscores?\b", r"\btaken together\b", r"\brather than\b",
          r"\bnot only\b", r"\bdelve", r"\bcrucial\b", r"\bpivotal\b", r"\bgroundbreaking\b"]
HISTORY = [r"\bphase\s*[0-9]", r"\bphase[- ]?(one|two|three|four|five)\b", r"\bclaude\b", r"\bchatgpt\b", r"\bcommit(s|ted)?\b",
           r"\bprompt\b", r"\brepository history\b", r"\bsuperseded\b"]
for f in files:
    t = re.sub(r"(?m)(?<!\\)%.*$", "", f.read_text(encoding="utf-8"))
    for p in BANNED:
        for m in re.finditer(p, t, re.I):
            fail.append(f"{f.name}: banned phrase '{m.group(0)}'")
    if f.name != "08_declarations.tex":
        for p in HISTORY:
            for m in re.finditer(p, t, re.I):
                fail.append(f"{f.name}: project-history reference '{m.group(0)}'")

bib = set(re.findall(r"@\w+\{([^,]+),", (M / "main.bib").read_text(encoding="utf-8")))
for f in files:
    for c in re.findall(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{([^}]+)\}", f.read_text(encoding="utf-8")):
        for k in c.split(","):
            if k.strip() not in bib:
                fail.append(f"{f.name}: citation {k.strip()} not in main.bib")

hard = []
for f in sorted((M / "sections").glob("*.tex")):
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        s = re.sub(r"\\val\{[^}]+\}|\\(ref|label|cite[pt]?|eqref|input|includegraphics)(\[[^\]]*\])*\{[^}]+\}|\$[^$]*\$", " ", line)
        for m in re.finditer(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", s):
            hard.append(f"{f.name}:{i}: {m.group(0)} | {s[max(0, m.start() - 40):m.end() + 30].strip()}")
(M / "audit" / "hardcoded_numbers.txt").write_text("\n".join(hard), encoding="utf-8")

print(f"\\val keys used: {len(used)}; macros: {len(macros)}; claims: {len(claims)}; bare numbers for review: {len(hard)}")
if fail:
    print("FAILURES:"); [print("  " + x) for x in fail]; sys.exit(1)
print("all checks passed")

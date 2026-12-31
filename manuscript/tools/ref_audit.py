"""Reference audit helper.

1. Parses main.bib (key, DOI, title, year) and the citation contexts of every key in sections/*.tex.
2. Fetches the OpenAlex record of every DOI (title, year, abstract) into audit/openalex_cache.json.
3. Writes audit/reference_contexts.json (for manual review) and flags keys cited but not in main.bib,
   entries never cited, and title mismatches between Crossref (main.bib) and OpenAlex.

The manual support judgements are kept in audit/reference_support.csv and merged into
audit/reference_verification.csv by this script.
"""
import json, re, pathlib, time, urllib.request, urllib.parse, difflib
import pandas as pd

M = pathlib.Path(__file__).resolve().parents[1]
AUD = M / "audit"
bib = (M / "main.bib").read_text(encoding="utf-8")
ents = {}
for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", bib, re.S):
    body = m.group(3)
    g = lambda f: (re.search(rf"\b{f} = \{{(.*?)\}},?\n", body, re.S) or [None, ""])[1]
    ents[m.group(2)] = dict(type=m.group(1), doi=g("doi"), title=re.sub(r"[{}]", "", g("title")), year=g("year"),
                            journal=g("journal") or g("booktitle") or g("publisher"))

ctx = {k: [] for k in ents}
cited = set()
for f in sorted((M / "sections").glob("*.tex")):
    txt = f.read_text(encoding="utf-8")
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", txt):
        for c in re.finditer(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{([^}]+)\}", s):
            for k in c.group(1).split(","):
                k = k.strip(); cited.add(k)
                if k in ctx:
                    ctx[k].append(f"{f.stem}: " + re.sub(r"\s+", " ", s.strip())[:600])

cache_f = AUD / "openalex_cache.json"
cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
for k, e in ents.items():
    d = e["doi"].lower()
    if not d or d in cache:
        continue
    url = "https://api.openalex.org/works/doi:" + urllib.parse.quote(d, safe="/")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "reference-audit-script"}), timeout=30) as r:
            w = json.load(r)
        inv = w.get("abstract_inverted_index") or {}
        pos = sorted((p, t) for t, ps in inv.items() for p in ps)
        cache[d] = dict(title=w.get("title"), year=w.get("publication_year"), abstract=" ".join(t for _, t in pos),
                        cited_by=w.get("cited_by_count"), id=w.get("id"))
    except Exception as ex:  # record the failure; do not invent metadata
        cache[d] = dict(error=str(ex))
    time.sleep(0.15)
cache_f.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")

rows, review = [], {}
for k, e in ents.items():
    oa = cache.get(e["doi"].lower(), {}) if e["doi"] else {}
    sim = difflib.SequenceMatcher(None, e["title"].lower(), (oa.get("title") or "").lower()).ratio() if oa.get("title") else None
    rows.append(dict(key=k, type=e["type"], year=e["year"], doi=e["doi"], title=e["title"], venue=e["journal"],
                     crossref_metadata="yes" if e["doi"] else "n/a (no DOI)",
                     openalex_found="yes" if oa.get("title") else ("error" if oa.get("error") else "n/a"),
                     title_similarity=None if sim is None else round(sim, 2),
                     abstract_available="yes" if oa.get("abstract") else "no",
                     n_citations_in_text=len(ctx[k]), cited=k in cited))
    review[k] = dict(title=e["title"], abstract=oa.get("abstract", ""), contexts=ctx[k])
(AUD / "reference_contexts.json").write_text(json.dumps(review, indent=1, ensure_ascii=False), encoding="utf-8")
R = pd.DataFrame(rows)
sup_f = AUD / "reference_support.csv"
if sup_f.exists():
    S = pd.read_csv(sup_f)
    R = R.merge(S, on="key", how="left")
R.to_csv(AUD / "reference_verification.csv", index=False)
print("entries", len(R), "| cited keys missing from bib:", sorted(cited - set(ents)),
      "| uncited entries:", sorted(set(ents) - cited))
print("low title similarity:", R[(R.title_similarity.notna()) & (R.title_similarity < 0.9)][["key", "title_similarity"]].values.tolist())
print("no abstract:", R[R.abstract_available == "no"].key.tolist())

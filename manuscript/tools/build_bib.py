"""Build manuscript/main.bib from DOIs using Crossref metadata (authors, title, journal, year, volume, issue, pages,
article number). Every DOI below was first resolved in OpenAlex (reports/phase5_reference_audit.md). Entries without a
DOI are written by hand at the end and are marked in the audit.
usage: python manuscript/tools/build_bib.py
"""
import json, pathlib, re, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "manuscript" / "main.bib"; CACHE = ROOT / "manuscript" / "audit" / "crossref_cache.json"
DOIS = {
    "Sivapalan2003": "10.1623/hysj.48.6.857.51421",
    "Hrachowitz2013": "10.1080/02626667.2013.803183",
    "Bloschl2013": "10.1017/cbo9781139235761",
    "Parajka2013": "10.5194/hess-17-1783-2013",
    "Oudin2008": "10.1029/2007wr006240",
    "Razavi2013": "10.1061/(asce)he.1943-5584.0000690",
    "SeibertBeven2009": "10.5194/hess-13-883-2009",
    "Juston2009": "10.1002/hyp.7421",
    "Perrin2007": "10.1623/hysj.52.1.131",
    "RojasSerna2016": "10.1002/2015wr018549",
    "Pool2017": "10.1016/j.jhydrol.2017.09.037",
    "Pool2019": "10.1029/2018wr023855",
    "PoolSeibert2021": "10.1016/j.jhydrol.2021.126448",
    "Etter2018": "10.5194/hess-22-5243-2018",
    "Vlah2024": "10.5194/hess-28-545-2024",
    "Zhang2023": "10.1029/2022wr034092",
    "Staudinger2025": "10.5194/hess-29-5005-2025",
    "SinghBardossy2012": "10.1016/j.advwatres.2011.12.006",
    "Hirsch1982": "10.1029/wr018i004p01081",
    "VogelStedinger1985": "10.1029/wr021i005p00715",
    "MishraCoulibaly2009": "10.1029/2007rg000243",
    "Fahle2015": "10.1002/2015wr017137",
    "Telis2006": "10.3133/fs20063087",
    "Liu2009": "10.1002/eco.56",
    "Telis2015": "10.3133/sir20145209",
    "Patino2018": "10.3133/fs20173069",
    "Steyer2003": "10.1023/a:1021368722681",
    "Todd2010": "10.1016/j.advwatres.2010.04.003",
    "KlassenGawlik2017": "10.1111/fwb.12891",
    "Alsdorf2007": "10.1029/2006rg000197",
    "Wdowinski2008": "10.1016/j.rse.2007.06.008",
    "Hong2010": "10.1016/j.rse.2010.05.019",
    "Liao2020": "10.3390/rs12152351",
    "McCormack2023": "10.1016/j.rse.2023.113839",
    "BayleyHammersley1946": "10.2307/2983560",
    "Zieba2010": "10.2478/v10178-010-0001-0",
    "EfronTibshirani1993": "10.1007/978-1-4899-4541-9",
    "Cameron2008": "10.1162/rest.90.3.414",
    "ClopperPearson1934": "10.1093/biomet/26.4.404",
    "Murphy1988": "10.1175/1520-0493(1988)116<2417:ssbotm>2.0.co;2",
    "Gupta2009": "10.1016/j.jhydrol.2009.08.003",
    "Hastie2009": "10.1007/978-0-387-84858-7",
}
MANUAL = r"""
@inproceedings{Ke2017,
  author = {Ke, Guolin and Meng, Qi and Finley, Thomas and Wang, Taifeng and Chen, Wei and Ma, Weidong and Ye, Qiwei and Liu, Tie-Yan},
  title = {{LightGBM}: A Highly Efficient Gradient Boosting Decision Tree},
  booktitle = {Advances in Neural Information Processing Systems 30},
  pages = {3146--3154},
  year = {2017}
}
@misc{EDENdata,
  author = {{U.S. Geological Survey}},
  title = {Everglades Depth Estimation Network ({EDEN}) station water-level data},
  howpublished = {\url{https://sofia.usgs.gov/eden/}},
  note = {Accessed 2026},
  year = {2026}
}
@misc{CRMSdata,
  author = {{Coastal Protection and Restoration Authority of Louisiana}},
  title = {Coastwide Reference Monitoring System ({CRMS}) continuous hydrographic data},
  howpublished = {Coastal Information Management System, \url{https://cims.coastal.la.gov}},
  note = {Accessed December 2026},
  year = {2026}
}
@misc{CensusStates,
  author = {{U.S. Census Bureau}},
  title = {Cartographic Boundary Files: States, 1:500,000 (cb\_2023\_us\_state\_500k)},
  howpublished = {\url{https://www2.census.gov/geo/tiger/GENZ2023/shp/}},
  year = {2023}
}
@misc{PlanetaryComputer,
  author = {{Microsoft}},
  title = {Microsoft {Planetary Computer} {STAC} catalogue: {Sentinel-1} {RTC}, {Sentinel-2} {L2A}, {MODIS} {MOD13Q1}/{MYD13Q1} v061},
  howpublished = {\url{https://planetarycomputer.microsoft.com}},
  note = {Accessed 2026},
  year = {2026}
}
"""


def fetch(doi, cache):
    if doi in cache:
        return cache[doi]
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    req = urllib.request.Request(url, headers={"User-Agent": "bibliography-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            cache[doi] = json.load(r)["message"]
    except Exception as e:  # noqa
        cache[doi] = {"error": str(e)}
    time.sleep(0.2)
    return cache[doi]


def esc(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return s.replace("&amp;", r"\&").replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")


def entry(key, doi, m):
    if "error" in m:
        return None
    typ = m.get("type", "")
    au = " and ".join(f"{a.get('family', a.get('name', ''))}, {a.get('given', '')}".strip(", ") for a in m.get("author", []))
    if not au and m.get("editor"):
        au = " and ".join(f"{a.get('family')}, {a.get('given', '')}" for a in m["editor"])
    yr = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
    title = esc((m.get("title") or [""])[0])
    f = dict(author=au, title="{" + title + "}", year=str(yr), doi=doi)
    if typ == "journal-article":
        bt = "article"; f["journal"] = esc((m.get("container-title") or [""])[0])
        for k in ("volume", "issue"):
            if m.get(k):
                f["number" if k == "issue" else k] = m[k]
        if m.get("page"):
            f["pages"] = m["page"].replace("-", "--")
        elif m.get("article-number"):
            f["pages"] = m["article-number"]
    elif typ in ("book", "monograph", "edited-book"):
        bt = "book"; f["publisher"] = esc(m.get("publisher", ""))
    elif typ == "report" or doi.startswith("10.3133"):
        bt = "techreport"; f["institution"] = "U.S. Geological Survey"
        f["type"] = esc((m.get("container-title") or ["Report"])[0]) or "Report"
        num = doi.split("/")[-1]; f["number"] = num
    else:
        bt = "article"; f["journal"] = esc((m.get("container-title") or [""])[0])
    body = ",\n".join(f"  {k} = {{{v}}}" if not v.startswith("{") else f"  {k} = {v}" for k, v in f.items() if v)
    return f"@{bt}{{{key},\n{body}\n}}\n"


# Post-processing corrections, each checked against the publisher record (see audit/reference_verification.csv).
PAGE_FIX = {}                                                          # no page value was verified independently
PAGE_DROP = {"MishraCoulibaly2009", "Alsdorf2007", "Oudin2008"}                    # Crossref gives the DOI suffix; keep DOI only
PAGE_ADD = {}                                                         # page range of Zieba2010 not verified: DOI only
NAME_FIX = {"Dianne Owen, V.": "Owen, V. Dianne"}


def _cap(name):
    return "-".join(p[:1].upper() + p[1:].lower() if p.isupper() and len(p) > 1 else p for p in name.split("-"))


def postfix(key, e):
    import re
    m = re.search(r"author = \{(.*?)\},\n", e, re.S)
    if m:
        a = m.group(1)
        if sum(ch.isupper() for ch in a) > 0.6 * sum(ch.isalpha() for ch in a):   # all-caps author list
            a = " and ".join(", ".join(" ".join(_cap(w) for w in part.split(" ")) for part in au.split(", ")) for au in a.split(" and "))
        for k, v in NAME_FIX.items():
            a = a.replace(k, v)
        e = e.replace(m.group(1), a)
    e = e.replace("\u2010", "-")
    for u, r in {"\u0119": "{\\k{e}}", "\u2013": "--", "\u2014": "---", "\u201c": "``", "\u201d": "''"}.items():
        e = e.replace(u, r)
    if key in PAGE_FIX:
        e = re.sub(r"pages = \{[^}]*\}", "pages = {" + PAGE_FIX[key] + "}", e)
    if key in PAGE_DROP:
        e = re.sub(r",\n  pages = \{[^}]*\}", "", e)
    if key in PAGE_ADD and "pages =" not in e:
        e = e.rstrip().rstrip("}").rstrip() + ",\n  pages = {" + PAGE_ADD[key] + "}\n}\n"
    return e


def main():
    import urllib.parse  # noqa
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    out, bad = [], []
    for k, d in DOIS.items():
        e = entry(k, d, fetch(d, cache)); e = postfix(k, e) if e else e
        (out.append(e) if e else bad.append(k))
    CACHE.parent.mkdir(parents=True, exist_ok=True); CACHE.write_text(json.dumps(cache, indent=1))
    OUT.write_text("% Generated by manuscript/tools/build_bib.py from Crossref metadata; see audit/reference_verification.csv\n"
                   + "\n".join(out) + MANUAL, encoding="utf-8")
    print("entries", len(out), "failed", bad)


if __name__ == "__main__":
    import urllib.parse
    main()

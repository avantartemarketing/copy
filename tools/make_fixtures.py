"""Builds the V2 test fixtures: three real releases in the shape V1's page keeps a release in.

    python tools/make_fixtures.py states     # details and product pages, from briefs/ and data/
    python tools/make_fixtures.py rows       # each release's plan rows, read from Notion (reads only)

The details come from the sample briefs in briefs/, written in the page's own format (the facts,
the blocks, the page), and the product descriptions from the Storyblok export in data/. The rows are
the comms plan's rows as notion.rows_for_campaign returns them; reading them needs NOTION_TOKEN and
NOTION_DATABASE_ID, and nothing here writes to Notion.
"""
import csv
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "tests" / "fixtures"

RELEASES = {
    # slug: (the campaign's page id in Notion, its product pages' paths in the Storyblok export, in
    # the brief's order of works). Paths, not titles: the export files one Dalí page under another's title.
    "grayson-perry-tl-26": ("231e6526-5ca2-8092-ace7-db8733a95f55", ["/products/grayson-perry-the-changeling"]),
    "glenn-ligon-le-26": ("2afe6526-5ca2-808c-acc4-d41538444605", ["/products/glenn-ligon-untitled-white-on-white", "/products/glenn-ligon-untitled-black-on-black"]),
    "salvador-dali-le-26": ("346e6526-5ca2-80ff-a81c-e3638976b376", ["/products/salvador-dali-estate-the-spectre-of-sex-appeal", "/products/salvador-dali-estate-millets-architectonic-angelus", "/products/salvador-dali-estate-the-phantom-cart"]),
}


def _iso(v):
    return (v or "").strip().replace(" ", "T")[:16]


def _pages(paths):
    """Each work's product page, by its path; the first published version of a page wins, so the
    fixture doesn't change if the export gains a copy."""
    rows = list(csv.DictReader(open(ROOT / "data" / "storyblok-product-pages.csv", encoding="utf-8")))
    out = []
    for t in paths:
        hits = sorted((r for r in rows if r["ga_path"] == t and r["description"].strip()), key=lambda r: r["publishedAt"])
        if not hits:
            raise SystemExit(f"No product page in the export for {t!r}")
        out.append({"description": hits[0]["description"].strip(), "medium": hits[0]["mediumDescription"].strip()})
    return {**out[0], "more": out[1:]}


def state_from_brief(slug, page_titles=()):
    b = yaml.safe_load((ROOT / "briefs" / f"{slug}.yaml").read_text(encoding="utf-8"))
    rel, art, ed, ctx, works = b["release"], b["artist"], b["edition"], b["context"], b["artworks"]
    feats = list(ed.get("features") or []) + [""] * 5
    facts = {
        "advisor": rel.get("advisor") or "Sam",
        "artist": art["name"],
        "artist_voice": "third person" if art.get("voice") == "third" else "first person",
        "artworks": len(works),
        "beneficiary": rel.get("fundraiser") or "",
        "beneficiary_handle": rel.get("beneficiary_handle") or "",
        "bio": ctx.get("artist_bio") or "",
        "closes_at": _iso(rel.get("closes_at")),
        "collab_with": art.get("collab_with") or art["name"],
        "early_access_code": rel.get("early_access_code") or "000-000",
        "edition_phrase": ctx.get("subject_hook") or f"a new limited edition {ed.get('unit') or 'print'}",
        **{f"f{i + 1}": feats[i] for i in range(5)},
        "framing_code": rel.get("framing_code") or "",
        "framing_percent": int(rel.get("framing_percent") or 10),
        "handle": art.get("handle") or "",
        "is_series": "yes" if ed.get("series") else "no",
        "launch_at": _iso(rel.get("launch_at")),
        "link": rel.get("link") or "",
        "made_at_mr": "yes" if "Make-Ready" in json.dumps(ed, ensure_ascii=False) + (ctx.get("making") or "") else "no",
        "mechanic": rel.get("mechanic") or "timed",
        "ordinal": art.get("collaboration_ordinal") or "latest",
        "quote": art.get("quote") or "",
        "series_name": ed.get("series") or "",
        "surname": art.get("surname") or "",
        **{f"title_{i + 1}": w["title"] for i, w in enumerate(works)},
        "unit": ed.get("unit") or "print",
        "window": rel.get("window") or "one week",
        "x_handle": art.get("x_handle") or "",
    }
    blocks = {"opener": "", "qualifier": ctx.get("qualifier") or "", "hook": ctx.get("hook") or "",
              "making": ctx.get("making") or "", **{f"card_{i + 1}": w.get("card_line") or "" for i, w in enumerate(works)}}
    page = _pages(page_titles) if page_titles else {"description": "", "medium": "", "more": []}
    return {"facts": facts, "blocks": blocks, "page": page, "lead": 0}


def states():
    for slug, (_, titles) in RELEASES.items():
        d = OUT / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "state.json").write_text(json.dumps(state_from_brief(slug, titles), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", (d / "state.json").relative_to(ROOT))


def rows():
    import notion
    for slug, (cid, _) in RELEASES.items():
        d = OUT / slug
        d.mkdir(parents=True, exist_ok=True)
        camp = next(c for c in notion.search_campaigns(json.loads((d / "campaign.json").read_text())["name"]) if c["id"] == cid) \
            if (d / "campaign.json").exists() else None
        if camp:
            (d / "campaign.json").write_text(json.dumps({k: camp[k] for k in ("id", "name", "dates")}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (d / "rows.json").write_text(json.dumps(notion.rows_for_campaign(campaign_id=cid), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", (d / "rows.json").relative_to(ROOT))


if __name__ == "__main__":
    {"states": states, "rows": rows}[(sys.argv[1:] or ["states"])[0]]()

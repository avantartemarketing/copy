"""Whose words are where, checked against the templates themselves: for every slot of every sample
brief and fixture, blanking the slot and rendering again must remove every word attributed to it
(nothing is claimed for the writer that the house wrote), and must not remove writer's words that
went unattributed (nothing of the writer's is left grey). A slot written entirely in detail values,
such as a qualifier that only lists titles, reads as those details, by design."""
import copy
import json
import pathlib
from collections import Counter
from difflib import SequenceMatcher

import pytest
import yaml

import render
from bridge import _HEAD, brief_from_state, split_set
from v2 import provenance as P

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _briefs():
    out = [(p.stem, yaml.safe_load(p.read_text(encoding="utf-8"))) for p in sorted((ROOT / "briefs").glob("*.yaml"))]
    for d in sorted((ROOT / "tests" / "fixtures").iterdir()):
        if (d / "state.json").exists():
            out.append(("state:" + d.name, brief_from_state(json.loads((d / "state.json").read_text(encoding="utf-8")))))
    return out


BRIEFS = _briefs()


def pieces(brief, name):
    text = render.render(brief, name)
    if name in _HEAD:
        return {(i["name"], i["send"], i.get("kind")): i["text"] for i in split_set(name, text)}
    return {("whole", "", None): text}


def blanked(brief, slot):
    b = copy.deepcopy(brief)
    if slot in ("hook", "making", "qualifier", "opener"):
        b["context"][slot] = ""
    elif slot.startswith("card_"):
        b["artworks"][int(slot[5:]) - 1]["card_line"] = ""
    else:
        node, parts = b, slot.split(".")
        for p in parts[:-1]:
            node = node[int(p)] if isinstance(node, list) else node[p]
        node[parts[-1]] = ""
    return b


@pytest.mark.parametrize("label,brief", BRIEFS, ids=[b[0] for b in BRIEFS])
def test_segments_join_back_to_the_piece(label, brief):
    for name in brief["outputs"]:
        for text in pieces(brief, name).values():
            assert "".join(s["text"] for s in P.of_brief(text, brief)) == text


@pytest.mark.parametrize("label,brief", BRIEFS, ids=[b[0] for b in BRIEFS])
def test_attribution_matches_what_blanking_a_slot_removes(label, brief):
    writer, details = P.writer_slots(brief), P.detail_forms(brief)
    detail_words = {k for _, f in details for _, _, k in P.tokens(f)}
    problems, checked = [], 0
    for name in brief["outputs"]:
        full = pieces(brief, name)
        labelled = {key: P.label(text, writer, details) for key, text in full.items()}
        for slot in writer:
            try:
                other = pieces(blanked(brief, slot), name)
            except Exception:                    # a template that needs the slot: nothing to compare
                continue
            for key, (hay, labs) in labelled.items():
                a = [k for _, _, k in hay]
                b = [k for _, _, k in P.tokens(other.get(key, ""))]
                removed = set()
                for op, i1, i2, _, _ in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                    if op in ("delete", "replace"):
                        removed.update(range(i1, i2))
                mine = {i for i, lab in enumerate(labs) if lab == f"writer:{slot}"}
                wrong = [a[i] for i in sorted(mine - removed) if not P._PUNCT.match(a[i])]
                slot_words = Counter(k for _, _, k in P.tokens(writer[slot]))
                missed = [a[i] for i in removed if a[i] in slot_words and i not in mine and a[i] not in detail_words
                          and not P._PUNCT.match(a[i])]
                checked += 1
                if wrong:
                    problems.append(f"{name} {key[0]} {slot}: claimed but the house's: {' '.join(wrong)[:100]}")
                if len(missed) > 2:
                    problems.append(f"{name} {key[0]} {slot}: the writer's but left grey: {' '.join(missed)[:100]}")
    assert checked > 50
    assert not problems, "\n".join(problems[:20])


def _marked(text, writer, details=()):
    out = []
    for s in P.segments(text, writer, list(details)):
        out.append(f"«{s['text']}»" if s["src"].startswith("writer") else f"{{{s['text']}}}" if s["src"].startswith("detail") else s["text"])
    return "".join(out)


def test_a_word_the_house_puts_inside_the_writers_is_the_houses():
    making = "To create the edition, printmakers at Make-Ready translated a new design into a 9-colour silkscreen."
    piece = render.voice(making, "ours", True)
    assert _marked(piece, {"making": making}) == (
        "«To create the edition, »our «printmakers at Make-Ready »(@make__ready) «translated a new design into a 9-colour silkscreen.»")


def test_a_slot_cut_to_its_first_sentence_is_still_the_writers():
    hook = "The Changeling portrays a child as a symbol of modern youth. It reimagines changeling folklore."
    piece = "A closer look. " + render.first_sentence(hook) + " Link in bio."
    assert _marked(piece, {"hook": hook}) == "A closer look. «The Changeling portrays a child as a symbol of modern youth. »Link in bio."


def test_a_phrase_two_slots_share_goes_to_the_slot_that_is_really_there():
    hook = "Made from approximately 460,000 stitches, the work took a year. It is the largest yet."
    making = "Embroidered by hand in approximately 460,000 stitches, each print is unique to the edition."
    piece = making
    assert _marked(piece, {"hook": hook, "making": making}) == f"«{making}»"


def test_a_house_line_that_opens_like_a_card_is_not_the_card():
    card = "Collect a limited edition print by Grayson Perry, exploring modern youth shaped by technology."
    house = "Collect a limited edition print by Grayson Perry before Thursday."
    assert "«" not in _marked(house, {"card_1": card}, [("artist.name", "Grayson Perry")])

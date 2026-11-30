"""The details as V1's page keeps them: defaults from the campaign, derived values, opener frames."""
import json
import pathlib

from v2 import details as D

FIX = pathlib.Path(__file__).parent / "fixtures"


def load(slug, name):
    return json.loads((FIX / slug / f"{name}.json").read_text(encoding="utf-8"))


def test_notion_dates_come_as_text_and_sometimes_as_a_dict():
    assert D.notion_date("{'start': '2026-04-02', 'end': None, 'time_zone': None}     ") == "2026-04-02T14:00"
    assert D.notion_date(" 2026-04-30") == "2026-04-30T14:00"
    assert D.notion_date("2026-04-30T17:00:00.000+01:00") == "2026-04-30T17:00"
    assert D.notion_date("   ") == "" and D.notion_date("1") == ""


def test_details_from_the_perry_campaign():
    f = D.from_campaign(load("grayson-perry-tl-26", "campaign"))
    assert (f["artist"], f["collab_with"], f["title_1"]) == ("Grayson Perry", "Grayson Perry", "The Changeling")
    assert f["mechanic"] == "timed"
    assert (f["launch_at"], f["closes_at"]) == ("2026-04-30T14:00", "2026-05-07T14:00")


def test_a_draw_opens_at_the_announcement_and_closes_at_the_launch():
    camp = {"name": "Glenn Ligon - Stranger LE 2026", "dates": {"announce": "2026-08-17", "launch": "2026-09-17"}}
    f = D.from_campaign(camp)
    assert f["mechanic"] == "draw" and f["title_1"] == "Stranger"
    assert (f["launch_at"], f["closes_at"]) == ("2026-08-17T14:00", "2026-09-17T14:00")


def test_what_is_already_there_wins():
    f = D.from_campaign(load("grayson-perry-tl-26", "campaign"), {"artist": "Someone Else", "launch_at": "2026-05-01T10:00"})
    assert f["artist"] == "Someone Else" and f["launch_at"] == "2026-05-01T10:00" and f["closes_at"] == "2026-05-08T10:00"


def test_one_line_fields_are_tidied():
    f = D.tidy({"artist": "  Grayson \n Perry ", "bio": "Two\n\nparagraphs"})
    assert f["artist"] == "Grayson Perry" and f["bio"] == "Two\n\nparagraphs"


def test_derived_values_for_perry():
    st = load("grayson-perry-tl-26", "state")
    d = D.derived(st["facts"], st["blocks"])
    assert d["surname"] == "Perry" and d["work"] == "‘The Changeling’"
    assert (d["launch_date"], d["launch_time"], d["launch_day"]) == ("30 April", "14:00 UK time", "Thursday")
    assert d["support"] == ", released in support of the Foundling Museum"
    assert D.names_artist("Perry's new print", st["facts"]) and not D.names_artist("Perrys", st["facts"])


def test_derived_values_for_three_works():
    st = load("salvador-dali-le-26", "state")
    d = D.derived(st["facts"], st["blocks"])
    assert d["draw"] and d["card_titles"] == ["The Spectre of Sex Appeal", "Millet's Architectonic Angelus", "The Phantom Cart"]
    assert d["work"] == "‘The Spectre of Sex Appeal’, ‘Millet's Architectonic Angelus’ and ‘The Phantom Cart’"


def test_the_opener_frame_matches_the_templates_own():
    st = load("grayson-perry-tl-26", "state")
    assert D.opener_framed(st["facts"], st["blocks"]) == (
        "We're delighted to announce our latest collaboration with Grayson Perry – The Changeling, "
        "a new limited edition silkscreen print, released in support of the Foundling Museum.")
    assert D.opener_framed(st["facts"], st["blocks"], lead=5).startswith("We're delighted to present The Changeling")


def test_dashes():
    assert D.fix_dashes("Perry—a print") == "Perry – a print"
    assert D.fix_dashes("1952 – 2002, and print–making") == "1952–2002, and print – making"

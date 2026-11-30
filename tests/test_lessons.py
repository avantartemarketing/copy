"""The shared lessons: which reach a release, how they reach Claude, and how Notion keeps them."""
import pytest

from v2 import lessons as L


def test_a_new_lesson_starts_with_one_artist():
    x = L.new("Keep the museum's full name.", artist="Grayson Perry", source="Edit to the opener")
    assert x["reach"] == "artist" and x["in_use"] and x["used"] == 0
    with pytest.raises(ValueError):
        L.new("x", reach="everyone")


def test_which_lessons_reach_a_release():
    lessons = [
        L.new("Artist lesson", artist="Grayson Perry"),
        L.new("Other artist", artist="Glenn Ligon"),
        L.new("Every release", reach="every"),
        L.new("This release only", reach="release", release="c1"),
        L.new("Draws only", reach="every", mechanic="draw"),
        L.new("Tweets only", reach="every", row_kind="twitter"),
        dict(L.new("Switched off", reach="every"), in_use=False),
    ]
    got = L.notes(lessons, artist="grayson  perry", release="c1", mechanic="timed", row_kind="email")
    assert got == ["Artist lesson", "Every release", "This release only"]
    assert "Tweets only" in L.notes(lessons, artist="x", mechanic="timed", row_kind="twitter")
    assert "Draws only" in L.notes(lessons, artist="x", mechanic="draw")


def test_a_placing_lesson_places_a_row_by_its_channel_and_name():
    x = L.new("“Available Now” on Twitter is the Now live tweet.", kind="placing", reach="every",
              channel="Twitter", name="Available Now", shape="twitter:live")
    table = L.placements([x], artist="Lucian Freud")
    assert L.placed_by_lesson({"channel": "Twitter ", "name": "available  now"}, table) == "twitter:live"
    assert L.placed_by_lesson({"channel": "IG Main · Post", "name": "Available Now"}, table) is None
    assert L.notes([x]) == []


def test_notion_keeps_every_field():
    x = dict(L.new("Keep the museum's full name.", reach="every", artist="Grayson Perry", mechanic="timed",
                   row_kind="email", source="Opener: “the museum” to “the Foundling Museum”, because…",
                   added_by="tom@example.com"), used=3)
    page = {"id": "p1", "properties": {k: dict(v, type=next(iter(v))) for k, v in L.to_properties(x).items()}}
    for k, v in page["properties"].items():
        t = v["type"]
        if t in ("title", "rich_text"):
            v[t] = [{"plain_text": i["text"]["content"]} for i in v[t]]
    back = L.from_page(page)
    assert back == dict(x, id="p1")

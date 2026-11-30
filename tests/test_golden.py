"""V1's copy, held still. The nine briefs rendered by today's templates must match `out/` to the
character. V2 reuses render.py, bridge.py and validate.py without editing them, and this test is how
we know nothing in V2's work has changed what V1 writes."""
import pathlib

import pytest
import yaml

import render

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _cases():
    for path in sorted((ROOT / "briefs").glob("*.yaml")):
        brief = yaml.safe_load(path.read_text(encoding="utf-8"))
        for name in brief.get("outputs", brief.get("emails", [])):
            yield pytest.param(path, name, id=f"{path.stem}/{name}")


CASES = list(_cases())


def test_all_nine_briefs_are_covered():
    assert len({c.values[0] for c in CASES}) == 9
    assert len(CASES) == 32


@pytest.mark.parametrize("path,name", CASES)
def test_render_matches_out(path, name):
    brief = yaml.safe_load(path.read_text(encoding="utf-8"))
    expected = (ROOT / "out" / path.stem / f"{name}.txt").read_text(encoding="utf-8")
    assert render.render(brief, name) == expected

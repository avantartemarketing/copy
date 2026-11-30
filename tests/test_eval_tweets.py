"""The tweet eval's plumbing, run on the fake Claude: every brief's announcement tweets over X's
limit are found, rewritten and scored. The live run needs a key and is not part of the check."""
import json
import subprocess
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_eval_runs_end_to_end_on_the_fake(tmp_path):
    out = tmp_path / "report.md"
    subprocess.run([sys.executable, str(ROOT / "tools" / "eval_tweets.py"), "--fake", "--samples", "1", "--out", str(out)],
                   check=True, capture_output=True, text=True)
    data = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert len(data["summary"]) == 3
    assert all(s["drafts"] == 18 and s["errors"] == 0 for s in data["summary"].values())
    assert {d["brief"] for d in data["drafts"]} == {p.stem for p in (ROOT / "briefs").glob("*.yaml")}

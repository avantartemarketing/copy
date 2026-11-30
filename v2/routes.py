"""V2's pages and API. The pages are one HTML file and its modules, served from tool/v2/; the API
lives under /api/v2/. V1's gate in app.py covers every path here, so nothing is reached signed out."""
import pathlib

from flask import abort, send_from_directory

from . import bp

TOOL = pathlib.Path(__file__).resolve().parents[1] / "tool" / "v2"


@bp.get("/v2")
@bp.get("/v2/")
@bp.get("/v2/c/<cid>")
@bp.get("/v2/c/<cid>/<slug>")
@bp.get("/v2/learned")
@bp.get("/v2/rules")
def page(cid="", slug=""):
    """Every V2 address is the same page; app.js reads the path and shows the right screen."""
    return send_from_directory(TOOL, "index.html", max_age=0)


@bp.get("/v2/assets/<path:path>")
def assets(path):
    """The page's modules, styles and vendored libraries. Nothing outside tool/v2/ is served."""
    if path.startswith(("..", "/")) or "\\" in path:
        abort(404)
    return send_from_directory(TOOL, path, max_age=0)

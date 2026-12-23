"""Self-contained printable HTML report. All inserted text is escaped."""

from html import escape

from pillowtest.reports.common import DISCLAIMER, VERDICT_TEXT

_STYLE = (
    "body{font-family:sans-serif;max-width:48rem;margin:2rem auto;padding:0 1rem}"
    "table{border-collapse:collapse;width:100%}td,th{border:1px solid #999;padding:.4rem;"
    "text-align:left}@media print{body{margin:0}section{break-inside:avoid}}"
)


def _e(value: object) -> str:
    return "n/a" if value is None else escape(str(value), quote=True)


def _rows(pairs: list[tuple[str, object]]) -> str:
    cells = "".join(f"<tr><th>{_e(k)}</th><td>{_e(v)}</td></tr>" for k, v in pairs)
    return f"<table>{cells}</table>"


def _items(entries: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{entry}</li>" for entry in entries) + "</ul>"


def _section(record: dict) -> str:
    result = record["result"]
    pairs = [
        ("Tested", record["created_at"]),
        ("Door", "closed" if record["door_closed"] else "open"),
        ("Level (dBA)", result["level_dba"]),
        ("Background (dBA)", result["ambient_dba"]),
        ("Target (dBA)", result["target_dba"]),
        ("Margin (dB)", result["margin_db"]),
        ("Uncertainty (dB)", result["uncertainty_db"]),
    ]
    warnings = _items([_e(w) for w in result["warnings"]])
    advice = _items(
        [f"{_e(r['text'])} <small>({_e(r['source'])})</small>" for r in result["recommendations"]]
    )
    heading = VERDICT_TEXT.get(record["verdict"], record["verdict"])
    return (
        f"<section><h2>{_e(heading)}</h2><p>{_e(result['reason'])}</p>{_rows(pairs)}"
        f"<h3>Caveats</h3>{warnings}<h3>Next steps</h3>{advice}</section>"
    )


def _page(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{_e(title)}</title><style>{_STYLE}</style></head><body>"
        f"<h1>{_e(title)}</h1><p>{_e(DISCLAIMER)}</p>{body}</body></html>"
    )


def render_measurement(record: dict) -> str:
    return _page("PillowTest report", _section(record))


def render_home(home_name: str, ranked_rooms: list[dict]) -> str:
    head = "<tr><th>Room</th><th>Result</th><th>Margin (dB)</th><th>Last tested</th></tr>"
    rows = "".join(
        f"<tr><td>{_e(r['name'])}</td><td>{_e(VERDICT_TEXT.get(r['verdict']))}</td>"
        f"<td>{_e(r['margin_db'])}</td><td>{_e(r['last_tested'])}</td></tr>"
        for r in ranked_rooms
    )
    return _page(f"PillowTest: {home_name}", f"<table>{head}{rows}</table>")

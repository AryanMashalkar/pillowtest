import csv
import io
import json
from dataclasses import asdict

from pillowtest.assessment.types import Assessment, Recommendation
from pillowtest.domain.models import AlarmPattern, Verdict
from pillowtest.reports.csv_report import guard, render_csv
from pillowtest.reports.html_report import render_home, render_measurement
from pillowtest.reports.json_report import render_json


def record(text="ok"):
    result = Assessment(Verdict.BELOW_TARGET, text, AlarmPattern.T3, level_dba=60.0,
                        margin_db=-15.0, warnings=(text,),
                        recommendations=(Recommendation("a", text, text),))
    return {"id": 1, "created_at": "2026-01-01", "door_closed": True,
            "verdict": "below_target", "level_dba": 60.0, "margin_db": -15.0,
            "result": json.loads(json.dumps(asdict(result)))}


def test_json_report_carries_disclaimer():
    data = json.loads(render_json([record()]))
    assert data["measurements"][0]["id"] == 1 and "not calibrated" in data["disclaimer"]


def test_csv_guards_formulas_but_keeps_negative_numbers():
    rows = list(csv.DictReader(io.StringIO(render_csv([record("=HYPERLINK(1)")]))))
    assert rows[0]["room"] == ""
    assert rows[0]["reason"] == "'=HYPERLINK(1)" and rows[0]["margin_db"] == "-15.0"
    assert guard("+1") == "'+1" and guard("@x") == "'@x" and guard(-3) == -3


def test_html_escapes_every_text():
    bad = "<script>alert(1)</script>"
    for page in (render_measurement(record(bad)),
                 render_home(bad, [{"name": bad, "verdict": "untested", "margin_db": None,
                                    "last_tested": None}])):
        assert bad not in page and "&lt;script&gt;" in page


def test_html_is_printable_and_states_limits():
    page = render_measurement(record())
    assert "@media print" in page and "not a fire safety inspection" in page
    assert "Below the target" in page and "closed" in page

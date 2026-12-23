"""Downloadable reports."""

from enum import StrEnum

from fastapi import APIRouter, Response

from pillowtest.api.deps import Db, Id, Owner
from pillowtest.reports.csv_report import render_csv
from pillowtest.reports.html_report import render_home, render_measurement
from pillowtest.reports.json_report import render_json
from pillowtest.storage import homes, insights, measurements

router = APIRouter(tags=["reports"])

# No scripts or remote content; inline styles only.
CSP = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"}


class Format(StrEnum):
    JSON = "json"
    CSV = "csv"
    HTML = "html"


def _respond(records: list[dict], fmt: Format, html: str) -> Response:
    if fmt == Format.HTML:
        return Response(html, media_type="text/html", headers=CSP)
    if fmt == Format.CSV:
        attachment = {"Content-Disposition": 'attachment; filename="pillowtest.csv"'}
        return Response(render_csv(records), media_type="text/csv", headers=attachment)
    return Response(render_json(records), media_type="application/json")


@router.get("/measurements/{measurement_id}/report")
def measurement_report(measurement_id: Id, db: Db, owner: Owner,
                       format: Format = Format.JSON) -> Response:
    record = measurements.get(db, owner, measurement_id)
    return _respond([record], format, render_measurement(record))


@router.get("/homes/{home_id}/report")
def home_report(home_id: Id, db: Db, owner: Owner, format: Format = Format.JSON) -> Response:
    home = homes.get_home(db, owner, home_id)
    records = [
        record | {"room": room["name"]}
        for room in homes.list_rooms(db, owner, home_id)
        for record in measurements.history(db, owner, room["id"])
    ]
    html = render_home(home["name"], insights.rank_rooms(db, owner, home_id))
    return _respond(records, format, html)

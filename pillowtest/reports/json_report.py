"""JSON report."""

import json

from pillowtest.reports.common import DISCLAIMER


def render_json(records: list[dict]) -> str:
    return json.dumps({"disclaimer": DISCLAIMER, "measurements": records}, indent=2,
                      allow_nan=False)

import json

from pillowtest.domain.models import AlarmPattern as P
from pillowtest.evaluation.__main__ import main
from pillowtest.evaluation.cases import Case, build_cases, render
from pillowtest.evaluation.metrics import summarize
from pillowtest.evaluation.runner import Result


def test_matrix_is_seeded():
    cases = build_cases(range(2), snrs=(10,), noises=("white",), negatives_per_seed=1)
    assert cases == build_cases(range(2), snrs=(10,), noises=("white",), negatives_per_seed=1)
    a, truth = render(cases[0])
    assert truth is not None
    assert (a.samples == render(cases[0])[0].samples).all()


def test_metrics():
    hit = Case(P.T3, 3100, "white", 10, "flat", 0)
    none = Case(P.NONE, 0, "tv", -30, "flat", 0)
    summary = summarize(
        [Result(hit, P.T3, -1.0), Result(hit, P.NONE, None), Result(none, P.CHIRP, None)]
    )
    assert summary["detection"] == {"n": 2, "rate": 0.5}
    assert summary["false_alarm"]["rate"] == 1
    assert summary["false_siren"]["rate"] == 0
    assert summary["level_error"]["median_abs_db"] == 1


def test_cli(capsys):
    main(["--quick", "--seeds", "1", "--jobs", "1", "--json"])
    assert json.loads(capsys.readouterr().out)["detection"]["rate"] >= 0.8
    main(["--quick", "--seeds", "1", "--jobs", "2"])
    assert "SYNTHETIC" in capsys.readouterr().out

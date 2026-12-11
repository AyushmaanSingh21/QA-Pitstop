import pytest
from pydantic import ValidationError
from pitstop.contracts import Suite
from pitstop.plan import make_plan

def test_roster_limits_approved_work_and_preserves_older_suites():
    base = dict(name="Local shop", url="http://localhost:8000", goal="Inspect catalog")
    assert len(make_plan(Suite(**base))) == 4
    assert [c.id for c in make_plan(Suite(**base, mechanics=["polish"]))] == [
        "layout-1440", "layout-375", "image-alt"
    ]
    with pytest.raises(ValidationError):
        Suite(**base, mechanics=["scout"])
    with pytest.raises(ValidationError):
        Suite(**base, mechanics=["polish"], action={"button": "Next", "heading": "Review"})


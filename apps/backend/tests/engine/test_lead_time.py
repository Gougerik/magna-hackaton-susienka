import pytest

from app.domain.models import ScenarioParams
from app.engine.lead_time import (
    amr_cycle_s,
    amr_lead_time_s,
    amr_travel_s,
    consumption_during_lt,
    tier2_hop_s,
)

DEFAULT = ScenarioParams()


def test_default_travel_is_180_s():
    assert amr_travel_s(DEFAULT) == pytest.approx(180)


def test_default_loop_is_420_s():
    assert amr_cycle_s(DEFAULT) == pytest.approx(420)
    assert amr_lead_time_s(DEFAULT) == pytest.approx(420)


def test_amr_delay_extends_lead_time():
    delayed = ScenarioParams(amr_delay_s=300)
    assert amr_lead_time_s(delayed) == pytest.approx(720)


def test_tier2_hop_separate_from_amr_loop():
    # mentors: the Line-2 SM sits at the line, so the default hop is 0 m
    assert tier2_hop_s(DEFAULT) == 0
    assert tier2_hop_s(ScenarioParams(tier2_distance_m=200)) == pytest.approx(180)
    assert amr_lead_time_s(ScenarioParams(tier2_distance_m=100)) == pytest.approx(420)


def test_consumption_during_lead_time():
    assert consumption_during_lt(55, 420) == pytest.approx(6.4166667)
    assert consumption_during_lt(0, 420) == 0

import pytest
from core.aco import ACO, ACOParams
from core.instance import TSPInstance
from experiments.run import deviation, run_trial


def test_deviation():
    assert deviation(110,100) == pytest.approx(10)


def test_trial():
    solver = ACO(TSPInstance.random(5,42), ACOParams(n_ants=3))
    length, seconds, count, first, history = run_trial(solver, 9, 3)
    assert count == 9
    assert len(history) == 3
    assert length > 0 and seconds >= 0 and 1 <= first <= 3

import itertools
import math
import random

import pytest

from bayesian.inference import Belief, SensorModel


def test_uniform_prior_and_multiple_treasures():
    belief = Belief(range(5), 2)
    assert list(belief.marginals().values()) == pytest.approx([0.4] * 5)
    assert list(belief.posterior().values()) == pytest.approx([0.2] * 5)
    assert belief.entropy() == pytest.approx(math.log(5))


@pytest.mark.parametrize("count", [1, 2, 3])
def test_posterior_and_entropy_match_exhaustive_bayes(count):
    cells = list(range(5))
    sensor = SensorModel(0.1, 0.2)
    readings = [(0, True), (1, False), (0, True), (2, False), (4, True)]
    belief = Belief(cells, count)
    belief.update(readings, sensor)
    weights = {state: math.prod(sensor.likelihood(reading, cell in state) for cell, reading in readings)
               for state in itertools.combinations(cells, count)}
    total = sum(weights.values())
    expected = {cell: sum(weight for state, weight in weights.items() if cell in state) / total
                for cell in cells}
    assert belief.marginals() == pytest.approx(expected)
    assert sum(belief.posterior().values()) == pytest.approx(1)
    assert sum(belief.marginals().values()) == pytest.approx(count)
    entropy = -sum(value / count * math.log(value / count) for value in expected.values())
    assert belief.entropy() == pytest.approx(entropy)


@pytest.mark.parametrize("count", [2, 3, 4])
def test_entropy_floor_is_log_of_treasures_left_when_all_are_located(count):
    belief = Belief(range(10), count)
    belief.update([(cell, cell < count) for cell in range(10)], SensorModel(0, 0))
    assert belief.entropy() == pytest.approx(math.log(count))


def test_entropy_is_never_negative():
    certain = Belief([0, 1], 1)
    certain.update([(0, True)], SensorModel(0, 0))
    finished = Belief([0, 1], 0)
    for belief in (certain, finished):
        assert belief.entropy() == 0.0
        assert math.copysign(1, belief.entropy()) == 1


def test_single_treasure_hand_calculation():
    belief = Belief(["left", "right"], 1)
    belief.update([("left", True)], SensorModel(0.1, 0.2))
    assert belief.posterior()["left"] == pytest.approx(0.8 / 0.9)
    belief.update([("left", False)], SensorModel(0.1, 0.2))
    assert belief.posterior()["left"] == pytest.approx(0.16 / 0.25)


def test_confirmation_conditions_other_cells_and_collection_decrements_count():
    belief = Belief(range(4), 2)
    belief.confirm(0, False)
    assert belief.marginals() == pytest.approx({1: 2 / 3, 2: 2 / 3, 3: 2 / 3})
    belief.confirm(1, True)
    assert belief.remaining == 1
    assert belief.posterior() == pytest.approx({2: 0.5, 3: 0.5})
    belief.confirm(2, True)
    assert belief.posterior() == {3: 0}
    assert belief.entropy() == pytest.approx(0)


def test_perfect_sensor_and_impossible_evidence_are_atomic():
    belief = Belief([0, 1], 1)
    sensor = SensorModel(0, 0)
    belief.update([(0, True)], sensor)
    assert belief.posterior() == {0: 1, 1: 0}
    assert belief.entropy() == pytest.approx(0)
    with pytest.raises(ValueError, match="zero probability"):
        belief.update([(1, True)], sensor)
    with pytest.raises(ValueError):
        belief.confirm(0, False)
    assert belief.posterior() == {0: 1, 1: 0}
    assert belief.remaining == 1


def test_long_observation_stream_stays_finite():
    belief = Belief(range(4), 2)
    belief.update([(0, True), (1, False)] * 2000, SensorModel())
    assert sum(belief.posterior().values()) == pytest.approx(1)
    assert belief.marginals()[0] == pytest.approx(1)
    assert math.isfinite(belief.entropy())


def test_uninformative_sensor_preserves_prior_and_ranking_is_deterministic():
    belief = Belief([(0, 0), (0, 1), (0, 2)], 1)
    prior = belief.posterior()
    belief.update([((0, 0), True), ((0, 1), False)], SensorModel(0.5, 0.5))
    assert belief.posterior() == pytest.approx(prior)
    assert belief.high_probability_cells(1)[0][0] == (0, 0)


def test_simulated_rates_match_model():
    sensor, rng = SensorModel(0.1, 0.2), random.Random(12)
    assert sum(sensor.simulate_observation(False, rng) for _ in range(20000)) / 20000 == pytest.approx(0.1, abs=0.01)
    assert sum(not sensor.simulate_observation(True, rng) for _ in range(20000)) / 20000 == pytest.approx(0.2, abs=0.01)


@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_sensor_rates(rate):
    with pytest.raises(ValueError):
        SensorModel(rate, 0.2)


def test_invalid_prior_and_unknown_scan_cell():
    with pytest.raises(ValueError):
        Belief([0, 0], 1)
    with pytest.raises(ValueError):
        Belief([0], 2)
    belief = Belief([0, 1], 1)
    with pytest.raises(KeyError):
        belief.update([(0, True), (9, False)], SensorModel())
    assert belief.posterior() == pytest.approx({0: 0.5, 1: 0.5})

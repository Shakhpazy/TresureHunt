from collections import deque

import pytest

from bayesian.environment import CONFIGURATIONS, NOISE_LEVELS, Environment, generate_map, neighbors
from bayesian.inference import SensorModel
from bayesian.search import astar
from bayesian.session import BayesianSession
from grid import STATIC_WALLS, START, TRAP, TREASURE


@pytest.mark.parametrize("configuration", CONFIGURATIONS)
def test_map_counts_connectivity_and_reproducibility(configuration):
    for seed in range(10):
        grid = generate_map(seed, configuration)
        assert grid == generate_map(seed, configuration)
        assert len(grid) == 20 and all(len(row) == 20 for row in grid)
        settings = CONFIGURATIONS[configuration]
        assert sum(row.count(TREASURE) for row in grid) == settings["treasures"]
        assert sum(row.count(TRAP) for row in grid) == settings["traps"]
        assert sum(row.count(STATIC_WALLS) for row in grid) == round(400 * settings["wall_ratio"])
        available = {(row, col) for row in range(20) for col in range(20) if grid[row][col] != STATIC_WALLS}
        start = min(available)
        seen, queue = {start}, deque([start])
        while queue:
            for cell in neighbors(queue.popleft(), 20):
                if cell in available and cell not in seen:
                    seen.add(cell)
                    queue.append(cell)
        assert seen == available


def test_hidden_truth_and_scan_range():
    environment = Environment()
    assert not any(TREASURE in row for row in environment.public_map())
    with pytest.raises(ValueError):
        environment.scan([(-1, 0)])
    with pytest.raises(ValueError):
        environment.move(environment.position)


def test_astar_prefers_detour_to_trap_but_can_cross_if_required():
    assert astar([["", "X", ""], ["", "", ""], ["#", "#", "#"]], (0, 0), (0, 2)) == [
        (0, 0), (1, 0), (1, 1), (1, 2), (0, 2)]
    assert astar([["", "X", ""], ["#", "#", "#"], ["#", "#", "#"]], (0, 0), (0, 2)) == [
        (0, 0), (0, 1), (0, 2)]


def test_environment_charges_traps_each_entry_and_collects_only_once():
    environment = Environment()
    environment.position = (0, 0)
    environment.grid[0][:3] = [START, TRAP, TREASURE]
    assert not environment.move((0, 1))
    assert environment.move((0, 2))
    assert not environment.move((0, 1))
    assert not environment.move((0, 2))
    assert environment.triggered == 2
    assert environment.collected == 1


@pytest.mark.parametrize("noise", NOISE_LEVELS)
def test_complete_run_reset_metrics_and_entropy(noise):
    session = BayesianSession(0, "mixed", NOISE_LEVELS[noise])
    result = session.run()
    assert result["success"]
    assert result["accuracy"] == 1
    assert result["final_entropy"] == pytest.approx(0)
    assert result["score"] == pytest.approx(10 * result["treasures"] - 5 * result["traps"]
                                            - result["moves"] / 2 - result["seconds"] / 2)
    # the prior, one point per scan, one per pickup
    assert len(session.entropy_history) == 1 + session.scans + result["treasures"]
    assert session.entropy_history[-1]["entropy"] == result["final_entropy"]
    assert session.entropy_history[-1]["moves"] == result["moves"]
    assert len(session.path) == session.moves + 1
    assert "after_10_scans" in session.snapshots
    assert "first_detection_before_confirmation" in session.snapshots
    events = session.events.copy()
    session.reset()
    session.run()
    assert session.events == events
    session.reset(seed=1, sensor=SensorModel(0.05, 0.05), configuration="dense")
    assert session.moves == session.scans == session.environment.collected == 0
    assert session.seed == 1 and session.configuration == "dense"
    assert session.sensor.false_positive == 0.05


def test_move_cap_stops_and_keeps_failure_visible():
    session = BayesianSession(max_moves=1)
    result = session.run()
    assert result["moves"] == 1
    assert not result["success"]
    assert result["capped"]
    assert session.entropy_history[-1] == dict(scan=1, moves=1, entropy=result["final_entropy"])
    assert not session.step()


def test_policy_does_not_receive_hidden_treasure_grid():
    session = BayesianSession()
    assert all(TREASURE not in row for row in session.grid)
    assert all(session.grid[row][col] not in (STATIC_WALLS, START, TRAP)
               for row, col in session.belief.evidence)


@pytest.mark.parametrize("seed,noise", [(3, "low"), (6, "low"), (8, "low"), (4, "medium"),
                                       (1, "high"), (3, "high"), (8, "high"), (9, "high")])
def test_committed_goal_prevents_oscillation_in_dense_maps(seed, noise):
    session = BayesianSession(seed, "dense", NOISE_LEVELS[noise])
    assert session.run()["success"]

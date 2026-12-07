import pytest

from bayesian.environment import NOISE_LEVELS
from bayesian.plots import save_plots, treasure_markers
from bayesian.session import BayesianSession


def test_markers_show_the_truth_as_it_was_at_each_snapshot():
    session = BayesianSession(0, "mixed", NOISE_LEVELS["medium"])
    session.run()
    treasures = sorted(session.environment.treasure_positions)
    assert len(treasures) == 3  # still known after every one has been collected
    assert treasure_markers(session, "initial") == (treasures, [])
    assert treasure_markers(session, "first_detection_before_confirmation") == (treasures, [])
    session.snapshot_moves["after_10_scans"] = session.moves
    assert treasure_markers(session, "after_10_scans") == ([], treasures)


@pytest.mark.parametrize("max_moves", [1, 800])
def test_plots_are_written_even_when_nothing_was_detected(tmp_path, max_moves):
    pytest.importorskip("matplotlib")
    session = BayesianSession(max_moves=max_moves)
    session.run()
    save_plots(session, tmp_path)
    assert (tmp_path / "belief_heatmaps.png").stat().st_size > 0
    assert (tmp_path / "entropy.png").stat().st_size > 0

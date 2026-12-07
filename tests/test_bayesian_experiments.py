import json

from bayesian.experiments import noise_table, run_experiments, summary_table


def test_matrix_exports_all_runs_including_failures(tmp_path):
    results = run_experiments([0], tmp_path, max_moves=1, plots=False)
    assert len(results) == 9
    assert all(row["capped"] for row in results)
    assert json.loads((tmp_path / "runs.json").read_text()) == results
    assert len((tmp_path / "entropy.csv").read_text().splitlines()) == 28
    assert len(list(tmp_path.glob("*/trace.json"))) == 9
    assert "n/a" in summary_table(results)
    assert "| Low Noise | n/a | n/a | n/a |" in noise_table(results)
    assert noise_table(results) in (tmp_path / "summary.md").read_text()


def test_noise_table_averages_detections_but_scores_accuracy_over_every_run():
    found = dict(noise="low", accuracy=1.0, first_detection=dict(moves=10, scans=8, entropy=4.0))
    missed = dict(noise="low", accuracy=0.0, first_detection=None)
    table = noise_table([found, missed]).splitlines()
    assert table[2:] == ["| Low Noise | 10.0 | 8.0 | 4.00 | 50.0% |"]

import json

from bayesian.experiments import run_experiments, summary_table


def test_matrix_exports_all_runs_including_failures(tmp_path):
    results = run_experiments([0], tmp_path, max_moves=1, plots=False)
    assert len(results) == 9
    assert all(row["capped"] for row in results)
    assert json.loads((tmp_path / "runs.json").read_text()) == results
    assert len((tmp_path / "entropy.csv").read_text().splitlines()) == 19
    assert len(list(tmp_path.glob("*/trace.json"))) == 9
    assert "n/a" in summary_table(results)

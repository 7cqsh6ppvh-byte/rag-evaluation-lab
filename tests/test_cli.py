"""CLI / CI-gate entrypoint tests."""

import json

from rag_lab import cli


def test_cli_gate_passes_against_bundled_baseline(capsys):
    # Default run over the sample corpus should pass the shipped baseline.
    code = cli.main(["--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0
    assert out["gate"]["passed"] is True
    assert out["metrics"]["questions"] == 10


def test_cli_human_readable_output(capsys):
    code = cli.main([])
    captured = capsys.readouterr().out
    assert "RAG Evaluation Run" in captured
    assert "Regression gate:" in captured
    assert code == 0


def test_cli_strict_threshold_can_fail(capsys, tmp_path, monkeypatch):
    # A baseline with an unreachably high hit rate + zero tolerance must fail.
    baseline_file = tmp_path / "baseline.json"
    baseline_file.write_text(
        json.dumps({"metrics": {"avg_hit_rate": 1.0}}), encoding="utf-8"
    )
    monkeypatch.setattr(cli, "load_baseline", lambda: cli_load(baseline_file))
    code = cli.main(["--threshold", "0.0", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1
    assert out["gate"]["passed"] is False


def cli_load(path):
    return json.loads(path.read_text())["metrics"]


def test_cli_update_baseline(tmp_path, monkeypatch, capsys):
    saved = {}

    def fake_save(metrics, path=None):
        saved.update(metrics)
        return tmp_path / "baseline.json"

    monkeypatch.setattr(cli, "save_baseline", fake_save)
    code = cli.main(["--update-baseline"])
    assert code == 0
    assert "avg_hit_rate" in saved
    assert "Baseline updated" in capsys.readouterr().out

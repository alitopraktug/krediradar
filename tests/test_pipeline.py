import subprocess
import sys

import pytest

from krediradar import pipeline


def test_training_only_runs_when_asked():
    assert "train" not in [n for n, _ in pipeline.steps(False)]
    names = [n for n, _ in pipeline.steps(True)]
    assert names.index("check") < names.index("train") < names.index("score")


def test_pipeline_stops_at_the_first_error(monkeypatch):
    ran = []

    def fake_run(command):
        ran.append(command)
        return subprocess.CompletedProcess(command, 1 if len(ran) == 2 else 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["pipeline"])
    with pytest.raises(SystemExit, match="transform"):
        pipeline.main()
    assert len(ran) == 2

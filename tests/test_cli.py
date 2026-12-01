import json
import sys
from unittest.mock import Mock

import pytest

from janitor import __main__ as cli


@pytest.mark.parametrize("report_id", ["", "not-a-run-id"])
def test_invalid_report_never_initializes_cloud_or_runs_cleanup(report_id, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["janitor", "--report", report_id])
    for name in ("load_policy", "GCP", "run"):
        monkeypatch.setattr(cli, name, Mock())

    assert cli.main() == 1
    assert json.loads(capsys.readouterr().out) == {
        "severity": "ERROR",
        "event": "janitor_failure",
        "error": "ValueError",
    }
    cli.load_policy.assert_not_called()
    cli.GCP.assert_not_called()
    cli.run.assert_not_called()


def test_valid_report_reads_durable_object_without_running_cleanup(monkeypatch, capsys):
    run_id = "01234567-89ab-4def-8123-456789abcdef"
    report = {"run_id": run_id.replace("-", ""), "status": "complete"}
    monkeypatch.setattr(sys, "argv", ["janitor", "--report", run_id])
    monkeypatch.setattr(cli, "load_policy", Mock())
    monkeypatch.setattr(cli, "GCP", Mock())
    monkeypatch.setattr(cli, "run", Mock())
    gcp = cli.GCP.return_value
    store = gcp.store.return_value
    store.read.return_value = (report, 1)

    assert cli.main() == 0
    assert json.loads(capsys.readouterr().out) == report
    gcp.verify_project.assert_called_once_with()
    store.read.assert_called_once_with(f"runs/{report['run_id']}.json")
    cli.run.assert_not_called()

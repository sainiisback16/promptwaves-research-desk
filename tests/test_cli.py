"""Command-line interface: works without a browser, validates input, safe exit codes."""
import json

import pytest

from desk.__main__ import main


def test_glossary_in_hindi(capsys):
    assert main(["glossary", "--lang", "hi"]) == 0
    assert "संभावना" in capsys.readouterr().out


@pytest.mark.integration
def test_card_json(capsys):
    assert main(["card", "A12", "--format", "json", "--lang", "hi"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["company_id"] == "A12" and 0.25 <= out["p_final"] <= 0.75 and "card_markdown" in out


def test_card_unknown_company(capsys):
    assert main(["card", "ZZZ"]) == 2
    assert "not in this dataset" in capsys.readouterr().err


def test_bad_dataset_name_is_refused(capsys):
    assert main(["run", "--data", "../../etc"]) == 2
    assert "Dataset name" in capsys.readouterr().err


def test_shock_validation_errors(capsys):
    assert main(["shock", "--text", "x", "--source-type", "social", "--company", "ZZZ"]) == 2
    assert "not in this dataset" in capsys.readouterr().err


@pytest.mark.integration
def test_shock_json_fake_news_changes_nothing(capsys):
    assert main(["shock", "--text", "A12 CFO arrested for fraud, sources say", "--source-type", "social",
                 "--company", "A12", "--format", "json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["firewall_verdict"] == "rejected" and out["influenced_forecasts"] is False


def test_bad_choice_is_rejected_by_argparse():
    with pytest.raises(SystemExit):
        main(["card", "A12", "--lang", "fr"])

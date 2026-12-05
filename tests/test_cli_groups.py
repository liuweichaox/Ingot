import pytest

from ingot_cli import main


@pytest.mark.parametrize(("group", "action"), [
    ("research", "init"), ("research", "freeze"), ("research", "renew"),
    ("research", "status"), ("research", "campaign-init"),
    ("research", "campaign-head"), ("research", "campaign-commit"),
    ("discover", "screen"), ("experiment", "propose"),
    ("experiment", "review"), ("experiment", "feedback"),
    ("evidence", "verify"), ("evidence", "replay"),
    ("evidence", "replay-history"), ("evidence", "verify-source"),
])
def test_group_action_help(group, action, capsys):
    with pytest.raises(SystemExit) as error:
        main([group, action, "--help"])
    assert error.value.code == 0
    assert f"ingot {group} {action}" in capsys.readouterr().out


def test_group_rejects_other_actions():
    with pytest.raises(SystemExit) as error:
        main(["evidence", "init"])
    assert error.value.code == 2


def test_legacy_help(capsys):
    with pytest.raises(SystemExit) as error:
        main(["industrial", "init", "--help"])
    assert error.value.code == 0
    assert "ingot industrial init" in capsys.readouterr().out

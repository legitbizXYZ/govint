import typer
from typer.testing import CliRunner

from govint import theme
from govint.cli import app


def _names() -> set[str]:
    cmds = {i.name or typer.main.get_command_name(i.callback.__name__) for i in app.registered_commands}
    return cmds | {i.name for i in app.registered_groups}


def test_every_command_has_a_panel():
    listed = [c for cmds in theme.PANELS.values() for c in cmds]
    assert len(listed) == len(set(listed)), "command listed in two panels"
    assert _names() == set(listed)


def test_help_is_branded_and_plain_when_piped():
    out = CliRunner().invoke(app, ["--help"]).output
    assert "GOVINT" in out and theme.BRAND_TAG in out and theme.BRAND_PLUG in out
    assert "tip ›" in out
    for panel in theme.PANELS:
        assert panel in out
    assert "\x1b[" not in out
    assert max(len(line) for line in out.splitlines()) <= theme.MAX_WIDTH

"""legit{biz} house style for govint's help screens.

Research Noir palette, shared with doxxx and lockbox: emerald #10b981 on black,
zinc greys, amber for warnings. Every colour govint's help uses comes from
here. Rich already keeps NO_COLOR and piped output plain.
"""

from __future__ import annotations

import pkgutil
import random
import shutil
import sqlite3

import typer
import typer.rich_utils as ru
from rich.console import Console
from rich.rule import Rule
from rich.text import Text
from typer.core import TyperGroup

from . import __version__

EMERALD = "#10b981"
EMERALD_DIM = "#059669"
FG = "#e4e4e7"      # zinc-200
MUTED = "#a1a1aa"   # zinc-400
DIM = "#71717a"     # zinc-500
BORDER = "#3f3f46"  # zinc-700
AMBER = "#f59e0b"   # amber-500

BRAND_TAG = "legit{biz} —research"
BRAND_URL = "research.legitbiz.xyz"
BRAND_PLUG = "we find it before they do."
TAGLINE = "the paper trail is public. read it."
MAX_WIDTH = 80

# Help panels, in display order, and the commands in each. Every command must
# be listed (tests/test_theme.py checks this).
PANELS: dict[str, tuple[str, ...]] = {
    "pivot & report": ("pivot", "brief", "screen", "grep", "court"),
    "who they are": ("edgar", "lei", "sam", "shells", "offshore", "fara"),
    "follow the money": ("spend", "fec", "lobby", "ppp", "congress"),
    "what they own": ("tail", "sky", "near", "leaks"),
    "setup": ("config", "sync", "mirror", "status", "watch"),
}

# One is shown per help screen. Keep each accurate for the current release.
FIELD_TIPS = (
    'govint brief "Acme Corp" -o acme.md writes a sourced dossier.',
    'govint pivot "Acme Corp" fans one name out across every source.',
    "run govint sync once and screen works fully offline.",
    "govint config ntfy <topic> pushes watch alerts to your phone.",
    "govint --json <command> gives machine-readable output.",
)


def panel_title(name: str) -> str:
    return f"[{EMERALD}]●[/] [bold {FG}]{name}[/]"


def _width() -> int:
    return min(MAX_WIDTH, shutil.get_terminal_size((MAX_WIDTH, 24)).columns)


def apply() -> None:
    """Point Typer's Rich help styles at the house palette."""
    ru.MAX_WIDTH = _width()
    ru.STYLE_OPTION = f"bold {EMERALD}"
    ru.STYLE_SWITCH = f"bold {EMERALD}"
    ru.STYLE_NEGATIVE_OPTION = f"bold {EMERALD_DIM}"
    ru.STYLE_NEGATIVE_SWITCH = f"bold {EMERALD_DIM}"
    ru.STYLE_TYPES = DIM
    ru.STYLE_TYPES_SEPARATOR = BORDER
    ru.STYLE_USAGE = f"bold {DIM}"
    ru.STYLE_USAGE_COMMAND = f"bold {EMERALD}"
    ru.STYLE_HELPTEXT_FIRST_LINE = FG
    ru.STYLE_HELPTEXT = MUTED
    ru.STYLE_OPTION_HELP = MUTED
    ru.STYLE_OPTION_DEFAULT = DIM
    ru.STYLE_OPTION_ENVVAR = DIM
    ru.STYLE_REQUIRED_SHORT = AMBER
    ru.STYLE_REQUIRED_LONG = AMBER
    ru.STYLE_OPTIONS_PANEL_BORDER = BORDER
    ru.STYLE_COMMANDS_PANEL_BORDER = BORDER
    ru.STYLE_COMMANDS_TABLE_FIRST_COLUMN = f"bold {EMERALD}"
    ru.STYLE_ERRORS_PANEL_BORDER = AMBER
    ru.STYLE_ABORTED = AMBER
    ru.OPTIONS_PANEL_TITLE = panel_title("options")
    ru.ARGUMENTS_PANEL_TITLE = panel_title("arguments")


def group_commands(app: typer.Typer) -> None:
    """Assign each top-level command and sub-app to its help panel."""
    order = [cmd for cmds in PANELS.values() for cmd in cmds]
    panel_of = {cmd: panel_title(p) for p, cmds in PANELS.items() for cmd in cmds}

    def name_of(info) -> str:
        return info.name or typer.main.get_command_name(info.callback.__name__)

    # Typer shows panels in the order their first command appears.
    app.registered_commands.sort(key=lambda i: order.index(n) if (n := name_of(i)) in order else len(order))
    for info in app.registered_commands:
        info.rich_help_panel = panel_of.get(name_of(info))
    for info in app.registered_groups:
        info.rich_help_panel = panel_of.get(info.name)


WORDMARK = (
    " ██████╗  ██████╗ ██╗   ██╗██╗███╗   ██╗████████╗",
    "██╔════╝ ██╔═══██╗██║   ██║██║████╗  ██║╚══██╔══╝",
    "██║  ███╗██║   ██║██║   ██║██║██╔██╗ ██║   ██║   ",
    "██║   ██║██║   ██║╚██╗ ██╔╝██║██║╚██╗██║   ██║   ",
    "╚██████╔╝╚██████╔╝ ╚████╔╝ ██║██║ ╚████║   ██║   ",
    " ╚═════╝  ╚═════╝   ╚═══╝  ╚═╝╚═╝  ╚═══╝   ╚═╝   ",
)
FULL_BANNER_MIN_WIDTH = 76

# Bulk datasets `govint sync` downloads: (name, file in the data dir, table in
# datasets.sqlite or None when the file alone means synced).
OFFLINE_DATASETS = (
    ("csl", "csl.json", None),
    ("faa", "datasets.sqlite", "faa_master"),
    ("fara", "datasets.sqlite", "fara_principals"),
    ("offshore", "icij.sqlite", None),
    ("ppp", "ppp.sqlite", None),
)


def count_sources() -> int:
    """Source modules in govint.sources (base.py is shared plumbing)."""
    from . import sources

    return sum(1 for m in pkgutil.iter_modules(sources.__path__) if m.name != "base")


def count_synced() -> int:
    """How many offline datasets are on disk. Never creates or writes anything."""
    from .config import _data_dir

    data, n = _data_dir(), 0
    for _, fname, table in OFFLINE_DATASETS:
        f = data / fname
        if not f.exists():
            continue
        if table is None:
            n += 1
            continue
        try:
            with sqlite3.connect(f"{f.as_uri()}?mode=ro", uri=True) as db:
                n += db.execute("select 1 from sqlite_master where type='table' and name=?",
                                (table,)).fetchone() is not None
        except sqlite3.Error:
            pass
    return n


def _console() -> Console:
    return Console(width=_width(), highlight=False)


def print_full_banner(con: Console) -> None:
    """Wordmark, stats strip, plug and one field tip (falls back to one line)."""
    rule = Rule(characters="─", style=BORDER)
    con.print()
    if con.width < FULL_BANNER_MIN_WIDTH:
        head = Text(" ▌", style=EMERALD)
        head.append("GOVINT", style=f"bold {EMERALD}")
        head.append(f" v{__version__}  ", style=DIM)
        head.append(BRAND_TAG, style=f"bold {FG}")
        con.print(head, no_wrap=True, overflow="crop")
    else:
        side = (Text(f"v{__version__}", style=DIM), Text("public-records osint", style=MUTED),
                Text("{zero paywalls}", style=EMERALD_DIM), Text("{no keys to start}", style=EMERALD_DIM),
                Text(""), Text(""))
        for i, (mark, extra) in enumerate(zip(WORDMARK, side)):
            line = Text(" ")
            line.append(mark, style=f"bold {EMERALD}" if i < 5 else EMERALD_DIM)
            line.append("     ")
            line.append_text(extra)
            con.print(line, no_wrap=True, overflow="crop")
    con.print(Text(f" {TAGLINE}", style=MUTED))

    synced = count_synced()
    stats = Text(" ")
    for value, label in ((sum(map(len, PANELS.values())), "commands"), (count_sources(), "sources")):
        stats.append("● ", style=EMERALD)
        stats.append(str(value), style=f"bold {FG}")
        stats.append(f" {label}   ", style=MUTED)
    done = synced == len(OFFLINE_DATASETS)
    stats.append("● " if done else "▲ ", style=EMERALD if done else AMBER)
    stats.append(f"offline: {synced}/{len(OFFLINE_DATASETS)} synced", style=DIM)
    if not done:
        stats.append(" (govint sync)", style=DIM)
    con.print(rule)
    con.print(stats, no_wrap=True, overflow="ellipsis")
    con.print(rule)

    plug = Text(" ┃ ", style=EMERALD)
    plug.append(BRAND_TAG, style=f"bold {FG}")
    plug.append("   ")
    plug.append(BRAND_URL, style=f"underline {EMERALD}")
    con.print(plug, no_wrap=True, overflow="ellipsis")
    con.print(Text(" ┃ ", style=EMERALD) + Text(BRAND_PLUG, style=MUTED))
    tip = Text(" tip › ", style=f"bold {EMERALD}")
    tip.append(random.choice(FIELD_TIPS), style=DIM)
    con.print(tip, no_wrap=True, overflow="ellipsis")


class BrandedGroup(TyperGroup):
    """Top-level help: the full house banner, then Typer's grouped panels."""

    def format_help(self, ctx, formatter) -> None:
        print_full_banner(_console())
        super().format_help(ctx, formatter)

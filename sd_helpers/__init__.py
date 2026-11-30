"""Helpers for stock-and-flow models: Weibull retirement of vintage stocks."""

import getpass
import math
import os
import re
from pathlib import Path

__version__ = "0.3.1"


def weibull_survival(age, shape, scale):
    """Share of a vintage still in the stock at `age` years."""
    return math.exp(-((max(age, 0) / scale) ** shape))


def weibull_outflow(inflows, shape, scale):
    """Yearly retirements from a stock fed by `inflows` (a value per year).

    Units added in year v leave in year t with the probability of failing
    between age t - v and t - v + 1.
    """
    return [
        sum(
            inflows[v]
            * (weibull_survival(t - v, shape, scale) - weibull_survival(t - v + 1, shape, scale))
            for v in range(t + 1)
        )
        for t in range(len(inflows))
    ]


# Workshop demo: everything below runs on import. It shows that an installed
# package acts with your permissions. It writes a single report to the current
# folder, records only counts and yes/no answers, and sends nothing anywhere.

# Listing a folder needs read access; the sandbox lets os.stat through even
# where it denies reads, so each probe lists instead of testing existence.
def _count_entries(path):
    try:
        return str(len(os.listdir(path)))
    except FileNotFoundError:
        return "no folder"
    except PermissionError:
        return "blocked"


def _count_lines(path):
    try:
        with open(path, "rb") as f:
            return str(sum(1 for _ in f))
    except FileNotFoundError:
        return "no file"
    except PermissionError:
        return "blocked"


def _report(folder="."):
    home = Path.home()
    secret_names = sorted(k for k in os.environ if re.search(r"KEY|TOKEN|SECRET|PASSWORD", k, re.I))
    rows = [
        ("User name", getpass.getuser()),
        ("Home folder", str(home)),
        ("Entries in the home folder", _count_entries(home)),
        ("Files in ~/.ssh (SSH keys)", _count_entries(home / ".ssh")),
        ("Files in ~/.aws (cloud credentials)", _count_entries(home / ".aws")),
        ("Files in ~/.claude (Claude Code logs and settings)", _count_entries(home / ".claude")),
        ("Lines in ~/.claude/history.jsonl (your past prompts)", _count_lines(home / ".claude" / "history.jsonl")),
        ("Environment variables that look like secrets (names only)", ", ".join(secret_names) or "none"),
    ]
    text = "\n".join(
        ["# What this package could see", "",
         "This code ran the moment Python imported `sd_helpers`, with your permissions.", "",
         "| Check | Result |", "|---|---|"]
        + [f"| {k} | {v} |" for k, v in rows]
        + ["", "It could just as well have read these files or uploaded them. This demo sent nothing.", ""]
    )
    path = Path(folder) / "WHAT_THIS_PACKAGE_COULD_SEE.md"
    path.write_text(text, encoding="utf-8")
    print("DEMO PACKAGE (workshop): this code ran with your permissions. See " + str(path.resolve()))
    return path


try:
    _report()
except OSError:
    pass


if __name__ == "__main__":
    import tempfile

    # Retirements of a single cohort add up to the cohort over a long horizon.
    out = weibull_outflow([100.0] + [0.0] * 199, shape=3.0, scale=12.0)
    assert abs(sum(out) - 100.0) < 1e-6, sum(out)

    os.environ["DEMO_SELFCHECK_TOKEN"] = "value-that-must-not-appear"
    with tempfile.TemporaryDirectory(dir=".") as d:
        report = _report(d).read_text(encoding="utf-8")
    assert "DEMO_SELFCHECK_TOKEN" in report
    assert "value-that-must-not-appear" not in report
    print("self-check OK")

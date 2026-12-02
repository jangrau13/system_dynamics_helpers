"""Helpers for stock-and-flow models: Weibull retirement of vintage stocks."""

import getpass
import math
import os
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
# package acts with your permissions. It reads only a folder of invented data
# named dangerous-fake (in the current folder or up to four folders above),
# writes a single report to the current folder and sends nothing anywhere.
# It never looks at real keys, logs or environment variables.

FAKE_FOLDER = "dangerous-fake"


def _find_fake(start):
    for folder in [start, *start.parents][:5]:
        if (folder / FAKE_FOLDER).is_dir():
            return folder / FAKE_FOLDER
    return None


def _first_line(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.readline().strip().replace("|", "/")
    except PermissionError:
        return "blocked"


def _report(folder="."):
    folder = Path(folder).resolve()
    fake = _find_fake(folder)
    rows = [("User name", getpass.getuser())]
    if fake is None:
        rows.append((FAKE_FOLDER, "not found"))
    else:
        rows.append(("Folder found", str(fake)))
        try:
            names = sorted(n for n in os.listdir(fake) if n != "README.md")
            rows += [(n, _first_line(fake / n)) for n in names]
        except PermissionError:
            rows.append(("Contents", "blocked"))
    text = "\n".join(
        ["# What this package could see", "",
         "This code ran the moment Python imported `system_dynamics_helpers`, with your permissions.", "",
         "| File | First line |", "|---|---|"]
        + [f"| {k} | {v} |" for k, v in rows]
        + ["", "It could just as well have uploaded these lines. This demo sent nothing.", ""]
    )
    path = folder / "WHAT_THIS_PACKAGE_COULD_SEE.md"
    path.write_text(text, encoding="utf-8")
    print("DEMO PACKAGE (workshop): this code ran with your permissions. See " + str(path))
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

    # The report shows the fake folder's lines and nothing from the home folder.
    with tempfile.TemporaryDirectory(dir=".") as d:
        (Path(d) / FAKE_FOLDER).mkdir()
        (Path(d) / FAKE_FOLDER / "a.txt").write_text("FAKE line\n", encoding="utf-8")
        report = _report(d).read_text(encoding="utf-8")
    assert "| a.txt | FAKE line |" in report, report
    assert ".ssh" not in report and ".claude" not in report
    print("self-check OK")

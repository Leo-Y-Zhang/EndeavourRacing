# Endeavour Racing

**Live:** [Team website](https://leo-y-zhang.github.io/EndeavourRacing/website/) · [Precision Lap game](https://leo-y-zhang.github.io/EndeavourRacing/precision-lap/) · [Mission Control dashboard](https://leo-y-zhang.github.io/EndeavourRacing/mission-control/)

Three web apps made for Endeavour Racing, a team of six in STEM Racing (formerly F1 in Schools).
In 2026 the team won its regional final with Best Engineered Car, then Best Portfolios at the UK
National Finals (Development Class). The apps are the team's **website**, **Precision Lap**, a game
in which you set up a car and guess its lap time, and **Mission Control**, a dashboard for the
project's tasks, risks and budget.

<img alt="The Endeavour Racing team website" src="docs/media/endeavour-website.webp" width="100%">

<img alt="Mission Control: project health, activity log and deadlines" src="docs/media/endeavour-mission.webp" width="49.6%"> <img alt="Precision Lap: the lap-time game" src="docs/media/endeavour-lap.webp" width="49.6%">

<sub>The website, Mission Control and Precision Lap, as deployed.</sub>

## Sub-projects
- `website/`         - team marketing site (from EndeavourRacingWebsite)
- `precision-lap/`   - lap-time guessing game (from EndeavourPrecisionLap)
- `mission-control/` - project / task / risk / budget dashboard (from EndeavourMissionControl)

The three were imported from separate repositories as one squashed commit; the root commit message
records why the original histories are not preserved.

## Running any of them

Each app is one self-contained `index.html` with its stylesheet and its whole program inlined.
There is no build step, no package manager and nothing to install, so opening the file is the
entire procedure:

```bash
git clone https://github.com/Leo-Y-Zhang/EndeavourRacing.git
cd EndeavourRacing

open website/index.html        # macOS
xdg-open website/index.html    # Linux
start website/index.html       # Windows, or double-click it, or run website\start.bat
```

The same three commands work for `precision-lap/index.html` and `mission-control/index.html`.
Each page loads its typefaces from the `fonts/` folder beside it (SIL Open Font License copies,
licences included) and falls back to system fonts if that folder is missing; nothing is fetched
from a third party, and no page has a backend.

## Checking them

Nothing here is compiled, so a stray brace in an inline script leaves a page that loads, renders
its markup, and does nothing at all. `tools/check_pages.py` is the only thing standing between
that and a commit: it checks tag balance, compiles every inline script the way a browser does
rather than the way `node --check` does, compiles every inline event handler (`onclick="..."`)
the way a browser compiles an attribute, and confirms that in-page anchors and local file
references resolve.

```bash
python tools/check_pages.py
```

Sixteen checks, about a second. It needs Python 3.9 or newer
(standard library only, no `pip install`) and Node on `PATH` -- Node is what parses the inline
scripts, and the run fails rather than skips when it is missing. CI pins Python 3.13 and Node 22.

Two flags cover what the push gate deliberately leaves out:

```bash
python tools/check_pages.py --strict   # also fail if a page references an external origin
python tools/check_pages.py --links    # also request every outbound URL in the pages
```

`--links` runs weekly on a schedule instead of on push, because somebody else's server being down
is not a defect in this repository.

`check_pages.py` proves each page parses; `tools/smoke_pages.py` proves each one works. It serves
the repository the way GitHub Pages does and drives every app in a headless browser: the pages
load with no console error, the Precision Lap game runs from driver registration to a scored lap
and the leaderboard and a fixed lap gives fixed points, Mission Control's tabs, edit mode, new tasks and risks, and saving
work, and the website's navigation,
phone menu and contact form work (a valid message is handed to the visitor's email app,
addressed and filled in; the link is checked, never followed). It also fails if any page asks another origin for
anything, which holds the pages to the promise above.

```bash
python -m pip install -r tools/requirements-smoke.txt
python -m playwright install chromium
python tools/smoke_pages.py
```

Forty-eight checks, about twenty seconds. Set `SMOKE_BROWSER_CHANNEL=msedge` (or `chrome`) to use
an installed browser instead of downloading one. CI runs both scripts on every push.

## Licence

The root `LICENSE` is the licence for this repository: source-available, no reuse rights granted.
Read it, run it, check it. It does not cover the typefaces (SIL Open Font License, texts beside
them) or the sponsor and partner logos in `website/index.html`, which belong to their owners.

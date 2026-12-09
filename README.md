# Endeavour Racing

**Live:** [Team website](https://leo-y-zhang.github.io/EndeavourRacing/website/) · [Precision Lap game](https://leo-y-zhang.github.io/EndeavourRacing/precision-lap/) · [Mission Control dashboard](https://leo-y-zhang.github.io/EndeavourRacing/mission-control/)

Combined home for the Endeavour Racing team: the marketing **website**, the **Precision Lap**
setup-and-guess game, and the **Mission Control** dashboard. Imported from three separate
repositories as one squashed commit; the root commit message records why the original histories
are not preserved.

<img alt="The Endeavour Racing team website" src="docs/media/endeavour-website.webp" width="100%">

<img alt="Mission Control: project health, activity log and deadlines" src="docs/media/endeavour-mission.webp" width="49.6%"> <img alt="Precision Lap: the lap-time game" src="docs/media/endeavour-lap.webp" width="49.6%">

<sub>The website, Mission Control and Precision Lap, as deployed.</sub>

## Sub-projects
- `website/`         - team marketing site (from EndeavourRacingWebsite)
- `precision-lap/`   - lap-time guessing game (from EndeavourPrecisionLap)
- `mission-control/` - project / task / risk / budget dashboard (from EndeavourMissionControl)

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

Sixteen checks, about a second, and it is the whole test suite. It needs Python 3.9 or newer
(standard library only, no `pip install`) and Node on `PATH` -- Node is what parses the inline
scripts, and the run fails rather than skips when it is missing. CI pins Python 3.13 and Node 22.

Two flags cover what the push gate deliberately leaves out:

```bash
python tools/check_pages.py --strict   # also fail if a page references an external origin
python tools/check_pages.py --links    # also request every outbound URL in the pages
```

`--links` runs weekly on a schedule instead of on push, because somebody else's server being down
is not a defect in this repository.

## Licence

The root `LICENSE` is the complete licence for everything in this repository: source-available,
no reuse rights granted. Read it, run it, check it. The sponsor and partner logos embedded in
`website/index.html` remain the property of their owners and are not covered by it.

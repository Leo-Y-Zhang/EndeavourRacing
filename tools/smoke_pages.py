"""Browser smoke tests for the three single-file apps.

check_pages.py proves each page parses. This proves each one works: it serves the
repository the way GitHub Pages does, opens every app in a headless browser, and
drives it the way a visitor would.

    python tools/smoke_pages.py

Needs the `playwright` package and a Chromium (`tools/requirements-smoke.txt`,
then `python -m playwright install chromium`). Set SMOKE_BROWSER_CHANNEL=msedge
(or chrome) to use an installed browser instead of Playwright's own build.

Every page must load and run without a console error or an uncaught exception,
and without requesting anything from another origin: the pages promise that
nothing is fetched from a third party, and this holds them to it.
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = re.compile(r"\bactive\b")
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def step(name: str, fn) -> None:
    """Run one interaction or assertion; a Playwright timeout is a failure, not a crash."""
    try:
        fn()
        check(name, True)
    except (AssertionError, PlaywrightError) as e:
        check(name, False, str(e).splitlines()[0][:200])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:  # keep the test output readable
        pass


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(Quiet, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


class Watched:
    """A fresh browser context (empty storage) that records what a visitor would never see."""

    def __init__(self, browser, base: str, **context_args) -> None:
        self.ctx = browser.new_context(**context_args)
        self.errors: list[str] = []
        self.external: list[str] = []
        self.missing: list[str] = []
        local = urlparse(base).netloc

        def route(r):
            url = r.request.url
            if urlparse(url).path == "/favicon.ico":
                return r.fulfill(status=204)   # the browser asks on its own; no app links one
            if urlparse(url).netloc != local:
                self.external.append(url)
                return r.abort()
            return r.continue_()

        self.ctx.route("**/*", route)
        self.page = self.ctx.new_page()
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("pageerror", lambda e: self.errors.append(f"uncaught: {e}"))
        self.page.on("response", lambda r: r.status >= 400 and self.missing.append(f"{r.status} {r.url}"))

    def finish(self, app: str) -> None:
        check(f"{app}: no console errors or uncaught exceptions", not self.errors,
              "; ".join(self.errors[:3]))
        check(f"{app}: every local file it asked for exists", not self.missing,
              "; ".join(self.missing[:3]))
        check(f"{app}: nothing requested from another origin", not self.external,
              "; ".join(self.external[:3]))
        self.ctx.close()


def website(browser, base: str) -> None:
    print("website")
    w = Watched(browser, base, viewport={"width": 1366, "height": 900})
    p = w.page
    step("website: loads with its hero", lambda: (p.goto(f"{base}/website/"),
                                                  expect(p.locator("#hero")).to_be_visible()))
    for sid in ("about", "achievements", "story", "team", "sponsors", "contact"):
        step(f"website: section #{sid} is on the page", lambda sid=sid: expect(p.locator(f"#{sid}")).to_have_count(1))

    def nav_to_team():
        p.locator('.nav-links a[href="#team"]').click()
        expect(p.locator('.nav-links a[href="#team"]')).to_have_class(ACTIVE, timeout=5000)
    step("website: the Team link scrolls to the team and marks itself active", nav_to_team)

    def empty_form_is_refused():
        p.locator("#cf-submit").click()
        for fid in ("cf-name", "cf-email", "cf-subject", "cf-message"):
            expect(p.locator(f"#{fid}")).to_have_class(re.compile(r"\berror\b"))
        expect(p.locator("#cf-success")).to_be_hidden()
    step("website: an empty contact form is refused, field by field", empty_form_is_refused)

    def valid_message_reaches_email():
        # The site has no backend, so the only honest delivery is the visitor's own email app,
        # addressed to the team with their message filled in. A form that thanks the visitor
        # for a message that went nowhere loses it silently. The link is checked, never
        # followed: following a mailto: link would start the computer's own mail program.
        p.locator("#cf-name").fill("Test Visitor")
        p.locator("#cf-email").fill("visitor@example.com")
        p.locator("#cf-subject").fill("Sponsorship")
        p.locator("#cf-message").fill("We would like to talk about sponsoring the car.")
        p.locator("#cf-submit").click()
        expect(p.locator("#cf-success")).to_be_visible()
        expect(p.locator("#cf-mailto")).to_have_attribute("href", re.compile(
            r"^mailto:endeavourracing@gmail\.com\?subject=Sponsorship&body=We%20would%20like%20to%20talk"
            r".*Test%20Visitor.*visitor%40example\.com"))
        expect(p.locator("#cf-success")).not_to_contain_text("Message Sent")
        assert p.url.startswith(base), f"the form navigated away to {p.url}"
    step("website: a valid message is handed to the visitor's email app, not dropped", valid_message_reaches_email)
    w.finish("website")

    print("website (phone width)")
    m = Watched(browser, base, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    q = m.page

    def menu_opens_and_closes():
        q.goto(f"{base}/website/")
        q.locator("#hamburger").click()
        expect(q.locator("#mobile-menu")).to_have_class(re.compile(r"\bopen\b"))
        expect(q.locator("#hamburger")).to_have_attribute("aria-expanded", "true")
        q.keyboard.press("Escape")
        expect(q.locator("#mobile-menu")).not_to_have_class(re.compile(r"\bopen\b"))
    step("website: the phone menu opens and Escape closes it", menu_opens_and_closes)

    def sponsors_fit():
        # The page hides what sticks out sideways, so a cut card is only seen by measuring it.
        q.set_viewport_size({"width": 320, "height": 700})
        cut = q.evaluate("""() => [...document.querySelectorAll('.sponsor-card, .sponsor-card *')]
            .filter(e => e.getBoundingClientRect().right > innerWidth).length""")
        assert cut == 0, f"{cut} parts of the sponsor cards are cut off at 320 pixels"
    step("website: no sponsor is cut off on a phone 320 pixels wide", sponsors_fit)
    m.finish("website (phone width)")


def precision_lap(browser, base: str) -> None:
    print("precision-lap")
    w = Watched(browser, base, viewport={"width": 1366, "height": 900})
    p = w.page

    def screen(sid: str):
        expect(p.locator(f"#{sid}")).to_have_class(ACTIVE, timeout=10000)

    step("precision-lap: loads on the intro screen", lambda: (p.goto(f"{base}/precision-lap/"), screen("intro")))
    step("precision-lap: Start Session opens driver registration",
         lambda: (p.get_by_role("button", name="START SESSION").click(), screen("driver")))

    def register():
        expect(p.locator("#teamsGrid .team-btn")).not_to_have_count(0)
        p.locator("#initInput").fill("tst")
        p.locator("#initInput").dispatch_event("input")
        expect(p.locator("#initLive")).to_have_text("T.S.T")
        p.get_by_role("button", name="CONFIRM DRIVER").click()
        screen("reveal")
        expect(p.locator("#revName")).not_to_have_text("—")
    step("precision-lap: initials and team registered; a circuit is revealed", register)

    def strategy():
        p.get_by_role("button", name="BEGIN STRATEGY").click()
        screen("s-tyre")
        p.locator("#ti-S").click()
        expect(p.locator("#ti-S")).to_have_class(re.compile(r"\bsel\b"))
        p.get_by_role("button", name="CONFIRM COMPOUND").click()
        screen("s-fuel")
        p.locator(".fuel-item").first.click()
        p.get_by_role("button", name="CONFIRM FUEL").click()
        screen("s-ers")
        p.locator("#ersCard").click()
        expect(p.locator("#ersState")).to_have_text("DEPLOYED")
        p.get_by_role("button", name="CONFIRM ERS").click()
        screen("s-drs")
        p.locator("#drsCard").click()
        p.get_by_role("button", name="CONFIRM DRS").click()
        screen("s-predict")
    step("precision-lap: tyre, fuel, ERS and DRS chosen in order", strategy)

    def refuses_no_guess():
        p.locator("#guessInput").fill("")
        p.get_by_role("button", name="EXECUTE STRATEGY").click()
        p.wait_for_timeout(400)
        screen("s-predict")
    step("precision-lap: Execute without a lap time stays on the prediction", refuses_no_guess)

    def guess_and_score():
        p.locator("#guessInput").fill("90")
        p.get_by_role("button", name="EXECUTE STRATEGY").click()
        screen("countdown")
        screen("result")
        expect(p.locator("#rActual")).to_have_text(re.compile(r"^\d+\.\d{3}s$"))
        expect(p.locator("#rGuess")).to_have_text("90.0s")
        expect(p.locator("#rPts")).to_have_text(re.compile(r"^\d+ / 1000 PTS$"))
        expect(p.locator("#rGrade")).not_to_have_text("—")
    step("precision-lap: a guess is simulated, compared and scored", guess_and_score)

    def leaderboard():
        p.get_by_role("button", name="LEADERBOARD").click()
        screen("leaderboard")
        expect(p.locator("#lbList .lb-row")).to_have_count(1)
        expect(p.locator("#lbList .lb-init")).to_have_text("TST")
        expect(p.locator("#sessionTbody tr")).to_have_count(1)
    step("precision-lap: the run reaches the leaderboard and the session table", leaderboard)

    def next_player():
        p.get_by_role("button", name="NEXT PLAYER").click()
        screen("driver")
        expect(p.locator("#initLive")).to_have_text("?")
    step("precision-lap: Next Player returns to a clean registration", next_player)

    def by_keyboard():
        """The pickers are styled <div>s. A press reaches one only if it can take focus."""
        chosen = re.compile(r"\bsel\b")
        p.locator("#initInput").fill("KEY")
        team = p.locator("#teamsGrid .team-btn").last
        team.press("Enter")
        expect(team).to_have_class(chosen)
        p.get_by_role("button", name="CONFIRM DRIVER").press("Enter")
        p.get_by_role("button", name="BEGIN STRATEGY").press("Enter")
        p.locator("#ti-H").press("Enter")
        expect(p.locator("#ti-H")).to_have_class(chosen)
        p.get_by_role("button", name="CONFIRM COMPOUND").press("Enter")
        p.locator("#fi-H").press("Space")
        expect(p.locator("#fi-H")).to_have_class(chosen)
        p.get_by_role("button", name="CONFIRM FUEL").press("Enter")
        for card, state, confirm in (("#ersCard", "#ersState", "CONFIRM ERS"),
                                     ("#drsCard", "#drsState", "CONFIRM DRS")):
            before = p.locator(state).inner_text()
            p.locator(card).press("Space")
            expect(p.locator(state)).not_to_have_text(before)
            p.get_by_role("button", name=confirm).press("Enter")
        screen("s-predict")
    step("precision-lap: every choice can be made from the keyboard", by_keyboard)

    def fixed_lap():
        """Monaco in light rain, no luck and no event. 73.2 + 5 for the rain, + 2.4 - 5 - 5 for the
        intermediates, - 0.5 for low fuel, - 0.9 for ERS, - 0.42 for one DRS zone = 68.780 s."""
        points = {"68.78": 1000, "69.1": 1000, "68.3": 940, "69.9": 940, "70.0": 860, "71.3": 740,
                  "73.3": 580, "75.8": 400, "79.8": 220, "86.8": 60}
        for guess, pts in points.items():
            p.evaluate("""guess => {
                const random = Math.random;
                Math.random = () => 0.5;
                S.track = TRACKS.find(t => t.id === 'monaco');
                S.weather = WEATHERS.find(w => w.id === 'light');
                Object.assign(S, {finalLap: S.track.ideal + S.weather.mod, tyre: 'I', fuel: 'L', ers: true, drs: true, guess});
                computeResult();
                Math.random = random;
            }""", float(guess))
            expect(p.locator("#rActual")).to_have_text("68.780s")
            expect(p.locator("#rPts")).to_have_text(f"{pts} / 1000 PTS")
    step("precision-lap: a fixed lap takes the time and gives the points of the rules", fixed_lap)
    w.finish("precision-lap")


def mission_control(browser, base: str) -> None:
    print("mission-control")
    w = Watched(browser, base, viewport={"width": 1366, "height": 900})
    p = w.page

    def overview():
        p.goto(f"{base}/mission-control/")
        expect(p.locator("#panel-overview")).to_be_visible()
        expect(p.locator("#panel-overview .kpi")).not_to_have_count(0)
        expect(p.locator("#logEntries > *")).not_to_have_count(0)
        expect(p.locator("#deadlines > *")).not_to_have_count(0)
        expect(p.locator("#clock")).to_have_text(re.compile(r"\d{1,2}:\d{2}"))
    step("mission-control: the overview renders its KPIs, activity log, deadlines and clock", overview)

    for tab, panel in (("Task Board", "tasks"), ("Risk Register", "risks"), ("Budget", "budget"),
                       ("Schedule", "schedule"), ("KPIs", "kpis"), ("Overview", "overview")):
        def show(tab=tab, panel=panel):
            p.get_by_role("button", name=tab, exact=True).click()
            expect(p.locator(f"#panel-{panel}")).to_be_visible()
            expect(p.locator(".panel.active")).to_have_count(1)
        step(f"mission-control: the {tab} tab shows its panel alone", show)

    def board():
        p.get_by_role("button", name="Task Board", exact=True).click()
        for col in ("open", "progress", "review", "done"):
            expect(p.locator(f"#col-{col} .task-card")).not_to_have_count(0)
    step("mission-control: every task-board column has cards", board)

    def edit_mode():
        expect(p.locator("#addTaskBtn")).to_be_hidden()
        p.locator("#editToggle").click()
        expect(p.locator("#addTaskBtn")).to_be_visible()
        expect(p.locator("#panel-tasks .task-title").first).to_have_attribute("contenteditable", "true")
        p.locator("#editToggle").click()
        expect(p.locator("#addTaskBtn")).to_be_hidden()
    step("mission-control: Edit Mode turns editing on and off", edit_mode)

    toggle, title = p.locator("#editToggle"), p.locator("#panel-tasks .task-title").first
    not_saved, newer = p.locator("#notSaved"), p.locator("#newer")

    def rename(text):
        p.get_by_role("button", name="Task Board", exact=True).click()
        toggle.click()
        title.fill(text)
        toggle.click()

    def save_and_reload():
        rename("A title of my own")
        expect(toggle).to_have_text("✓ Saved")
        p.reload()
        expect(title).to_have_text("A title of my own")
        expect(not_saved).to_be_hidden()
        expect(newer).to_be_hidden()
    step("mission-control: a saved change is still there after a reload", save_and_reload)

    def refused():
        for broken in ("() => { throw new Error('full'); }", "() => {}"):
            p.evaluate(f"window.keep = Storage.prototype.setItem; Storage.prototype.setItem = {broken}; 0")
            rename("A title that is lost")
            assert "✓" not in toggle.inner_text(), "the button says Saved"
            expect(not_saved).to_be_visible()
            p.evaluate("Storage.prototype.setItem = window.keep; 0")
            rename("A title that is kept")
            expect(toggle).to_have_text("✓ Saved")
            expect(not_saved).to_be_hidden()
    step("mission-control: a change the browser did not keep is not called saved", refused)

    def add_a_task():
        def count():
            return int(p.locator("#cnt-review").inner_text())
        before = count()
        toggle.click()
        p.locator("#addTaskBtn").click()
        p.locator("#tTitle").fill("Measure <b>drag</b> & lift")
        p.locator("#tCol").select_option("review")
        p.get_by_role("button", name="Add Task", exact=True).click()
        toggle.click()
        assert count() == before + 1, f"the Review column still says {count()}"
        p.reload()
        expect(p.locator("#col-review .task-title").last).to_have_text("Measure <b>drag</b> & lift")
        assert count() == before + 1, "the count is wrong after a reload"
    step("mission-control: a new task is counted, shown as typed and kept", add_a_task)

    def add_risks():
        p.get_by_role("button", name="Risk Register", exact=True).click()
        toggle.click()
        for level, pill, todo in (("3.1", "3.1 HIGH", "ESCALATE"), ("1.3", "1.3 MED", "MITIGATE"),
                                  ("1.2", "1.2 LOW", "MONITOR"), ("0", "0 LOW", "MONITOR"),
                                  ("3.0", "3 MED", "MITIGATE"), ("", "1 LOW", "MONITOR")):
            p.locator("#addRiskBtn").click()
            p.locator("#rId").fill("R-TEST")
            p.locator("#rDesc").fill("A risk of level " + level)
            p.locator("#rLevel").fill(level)
            p.get_by_role("button", name="Add Risk", exact=True).click()
            row = p.locator("#riskTable tr").last
            expect(row.locator(".rpill")).to_have_text(pill)
            expect(row).to_contain_text(todo)
        toggle.click()
        p.get_by_role("button", name="Task Board", exact=True).click()
    step("mission-control: a new risk is rated by its level", add_risks)

    def published_again():
        source = (ROOT / "mission-control" / "index.html").read_text(encoding="utf-8")
        old = "Task Completion Rate"
        assert old in source

        def publish(text):
            p.unroute_all()
            p.route("**/mission-control/", lambda r: r.fulfill(
                body=source.replace(old, text), content_type="text/html; charset=utf-8"))
            p.reload()

        label = p.locator("#panel-overview .kpi-label").first
        publish("Second version")
        expect(newer).to_be_visible()
        expect(label).to_have_text(old)                    # the copy, not overwritten
        expect(title).to_have_text("A title that is kept")
        rename("Changed again")
        p.reload()
        expect(newer).to_be_visible()                      # saving the old copy does not hide the news
        p.get_by_role("button", name="Keep my copy").click()
        expect(newer).to_be_hidden()
        p.reload()
        expect(newer).to_be_hidden()
        expect(title).to_have_text("Changed again")
        publish("Third version")
        expect(newer).to_be_visible()
        p.get_by_role("button", name="Show the new version").click()
        expect(label).to_have_text("Third version")
        expect(newer).to_be_hidden()
        expect(title).not_to_have_text("Changed again")
        p.evaluate("""localStorage.setItem('emc-dashboard-v1',
            JSON.stringify({v: 1, panels: {'panel-kpis': 'saved before copies were marked'}}))""")
        p.reload()
        expect(newer).to_be_visible()
        p.unroute_all()
    step("mission-control: a newer published board is offered, and never put over the saved copy", published_again)
    w.finish("mission-control")


def main() -> int:
    httpd, base = serve()
    channel = os.environ.get("SMOKE_BROWSER_CHANNEL") or None
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=channel)
            for run in (website, precision_lap, mission_control):
                run(browser, base)
            browser.close()
    finally:
        httpd.shutdown()
    print(f"\n{len(failures)} failure(s)" if failures else "\nall smoke checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

# Principles
Checked: 2026-12-25

One page for the next person who changes this code, and for anyone asked to explain it.

## Product principles
- Three pages that need nothing: the team's website, a game about lap times, and a board for tasks, risks and budget.
  Open the file and it runs.
- No page has a server. What you type stays in your browser until you send it yourself.
- The contact form never says that a message was sent. It fills in an email, and you press send in your own mail program.
- Precision Lap is a game. Its lap times come from a formula in the page, not from a car on a track.
- Mission Control is one person's copy. It is not shared, and it has no login.

## Design principles
- One hand-written `index.html` for each app, with its style and program inside. Fonts lie beside it, so a page asks
  nobody else for anything, `website/fonts/fonts.css`.
- The start page is the README in a layout of our own, because GitHub's layout loads a script from another company,
  `_layouts/default.html`.
- Nothing is compiled, so a check reads every script the way a browser does, `tools/check_pages.py`.
- What a visitor does is tried in a real browser, by the words on the buttons, `tools/smoke_pages.py`.
- A link that opens another program is checked and never followed in a test, `tools/smoke_pages.py`.
- Saved data that cannot be read is dropped, and the page as published is shown, `restoreState` in
  `mission-control/index.html`.

## Threat model
Worth protecting: a message from somebody who wants to reach the team, the privacy of whoever opens a page, and the
trust that the board shows today's plan. Left out on purpose: a player who changes the leaderboard in his own browser,
and secrets on the board, because everything on it is public.

| What could go wrong | What stops it | Proof |
| :-- | :-- | :-- |
| A sponsor fills in the form, is thanked, and the message goes nowhere | The page hands over a filled-in email to the team and may not claim that it was sent | `tools/smoke_pages.py::website: a valid message is handed to the visitor's email app, not dropped` |
| A page loads a font, a picture or a counter from somebody else, who then learns who visits | Every request to another address turns the check red, on all three pages | `tools/smoke_pages.py::: nothing requested from another origin` |
| One missing bracket: the page looks right and no button works | Every script and every click handler is read before a change goes in | `tools/check_pages.py::def check_script_syntax`, `tools/smoke_pages.py::no console errors or uncaught exceptions` |
| A player's result is lost, or the game ends without a score | A whole game is played, from the initials to the leaderboard | `tools/smoke_pages.py::precision-lap: the run reaches the leaderboard and the session table` |
| Somebody without a mouse cannot play | The same choices are made with the keyboard alone | `tools/smoke_pages.py::precision-lap: every choice can be made from the keyboard` |
| Mission Control shows an old plan. After one "Save Changes" that browser keeps its own copy of every tab, and a newer published version stays hidden behind it with no word about it | A mark of the published board is kept with the copy. When the two differ, the page says so and offers the new board. It never puts it over the copy by itself | `tools/smoke_pages.py::mission-control: a newer published board is offered, and never put over the saved copy` |
| "Save Changes" keeps nothing, because the browser refuses or is full or a change broke it, and the button says "Saved" all the same | The copy is read back. If it is not there, the page says that the changes are lost when it is closed | `tools/smoke_pages.py::mission-control: a change the browser did not keep is not called saved`, `tools/smoke_pages.py::mission-control: a saved change is still there after a reload` |
| Points in the game are worked out wrongly. The check wants a number out of 1000, not the right one | One lap without luck has a known time, and each of the eight steps of points is asked for once | `tools/smoke_pages.py::precision-lap: a fixed lap takes the time and gives the points of the rules` |

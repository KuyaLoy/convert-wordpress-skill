# The progress page

Open this before the first render of the progress page (`render.py`), and when a step's progress-page line is
unclear. The rest of the rules are in `references/phases-and-qa.md`.

## The progress page

`python3 _plan/tools/build-map/render.py BUILD-MAP.md _plan/progress.html` writes `_plan/progress.json` and the page
from the board. At the top, in large type: Now (the board's Doing line, with the time it started), Next, anything
waiting on the developer or blocked, and the time the page was rendered ("n min ago" while it is open). Then the
phases, pages x sections x status, every QA finding with its status (counts per status and per QA run, open first,
fixed and decided folded), the log. The page and the JSON keys are the same as the figma-to-wordpress skill's
progress page, so a lead or a Command Center reads both the same way (`now` with `step` and `started`,
`next`, `waiting`, `blocked`; `updated` is the render time). Publish the page privately once and keep its link
(`"url"` in progress.json stays when the page is rendered again; other tools keep the local file, below).

Republish it (render, then publish to the same link) at every unit end: each page built, each QA run collected, each
fix batch, each site or clone done; and at every stop: a checkpoint, waiting on the developer, paused. Before a step
that can run long (a QA run, a full pixel run), write the Now line first, render and republish, then start the step,
so the page always says what the chat is doing. A phase that runs for hours (P5) is many units, not one: a page that
still shows yesterday's open findings is wrong. While a background step runs past the end of a turn (a
background command, a subagent, a check), the Now line reads `RUNNING, not stopped: <what>, started HH:MM; I
continue by myself when it finishes.`, the same words as the first line of the last message and the recap; the next
status replaces it. A real stop (waiting on the developer, blocked, a checkpoint, a usage pause) never says RUNNING.
In the Claude desktop app the chat also keeps its state at the front of its own title (`set_session_title` with
"self", one call per state change, the rest of the title unchanged; other tools skip it): `▶ RUNNING | <title>`
while it or its own background work runs (a check, a build, a subagent), `⏸ WAITING on <who> | <title>` when it
waits on the developer, Command Center or the client, `✋ BLOCKED | <title>`, `✓ DONE | <title>` at done (and in
review). Never for anything else, never polling.

**The live page (Claude, where the artifact database is there).** render.py also writes `_plan/progress-live.html`
and `_plan/progress-rows.json`. Publish the live page once, privately, with
`capabilities: {"db": {"rules": [{"path": "", "read": "view", "write": "admin"}]}}`, and save its link as
`"live_url"` in progress.json. From then on the open page updates itself; at each step start and stop:

1. Update the board (the Now lines, statuses, findings), then `render.py BUILD-MAP.md _plan/progress.html`.
2. Send each batch in progress-rows.json with ArtifactData `batch` (url = live_url). A write to a document listed
   in `"existing"` needs its version: one ArtifactData `list` of that collection gives every version; add it as
   `if_version`. A refused batch (someone else wrote, or the versions moved) writes nothing: list again, retry once.
3. Then `render.py BUILD-MAP.md _plan/progress.html --pushed`, so the next render sends only what changed.
Most steps send two or three writes (meta/now, a section, a log line). The collections and fields are in
`_plan/tools/build-map/live.py` (the same as figma-to-wordpress's live page). Republish the live page only when the
kit's page changes.

**Other AI tools** (no Artifact: Codex, Antigravity, T3 Code, others): the static page is a local file, same content.
Render once with `render.py BUILD-MAP.md _plan/progress.html --refresh 30 --open` (it opens in the default browser
and reloads itself every 30 seconds), then plain `render.py` at the same moments as above; a lead reads
`_plan/progress.json` (`references/agents.md` > Per tool).

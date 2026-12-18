# convert-to-wordpress

An [Agent Skill](https://agentskills.io) that converts an existing website into a WordPress site that looks and
behaves exactly the same, keeps every URL and SEO signal, and lets editors change everything in wp-admin: content in
ACF PRO or the free Secure Custom Fields, forms and emails in Contact Form 7. Made for any site built outside
WordPress, including sites made with AI tools that now need a CMS.

It works with any source (plain HTML, Next.js, React, Astro, Vue, Gatsby, Nuxt, SvelteKit...), any kind of business,
and any country or language, and with any agent that reads skills: Claude, Codex, Cursor, Antigravity, OpenCode, Cline, Devin Desktop,
Grok Build and others.

Website: https://kuyaloy.github.io/convert-wordpress-skill/

## What it does

- **Checks your computer first:** `doctor.py` finds Python, Node.js, git and your local WordPress app (Local,
  Laragon, Herd, MAMP, XAMPP, WampServer, DDEV, wp-env or a plain PHP and MySQL), suggests where to build, and
  gives the install line for anything missing.
- **Studies the source first:** the stack, the routes, Tailwind or plain CSS, forms, tracking, fonts, languages and
  right-to-left, and how to produce the golden master (the site as visitors get it) that every page is compared to.
- **Sets up the project:** asks the intake questions once, creates the database with your OK, downloads WordPress
  with checksums, writes wp-config without anyone typing a secret, and prepares the starter theme: **_tw** when the
  source uses Tailwind, **Barebones** otherwise. Starter plugins: ACF PRO or the free Secure Custom Fields, and
  Contact Form 7; the fields menu always shows.
- **Builds 1:1, static first:** every section is copied as static HTML and diffed to zero, then made editable (ACF
  JSON with stable keys, sync, seed, clean). Pixel, DOM, text and SEO diffs prove each page.
- **Phase by phase, straight through:** plan (your OK), setup in one go (WordPress, the default local admin, ACF
  PRO, Contact Form 7, Yoast, the theme), pages section by section, forms and email, SEO, security and speed. QA
  after each phase only logs findings; one fix pass at the end, each fix re-checked by its script, a second reader
  only for a blocker or major (then you decide what is left); then your go for live.
- **Two sizes:** a site of 15 templates or hand-built pages or fewer (no shop, no member login, one language) takes
  the fast path: up to 4 builders in parallel, `qa-fast.py` and `gate.py --fast` close each phase, one fresh reader
  at the end. Anything bigger, or when you say "full path", takes the full path.
- **QA that is not the author:** `gate.py`, the parity scripts and a fresh read-only subagent (full path: every
  phase; fast path: once, at the end).
- **Goes live and proves it:** a Duplicator runbook (the free plugin is enough) with rollback, live QA (pages,
  tracking, redirects, private files, host rules), test leads, and a client-ready PDF report.
- **Keeps a memory:** `handoff.md` and `ai-handoff-summary.md` in every project, so any agent or developer can carry
  on without guessing.

## Install

Clone this repository into your agent's skills folder. The folder must be named `convert-to-wordpress`.

| Agent | Personal (all projects) | One project |
|---|---|---|
| Claude Code | `~/.claude/skills/convert-to-wordpress` | `.claude/skills/convert-to-wordpress` |
| Codex | `~/.agents/skills/convert-to-wordpress` | `.agents/skills/convert-to-wordpress` |
| Cursor | `~/.cursor/skills/` or `~/.agents/skills/` | `.cursor/skills/` or `.agents/skills/` |
| Antigravity, Antigravity CLI (was Gemini CLI) | `~/.gemini/config/skills/` | `.agents/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| Cline | `~/.cline/skills/` | see Cline's docs |
| Devin Desktop (was Windsurf) | `~/.config/devin/skills/` or `~/.agents/skills/` | see Devin's docs |
| Grok Build and others | `~/.agents/skills/` (check the tool's docs) | `.agents/skills/` |

```
git clone https://github.com/KuyaLoy/convert-wordpress-skill ~/.claude/skills/convert-to-wordpress
```

Claude apps (claude.ai, Cowork): upload the folder as a skill, or keep a clone on your machine and tell the agent
where it is. Agents without skill support: ask them to read `SKILL.md` and follow it.

Then copy `profile.example.json` to `~/.config/convert-to-wordpress/profile.local.json` (outside the skill
folder; Windows `%USERPROFILE%\.config\convert-to-wordpress\`) and fill in your defaults: your name,
the Bcc list for lead emails, your task tracker, your local stack, your host, the path to your ACF PRO zip (if
you use it), how much explaining you want (`level`).

## Update

Ask your agent to "update the convert-to-wordpress skill", or run it yourself:

```
python3 ~/.claude/skills/convert-to-wordpress/scripts/update.py --check        what is new (changes nothing)
python3 ~/.claude/skills/convert-to-wordpress/scripts/update.py                update
python3 ~/.claude/skills/convert-to-wordpress/scripts/update.py --add-command  once: adds /update-convert-wordpress-skill
```

(Use your agent's skills folder from the table above; on Windows `py -3` instead of `python3`.) A git clone updates
with `git pull` and stops if you edited the skill's own files; any other install gets the release zip from GitHub,
after a backup in `_backups/`. A profile still next to SKILL.md is kept (move it to the folder above). Then start a new chat. A project you already
started keeps its own copy of the tools: `new-site.py <wp_root>/_plan/site.json --force` refreshes them (kit code
only, backup first). A copy saved inside a Claude app updates by uploading the new version there.

## Use

Give the skill the site to convert, as a GitHub link, a zip, a folder, or only its web address:

```
/convert-to-wordpress https://github.com/you/your-site      Claude Code (Codex: $convert-to-wordpress ...)
/convert-to-wordpress C:/sites/my-site.zip
/convert-to-wordpress ./my-site
/convert-to-wordpress https://www.my-site.com                 only a site you own or may rebuild
```

Or in plain words: "Convert the site in C:/sites/my-site to WordPress". It checks your computer, makes a working
copy (the original is never touched), studies it, asks only what it cannot find out, writes the plan,
and stops for your OK. Later: "continue the WordPress conversion" (it reads the handoff summary),
"where are we?", "go". New to this? Say so: every reply then uses plain words and exact clicks.

## Requirements

- Python 3.9+. The skill checks the rest for you: `python3 scripts/doctor.py` (Windows: `py -3`).
- A free local WordPress app: Local, Laragon, Laravel Herd, MAMP, XAMPP, WampServer, DDEV, wp-env, or PHP 8.1 to
  8.4 with MySQL or MariaDB (then `serve-wp.py` gives the site its own address).
- Node.js 18+ with Playwright and Chromium for the comparisons, the live capture and the report.
- Composer for PHPCS; WP-CLI optional.
- No paid plugin is required: Secure Custom Fields and Duplicator are free. ACF PRO and Duplicator Pro work too,
  with your own licences.

## Safety

The skill never types passwords, licence keys or API keys (you paste them; the one exception is your default local
admin password, read from your private profile for local sites only), asks for your OK on the plan (which lists the
downloads and installs) and before any other download, delete and every live step, never edits the source or the golden master, and keeps planning
files private (blocked on the web server and left out of the launch package).

## Layout

```
SKILL.md              the workflow and the rules
references/           the detailed guides, read when needed
scripts/              the tools (copied into each project's _plan/tools/); update.py updates the skill
assets/               templates: theme code, seed examples, plan, board, handoff, launch, report
profile.example.json  your defaults template (copy to profile.local.json)
CHANGELOG.md          what changed in each version
```

## Changelog

Every change is recorded in [CHANGELOG.md](CHANGELOG.md), newest first.

## Credits and licence

Starter themes: [Barebones](https://github.com/benchmarkstudios/barebones) by Benchmark Studios and
[_tw](https://underscoretw.com/) by Greg Sullivan, both GPL-2.0-or-later. WordPress, Advanced Custom Fields, Secure
Custom Fields, Contact Form 7, Yoast SEO, Redirection and Duplicator are the work and trademarks of their owners.

This skill is free software under the GNU General Public License, version 2 or (at your option) any later version.
See [LICENSE](LICENSE).

![Unity Project — From a game idea to a playable prototype with Codex and Claude Code](docs/cover.png)

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp; · &nbsp;
  <a href="#meet-beacon">Example project</a> &nbsp; · &nbsp;
  <a href="#inside-the-workspace">Workspace</a> &nbsp; · &nbsp;
  <a href="SKILL.md">Skill instructions</a>
</p>

**Start a Unity game with Codex or Claude Code. Come back next week and pick up where you left off.**

Unity Project gives your game a local wiki, a task board and a clean Unity starter. When you return, either assistant can check the current milestone against Git, open tasks and test results. Your design decisions live alongside the project, so you can start a fresh chat without retelling the whole story.

## Quick start

**Windows** · **Unity 6000.7.0f1** · **Git** · **GitHub CLI** · **Python 3.10+** · **Codex or Claude Code**

In PowerShell, install Markdown and choose the skill directory for your assistant. Run one or both clone commands.

```powershell
python -m pip install Markdown
# Codex
git clone https://github.com/celarain/unity-project.git "$HOME\.agents\skills\unity-project"

# Claude Code
git clone https://github.com/celarain/unity-project.git "$HOME\.claude\skills\unity-project"
```

Open a new session in the parent folder where you keep your games. Use a short path such as `C:\Games` to leave room for Unity's package cache. Use `$unity-project` in Codex or `/unity-project` in Claude Code. Both read the same project rules through `AGENTS.md` and the generated `CLAUDE.md` import.

**Codex**

```text
$unity-project Create a game called beacon. I run a lighthouse with
one beam and two ships approaching the rocks. Set up the project
and suggest three ways to make the first 30 seconds interesting.
```

**Claude Code**

```text
/unity-project Create a game called beacon. I run a lighthouse with
one beam and two ships approaching the rocks. Set up the project
and suggest three ways to make the first 30 seconds interesting.
```

The starter opens on a plain main menu with its version, options and pause, in English and Spanish, with mouse, keyboard or controller. It saves and continues, shows the buttons of the controller in your hands and lets the player change keys and buttons. It limits the frame rate to your monitor and recognizes a Steam Deck. It also brings assembly boundaries and short EditMode tests. The lighthouse is your first design brief. Gameplay comes next, after you choose what to try.

## Continue in the new project

In Codex Desktop, add “Open the new project chat with the wiki alongside it” to your creation prompt. The skill checks for an existing project and chat before opening one. Some hosts require you to add the game folder or grant access to the sibling wiki and data folders in the sidebar.

In Claude Code, open the game folder and run `/unity-project Resume this game and show the next decision.` The same board and cards carry over. From either terminal, `python "$skill\scripts\project.py" handoff .\beacon` prints the local paths, wiki URL and active card IDs without starting a session.

## Meet Beacon

Should the player guide the nearest ship or help the one drifting fastest? Write that question on a card, build one small encounter and watch someone play it.

![Beacon's generated English wiki showing the lighthouse milestone and a pending decision](docs/journal.png)

*The local wiki with sample project data. New wikis default to English. Ask for a Spanish wiki or pass `--language es` to the generator.*

The wiki groups pages under **Home**, **Journal**, **Project**, **Proposals** and **Rules**. Open the journal to filter the board by department or inspect the evidence on a card. Press `/` to search by task number or document text.

### Try these prompts in the same project

Prefix each prompt with `$unity-project` in Codex or `/unity-project` in Claude Code.

| Goal | Prompt |
| --- | --- |
| Explore | `Compare a rotating beam with a click-to-aim beam. What would each teach us in one playtest?` |
| Plan | `I choose click-to-aim. Record the decision and split the first encounter into testable cards.` |
| Build | `Implement the first steering card with simple shapes and an instant restart.` |
| Review | `Run the relevant tests and show me the moment when both ships need the light.` |
| Resume | `Check Git and the board. What changed, what is blocked, and what can I play today?` |

## One manual for every game

[SKILL.md](SKILL.md) is short and says what to read for each task. The guides hold what is true in any game. Each project keeps only its own rules, and new ones start by pointing here.

| Guide | What it covers |
| --- | --- |
| [Team](references/team.md) | Coordinator, areas, briefs, time limits, cards and when to write to you |
| [Unity and Git](references/unity-and-git.md) | Worktrees, editor turns, heat, nothing on your screen |
| [Delivery](references/delivery.md) | Version numbers, one final test, from a commit to playable, old saves |
| [Languages](references/languages.md) | Spanish and English from the first day, nothing cut |
| [Steam Deck](references/steam-deck.md) | 1280×800, readable text, controller without a cursor |
| [Performance](references/performance.md) | Frame limit, screens, quality, stutter and how to measure |
| [Interface](references/interface.md) | Screens for people who play now and then |
| [Design](references/design.md) | Greybox first, using other games as ideas, adding and removing |
| [Art and sound](references/art-and-sound.md) | One approved sample first, paid services |
| [Publishing](references/publishing.md) | What is done only before going public |
| [Disk](references/storage.md) | Where things go and what to keep |
| [Wiki](references/wiki.md) | Look, cards and evidence |

## Inside the workspace

Each game has **two private GitHub repositories** and a local data folder. The skill publishes the reviewed game and wiki commits after setup and at the end of each work session with changes. Sign in with `gh auth login` and check the active account with `gh auth status`. The wiki server stays local.

After committing the intended paths, run `python scripts/sync_private.py "<game>"` from this skill to sync both repositories. It creates private repositories for new projects, checks existing destinations and verifies both remote revisions. It never stages files or force-pushes. Keep the data folder out of Git, including ZIPs and temporary files.

| Folder | What lives there |
| --- | --- |
| [`beacon/`](assets/unity) | Unity project, URP settings, Input System package, C# assembly definitions and project rules |
| [`beacon-wiki/`](assets/wiki_server.py) | Design decisions, proposals, milestones, task history and review evidence |
| [`beacon-data/`](scripts/deliver.py) | Complete players and ZIPs in `Builds/`, logs in `Logs/` and temporary test output in `Captures/` |

The [delivery](scripts/deliver.py) builds a committed revision in a separate clone, plays it once on a hidden desktop and only then updates the copy you open. One [queue](scripts/turn.py) serves every game on the PC, with three editors at most. The [journal](assets/card.py) copies selected evidence to the wiki. A build or card must still work when temporary captures are gone. See the [release checks](references/delivery.md).

### A wiki for each game

As soon as the idea and concept art are available, give the wiki its own cover, colors, typography and short premise. Add `--concept "art.png" --tagline "Grow a floating garden"` to `create`, or run `python tools/identity.py --concept "art.png" --tagline "Grow a floating garden" --style rounded --focus 68` in a generated wiki. Use local project artwork. Pillow enables automatic color sampling and lightweight previews. Check the result in both themes and on a phone.

### Local disk management

Run `python scripts/project.py storage "<game>"` from this skill for a read-only inventory. The optional `--shared` scope stays outside the wiki. Review [clone reuse, storage thresholds, retention and restore](references/storage.md) before maintenance.

### Numbered Windows builds

Run `python scripts/deliver.py "<game>" main feature` from this skill, or `fix`. It raises the version, keeps a complete playable archive in `Builds/0042/` and refreshes the stable executable in `Builds/latest/` once the final test passes. Open that same path after every update. The wiki serves the verified ZIP from the numbered folder. If the game was running, close it and add `--install 42`.

When the task is finished and its evidence is available in the journal, run `python tools/clean_captures.py --apply 42` in the wiki to remove only that task’s temporary folder. Omit `--apply` for a preview. Moving a card to review or closing it empties its media, compiled output and game copies, and keeps scripts, text and saves.

<details>
<summary><strong>Run the generator directly from PowerShell</strong></summary>

From an existing, empty parent folder, run these commands instead of the creation prompt. The generator refuses to overwrite an existing workspace.

```powershell
$skill = "$HOME\.agents\skills\unity-project"
if (!(Test-Path $skill)) { $skill = "$HOME\.claude\skills\unity-project" }
$env:PYTHONUTF8 = "1"
python "$skill\scripts\project.py" create beacon --root . --brief "Guide two ships with one light."
python "$skill\scripts\project.py" status .\beacon
$port = (Get-Content .\beacon-wiki\config.json -Raw | ConvertFrom-Json).port
Write-Host "Open http://127.0.0.1:$port/"
python .\beacon-wiki\tools\wiki_server.py
```

Press Ctrl+C to stop the local server. The standalone generator only prepares files. Review and commit the game and wiki separately, run `python "$skill\scripts\sync_private.py" .\beacon`, then validate the starter in Unity.

</details>

<details>
<summary><strong>Already have a Unity game?</strong></summary>

Open its folder in Codex or Claude Code and ask for a read-only assessment first.

```text
Inspect this project's rules, repository layout and
test tools. Explain which parts of the workflow fit. Change nothing.
```

The resume workflow uses existing project conventions. The generator is for new folders.

</details>

---

[Read the workflow](SKILL.md) · [Explore the generator](scripts/project.py) · [Report an issue](https://github.com/celarain/unity-project/issues)

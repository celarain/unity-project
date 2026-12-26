---
name: unity-project
description: Create, design, coordinate, develop, review, resume, and improve Unity games using private game and wiki repositories with local build storage, an English or Spanish wiki, milestone boards, journal cards, and isolated Unity tests. Covers team work, versions and delivery, languages, Steam Deck and controller, performance, interface, art, sound, publishing and disk cleanup. Use for new Unity game requests and ongoing projects following this workflow.
---

# Unity Project

The one manual for how every game is made. It holds what is true in any game. What belongs to one game (its world, style, numbers and decisions) lives in that game's `AGENTS.md` and wiki, and wins over this manual where it says something different on purpose.

Invoke with `$unity-project` in Codex or `/unity-project` in Claude Code. `<skill>` is the folder of this file. `AGENTS.md` is the source of truth of each game and `CLAUDE.md` imports it with `@AGENTS.md`. Reply in the user's language, short and in plain words. Quote them literally.

## Read what the task needs

Read the matching guide **before** starting. Each one fits on a page or two. Agents who receive a brief read theirs too.

| When | Read |
| --- | --- |
| Coordinating, writing a brief, moving cards, writing to the user, several sessions | [team.md](references/team.md) |
| Opening Unity, worktrees, merging, anything heavy or that could open a window | [unity-and-git.md](references/unity-and-git.md) |
| Making a build, version numbers, the final test, saves | [delivery.md](references/delivery.md) |
| Any text the player sees | [languages.md](references/languages.md) |
| Any screen or control, and sending a build to the Deck | [steam-deck.md](references/steam-deck.md) |
| Options, screen sizes, frame limit, stutter, memory, measuring | [performance.md](references/performance.md) |
| Screens, tutorials and messages | [interface.md](references/interface.md) |
| Ideas, mechanics, rewards, reference games, simulation | [design.md](references/design.md) |
| Art, effects, music, sound, and anything that costs money | [art-and-sound.md](references/art-and-sound.md) |
| Before the public sees anything: store, demo, release | [publishing.md](references/publishing.md) |
| Closing cards, clones, old builds, little disk space | [storage.md](references/storage.md) |
| The look of the wiki, the card tool, evidence, the journal | [wiki.md](references/wiki.md) |
| Opening the chat of a new game | [handoff.md](references/handoff.md) |

## Always

1. **In development, one final test per delivery.** Write it all, compile, build, check once that it opens and plays without errors, and hand it over. No tests, measurements or videos on the way. The full suite runs only before publishing or when the user asks.
2. **Finish each thing in one go.** Join, deliver and close before starting more. At most three cards in progress. New ideas go to the queue.
3. **The user's saves, settings and originals are never touched or deleted.** Tests use their own folder.
4. **Nothing on their screen, and nothing heavy while they play something else.** No windows, sound or installers.
5. **Nothing outside** the game, its `-data`, its `-wiki` and `_worktrees`.
6. **Ask before** spending money, publishing, writing in public or deleting what you did not create. A yes covers only what it names.
7. **Say what is true:** what was tried, what was not and what failed.
8. **Never edit the main game folder or run Unity in it.** Each card has its worktree and Unity runs in a clone, with a turn. Commit by path.
9. **The wiki of the game stays open** beside the chat while it is being worked on. Open it at the start, and again if it closes with a restart. How: [wiki.md](references/wiki.md).
10. What the user says today replaces what was written before. Correct the old text the same day, in the right place: this skill if it suits any game, the game's documents if not.

## What every game has

Standing decisions for all games, new and existing. On resume, check them. When one is missing, add it with the next delivery and record a card. Do not make a build only for this.

- The version in the main menu, with four decimals, raised by the delivery.
- Spanish and English from the first playable version.
- The frame rate limited to the monitor by default and changeable in the options.
- Every menu with mouse, keyboard, stick and directional pad, and the whole game playable without a cursor.
- Readable at 1280×800, 1920×1080 and 3440×1440, with a text size option.
- Saves that keep opening in later versions.
- Prompts with the buttons of the device in use, and keys and buttons that can be changed.
- No Unity splash screen at start.

## Choose the mode

Infer it from the latest request and the workspace. A question gets an answer and a status request an inspection, without starting work. If the target could be two games and it matters for writing, ask first.

- New game with its own folder → Create, then design within what was asked.
- Existing project → Resume first, then the work.
- A change in the way of working → Improve.

## Create

Use the parent folder of the user's other games. Choose a lowercase slug, with optional hyphens. The starter needs Windows, Git, Python 3.10+ with Markdown, Unity 6000.7.0f1, URP and Input System. If the user asks for another toolchain, check that it is compatible first.

```powershell
$env:PYTHONUTF8 = '1'
python "<skill>/scripts/project.py" create park --root "<parent>" --brief "<original request>"
```

Add `--language es` when the user asks for Spanish or the wikis of their other games are in Spanish. The default is English. An existing project keeps its language. If there is already an idea and concept art, add `--concept` and `--tagline`, as in [wiki.md](references/wiki.md).

It creates the game, the wiki, the local data folder, the editor queue, two starter scenes, assemblies, short tests and card 0001. The game already opens on a menu with its version, options, pause, both languages, the frame limit, Steam Deck detection, a save to continue, the drawings of keys and buttons, remapping and the `-playtest` of the deliveries. Every text is written with `Say`, every option is a line in `Options` and a row in `OptionsPage`, and `Menu` is where the game puts its own look. What a save holds is a field in `SaveData`, and an action is a name in `Act` and a line in `Controls.Table`. It never overwrites an existing folder. Then:

1. Check paths and namespace. Fill in Vision, ShipBoard, Status, Open_Questions, Decisions and Proposals from the brief. Adjust the ownership map. Bring nothing from another game: neither content, credentials, history nor art.
2. Commit the baseline by path in both repositories and run the private sync, before cloning for tests.
3. Serve the wiki. Run `python "<skill>/scripts/deliver.py" "<game>" main suite`, and review the settings that Unity generated on first import: it leaves them as a patch in the logs.
4. Move the setup card to review and write down the next decision. Tell the user where it is and what can be played.
5. If they asked only for setup, leave the design open. Finish with [handoff.md](references/handoff.md).

## Resume

1. `python "<skill>/scripts/project.py" status "<game>"` prints a read-only summary.
2. Read `AGENTS.md`, the current milestone, the latest handoff and the rules of the area. `Docs/` is `../<slug>-wiki/docs/`.
3. Compare the board with reality: branches, worktrees, uncommitted changes, open agents, editors, the queue and the last build. Fix the board first. Another session may be working.
4. Serve the wiki if it is not running, and start `python "<skill>/scripts/watch.py" "<game>"` in the background. It exits with one line when an editor hangs, there are more than three cards in progress, the disk or Captures is out of bounds, or no build comes out for 75 minutes. Solve that first and start it again.
5. Keep the project's own tools, ports, formats and decisions when they differ from the starter.

At the end of a session: board as it really is, stopped work back in the queue with its next step, no processes left, both repositories synced, and the handoff with the version, what is untested and the next decision.

## Develop

Work on a card in progress and inside your area. Keep assembly boundaries, `.meta` files and conventions. Separate input, simulation and presentation. To fix a bug, reproduce it first and look for its cause. Add a test when it protects a rule or a save that could break again without anyone noticing, and leave it for the full suite. Deliver the commit and say what you did not try.

## Private GitHub sync

- The game and its wiki each go to a **private** repository, `<slug>` and `<slug>-wiki`. `<slug>-data` is never put in Git or uploaded.
- After setup and at the end of each session with changes, the coordinator commits by path and runs `python "<skill>/scripts/sync_private.py" "<game>"` from the main workspace. It creates missing repositories, checks that they are private, and pushes without force. There is no need to ask each time. Other agents do not push.
- Look through what goes out for keys and files that do not belong. If access fails or histories diverge, keep the local work, name the repository that was not synced and solve it. Never change the visibility of a repository or point it somewhere else to get around an error.

## Improve

- What suits any game goes in this skill, in the guide of its topic. What suits one stays in that game. If two rules clash, the most recent one wins, and the user's own words count for more than an agent's conclusion. Write the reason when it is not obvious.
- Keep this file no longer than it is. Replace instead of adding. One rule lives in one place, and the rest links to it.
- A change to the generator or wiki goes with both language templates and its tests: `python scripts/test_journal.py` and the other `scripts/test_*.py`. Changes reach future games. Existing ones are migrated only when asked.
- This repository may be public. No names, addresses, machine paths, game names, private quotes or captures. Commit each new rule the same day. Search the outgoing commits before pushing, and push once the user has agreed to publish them.

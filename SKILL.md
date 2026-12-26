---
name: unity-project
description: Create, design, coordinate, develop, review, resume, and improve Unity games using private game and wiki repositories with local build storage, an English or Spanish wiki, milestone boards, journal cards, and isolated Unity tests. Use for new Unity game requests and ongoing projects following this workflow.
---

# Unity Project

Use one workflow across sessions. Keep skill code and documentation in English. Reply in the user’s language. Default new wikis and journal entries to English even when the conversation is in another language. Preserve original quotes. Use --language es when Spanish project output is requested. Preserve existing project languages. Resolve scripts relative to this skill. Respect the target project's own instructions.

Invoke with `$unity-project` in Codex or `/unity-project` in Claude Code. Use the directory containing this SKILL.md as <skill>. Both hosts share the same generator, cards and rules. New games use AGENTS.md as the source of truth and CLAUDE.md imports it with @AGENTS.md. Keep existing host-specific instructions intact.

## Match the wiki to the game

As soon as both the game idea and its concept art are available, customize the wiki in that same pass. Apply this during creation, design and resume, including when a concept arrives later. Use the project's own approved art. Preserve existing bespoke navigation, branding and the project's language. Keep generic art provisional while an input is missing. Record the missing input in the handoff and revisit it as soon as it arrives.

- With a new project, add `--concept "<local image>" --tagline "<short game premise>"` to `create`. For an existing generated wiki, run `python tools/identity.py --concept "<local image>" --tagline "<short game premise>" --style technical --focus 72` from its root. Choose technical, rounded or editorial, then adjust the focal point and palette with `--sky "#122439" --accent "#ffbe66"` as appropriate. For an older wiki adapt its own theme in place.
- Use the concept to choose composition, type, color, motifs and language across the cover, navigation, cards and controls. Link the visual direction from Vision. Keep concept art distinct from playable screenshots. Check the home page and the journal on desktop and mobile, in light and dark themes. Verify legibility, keyboard focus, cover framing, local image links, search, reviews and downloads. Attach the best screenshot first. Commit the wiki-owned image and `identity.json` with these changes.
- Keep shared machine audits, other games' names, paths, data, screenshots and history out of the game's website, journal, search index and handoff. Inspect shared storage separately with the local CLI.

## What every game has

These are standing decisions of the owner for all games, new and existing. On resume, check them. When one is missing, add it with the next delivery and record a card. Do not make a separate build only for this.

- **The version is in the main menu**, small, in a corner or at the foot of the panel, in the language of the game: `Version 0.0042`. It only appears on the main page. It must be readable at the smallest supported screen and largest text size, and must not cover anything.
- **The version is a number with four decimals that rises with every build handed over.** A build that only fixes adds 0.0001. One that brings something new adds 0.0010, in normal decimal addition: ten of these make 0.0100. No letters, no dates, no commit names, and no number used twice, not even for a build that was withdrawn. Whoever builds says whether it is a fix or something new.
- The build script raises the number, not a person. The game, `BUILD.json`, the journal and the message to the player show the same one. Read it in the game from `Application.version` or from `BUILD.json` beside the executable, and show nothing when there is none. A game that already counts in another way keeps counting from its current number.
- Before handing over, open the executable and check that the menu shows the number you are about to give.
- **Every menu works with mouse, keyboard, stick and directional pad**, all four in the same places.
- **The frame rate is limited to the refresh rate of the monitor** by default and can be changed in the options.

## Storage and delivery

- Reuse the project's clean synchronized Unity clone. Code-only tasks do not need a Unity Library. Respect the owner, locks and editor queue. Check [disk usage and safe maintenance](references/storage.md) before adding a clone or retiring files. Inspect first with `python Tools/batch/storage.py audit`. Shared scans require explicit scope. Keep their output private and outside project repositories.
- Preserve `latest` and the current numbered build, the three most recent numbered deliveries and any pinned builds in full. Retain the checked ZIP and metadata for every older delivery. Preview cleanup before applying it and document any blocked verification.
- Keep playable builds and ZIPs in `../<slug>-data/Builds/` from the start. Number each delivery after its card. Build with Tools/batch/build_windows.ps1 -Card 42, archive Builds/0042/ and refresh Builds/latest/ on every delivery. Give players the stable Builds/latest/<Name>.exe path. Verify latest/FROM.txt, the numbered copy and the wiki manifest. Use -NoLatest for tests and development and -LatestOnly 42 to retry a blocked promotion. Keep the executable with its complete runtime, the archive, checksums and release metadata. Keep build logs in `Logs/`.
- Everything in `../<slug>-data/Captures/NNNN/` is disposable staging. Collect raw images, recordings and test results there. Copy selected evidence into the wiki using `tools/card.py` before handoff. The wiki owns its copies in `img/`. Link the diary and docs to those copies. No build, download, saved fixture, handoff or gallery may require Captures to exist. After a task finishes and the selected journal copies are verified, run python tools/clean_captures.py --apply N from the wiki to retire its numbered directory. For a final submission you can use move N review --clean. Moving a card to review or closing it only empties the heavy files. Add `--clean` to remove the whole folder. Keep active tasks, shared inputs still needed by tests, durable fixtures and user originals outside this cleanup. Verify the served evidence and download again after removal.
- On resume, inspect Builds, the wiki release manifest and attached media first. An empty Captures folder is normal. For an older workflow that put builds there, preserve a verified existing build in Builds before switching links. Rebuild only if needed. Never publish a missing path.
- For a Windows delivery, follow [the release and journal checks](references/delivery.md). Verify the executable, installed dependencies and the downloaded ZIP independently of temporary data. Give direct links to the stable executable and numbered folder, the wiki download, the tested revision and any unverified steps.

## Select the task

Infer the mode from the latest request and workspace. Answer questions directly. A status request calls for inspection. A reference game informs genre and feel. Record only explicit design choices as decisions. The private Git workflow below applies to each game. Public releases, scheduled jobs and changes to other games need separate authorization.

- New game with a distinct folder → Create, then Design within scope.
- Existing project or continuation → Resume first.
- Ideas, production planning, implementation, verification or methodology changes → Design, Manage, Develop, Review or Improve. Combine modes when needed.
- If the target could be two different games and the choice affects writes, clarify before editing. Inspect and repair partial workspaces individually.

## Private GitHub sync

- Always publish the game and its sibling wiki to separate **private** GitHub repositories, `<slug>` and `<slug>-wiki`. Use the intended authenticated account. Keep the wiki server on loopback. Never initialize, stage, commit, push or upload `<slug>-data`, including builds, ZIPs, logs and raw captures. Leave any legacy data Git metadata untouched. Selected journal evidence belongs in the wiki.
- After the first reviewed commits and at the end of each work session with changes, commit by path in the two repositories as needed, then run `python "<skill>/scripts/sync_private.py" "<game>"` from the main workspace. Include final journal updates. On resume, check for missing remotes and unpublished commits and finish the sync during the next authorized work. Keep status checks, read-only requests, test fixtures and editor clones offline.
- Review outgoing history for secrets and unrelated files. The helper uses GitHub CLI to create missing private repositories, checks both destinations and pushes only committed branches without force. Verify both private URLs and remote commit IDs. If access fails, a name collides or histories diverge, preserve local work, report the exact unsynced repository and resolve the blocker before claiming a backup. Never change an existing repository's visibility or redirect its remote to work around an error.

## Create

Use the parent of the user's other games by default. Choose a lowercase slug with optional hyphens. The starter targets Windows, Git, Python 3.10+ with Markdown, Unity 6000.7.0f1, URP and Input System. Match an explicitly requested toolchain and verify compatibility before adapting versions.

```powershell
$env:PYTHONUTF8 = '1'
python "<skill>/scripts/project.py" create park --root "<parent>" --brief "<original request>"
```

The generator initializes Git for the game and wiki, a local data folder, a queue, an available loopback port, localized rules and wiki, two starter scenes, assemblies, layout tests and card 0001 in progress. Inspect the paths and namespace. Fill in Vision, ShipBoard, Status, Open_Questions, Decisions (Decisiones in Spanish) and Proposals from the brief. Keep the name provisional when only a folder was given. Tailor ownership to the project. Exclude other games' content, credentials, history and artwork.

Commit the reviewed baseline in the game and wiki, then run the private sync before cloning for tests. Start the wiki and validate the generated project as below. After verification, move the setup card to review and record the next concrete decision or task. Report the game path, wiki link, evidence and what is playable. Leave design open if the user requested setup only.

## Hand off the new game

Finish Create with this step. Run `python "<skill>/scripts/project.py" handoff "<game>"` after updating the journal and verifying the final private sync. Confirm the local wiki serves the expected game and board. Check the reported wiki identity and finish customization when both inputs are available. Use the returned absolute paths, current milestone, evidence, open card IDs, language and next decision. Keep unrelated chat history out of the handoff.

In Codex Desktop, when the user has asked to open the new project chat, perform the handoff in the same turn.

1. Match the local project by exact normalized game path and host using list_projects. When missing, try the host's supported project registration action first. On an installed Codex Desktop host where `codex app --help` advertises a workspace path, run `codex app "<absolute-game-path>"` if no direct registration tool is available. Recheck list_projects after launch. A successful launcher exit alone does not establish registration. If a stale project ID fails, refresh the list and resolve by path before retrying. Request only the game, wiki and data folders as roots where authorized. Verify rootPaths. If the host requires manual registration or consent, name the exact missing folders. Never edit private host state or substitute a different project.
2. Check recent and pinned threads for that project. Reuse an existing handoff chat on retries. If the active chat already belongs to this game, stay there. Otherwise, when explicitly requested, use create_thread with the matched project ID and local environment. Leave the source chat in place. Seed the destination with a brief read-only introduction in the user's language, project paths, wiki link, verified state and next decision. Tell it to wait for the user and skip setup, further handoffs and implementation.
3. For a new desktop thread, explicitly pass the current working model if listed as supported on the destination host, respecting any user-selected model. Verify the destination project ID and working directory. Check the first turn with wait_threads or read_thread. A created thread or successful navigation does not prove that the model answered. On an unsupported-model error, inspect the failed turn and available models. Retry the same authorized handoff in the same thread only with permission to send it, using an explicit supported model. Never repeat a completed or active turn. Confirm the final reply before reporting success.
4. Use open_in_codex with the destination thread ID and verified wiki URL, then navigate_to_codex_page with that ID. Verify tool results and link the destination. A queued panel alone does not confirm navigation.

In Claude Code, CLI sessions, or hosts without these actions, give the verified game folder, wiki URL and a short resume prompt using the host's skill syntax. Report any incomplete host actions. Never launch a new chat recursively or treat workspace creation alone as an explicit request to start a thread.

## Resume

Run `python "<skill>/scripts/project.py" status "<game>"` for a read-only summary. Read AGENTS.md, the latest handoff, current milestone, applicable rules and relevant cards. Resolve Docs/ against the sibling wiki. Check branches, local edits, recent commits, active agents, running editors and builds, queue entries and evidence before resuming work. Preserve existing tools, ports, schemas, decisions and pending user changes. Prefer the existing project's commands when they differ from the starter.

For an active working session, reuse the configured wiki if its title and board match. Otherwise start `python tools/wiki_server.py PORT` from the wiki in a hidden background process on loopback. Check the home page, the journal board and a document page. Keep Home, Journal, Project, Proposals and Rules as separate sections. Put new proposals under docs/Proposals and domain guidance under docs/Rules. Verify existing links and card evidence when changing navigation. Avoid duplicate servers. If another service occupies the port, select an unused one and keep launch settings, config and documents consistent.

## Design

Apply the wiki identity when the idea and concept are ready. Capture the player fantasy, repeatable action, meaningful decision, feedback and reason to replay. Identify assumptions and open questions. For brainstorming, offer distinct options with a tradeoff and the smallest playable test for each. Link them from the milestone. Track accepted choices with date, scope and validation. Prototype the riskiest decision in greybox with a fast restart. The player decides whether it is fun before investing in polish.

## Manage

On each new project, run `python tools/test_reviews.py` from the generated wiki with Chrome available. Verify individual and bulk selection, filters, persistence, the detail view, copying the list and clearing marks. These selections stay local to the browser. Preserve a read-only server. When the user pastes the `Vistas:` or `Viewed:` list into chat, match the card IDs and titles in that project and run `python tools/card.py seen N` for each match. Use `move N closed` only for accepted work that passed review. Keep unresolved issues open. A reading mark grants no design approval.

Use one card per independently verifiable outcome. Reuse an existing card when possible. Record the original request, owner, milestone, scope, paths, acceptance test and evidence. Keep one current milestone with a clear finish. Route by the ownership map in AGENTS.md. When delegation is authorized, assign separate scopes, include the card number and original evidence, and check for active workers first. Otherwise work sequentially in the relevant role. Respect local coordinator-only rules. Keep shared files with their owner.

Run commands from the wiki. Use real IDs and paths. Inspect the existing CLI before use.

```powershell
python tools/card.py list
python tools/card.py new --title "..." --lane gameplay --milestone H1 --state queued --quote "..." --note "..."
python tools/card.py move 2 doing
python tools/card.py note 2 "..."
python tools/card.py move 2 review --front --proof ../park-data/Captures/0002/result.png --caption "..." --note "..."
python tools/card.py attach 2 --proof ../park-data/Captures/0002/tests.xml
```

Use the card tool for writes. Use `retitle N --title "..."` only to correct the scope of an unsubmitted task. Reuse identical proof files while preserving card-specific captions. Keep blocked decisions in waiting with a reason and next action. Use later for deferred work. Review does not imply user approval. Close only after the applicable acceptance checks. Keep the board, evidence and handoff in sync. Continue independent authorized work without duplicating tasks.

Put the most informative in-game screenshot first, ahead of the notes, on each visual card and the board. Give each proof a caption. Use `--capture` for references and `--proof` for outcomes. Preserve previous evidence and reading state when adding context with `attach`. Submit a new result for review with `move N review --proof ...`. Verify seen cards are in Archive and absent from pending review across all views. At handoff reconcile doing cards with active work. Return stopped work to the queue with its next step.

## Keep work flowing

A request to go ahead with everything means that nothing gets lost. It does not mean starting everything at once. Work that waits for the same editor slot delivers nothing.

- Keep at most three cards in progress, and only as many needing Unity as there are editor slots. Start the next card when one closes. An idle agent is not a reason to start another.
- **While a game is in development, one single final test per delivery.** Write it, compile it, check once that the executable opens and plays without errors, and hand it over. No tests per card or per step, no repeated batches, measurements or recordings on the way. The full suite runs only before publishing or when the user asks. Player saves stay untouched. (Rule of the user since 26 December 2026, for every project.)
- Finish each thing in one go: join what is done, deliver it and close its card before starting more. If the final test fails, fix that and deliver. Details go to the next build.
- Put this in the brief of every agent: they compile and hand over the commit; only whoever makes the build tests, once.
- When something is slow, measure first: how many editor runs, how long each, what the processor is doing. Editors tied to the same cores or a slot left empty while others wait cost more than any test.
- Stop after two rounds of polish and let the player judge. Write down what turns up along the way as queued cards.
- Keep work that needs no editor out of the editor queue.
- Give every batch test a limit that closes it after five minutes without output. Each owner deletes their previous test build when the next one is measured.
- Empty a card's Captures folder the moment its evidence is in the journal, on moving to review and again on closing, with `python tools/clean_captures.py --lighten --apply N`. `tools/card.py move` already runs it on both moves. It removes images, video, sound, compiled output and game copies, and keeps scripts, text and saves. Put a `NO-VACIAR.txt` file in any folder that must stay whole. For shared folders without a card, empty anything older than a few hours by hand. Never wait for the disk to fill.
- Never create files or folders outside the game, its `-data`, its `-wiki` and `_worktrees`. Nothing goes in the root of a drive or loose beside the projects. Temporary work belongs in `<slug>-data/Captures/NNNN`. Say this in every brief for another agent.
- Run `python "<skill>/scripts/watch.py" "<game>"` in the background for the whole session. It exits when an editor hangs, more than three cards are in progress, the disk runs low, Captures passes 20 GB or no build has come out for 75 minutes. Solve that first and start it again. Use `--builds` when playable copies appear somewhere else.
- When two hours pass without closing a card, stop, change something and tell the user before they ask.
- Write to the user for a playable build, a card to review, a decision or a problem. Leave out intermediate steps.

## Develop

Confirm the card is doing and the scope belongs to the current role. Preserve .meta files, assembly boundaries and existing conventions. Keep deterministic simulation in pure C# with integers, explicit seeds and stable order. Separate input, simulation and presentation. Reproduce failures with revision, steps, seed, tick and player count where applicable. Add a regression test. Keep external assets outside the project unless approved. Use path-specific commits referencing the card. Avoid blanket staging.

## Review

Reserve the editor queue before heavy work. Check other project queues and running processes. Run up to three heavy jobs at once, each in its own editor clone and naming that clone in its queue lines, each with four physical cores of its own that no other job uses, below-normal priority, at least 6 GiB free and DOTNET_PROCESSOR_COUNT=4. Lower the limit on smaller machines. Use a dedicated process. Release the queue entry with outcome and timestamp even on failure. Never run batch Unity in the main game folder.

For a new starter, from the committed game root run `powershell -NoProfile -File Tools/batch/check.ps1 -Card 1`. The script creates an isolated local clone under the parent's _worktrees folder. Inspect stale or dirty clones before reuse. Review Unity-generated settings and package lock files after first import. Preserve useful changes with targeted commits. Choose an available slot or fast-forward a verified clean clone. Verify the tested revision, Unity log and NUnit XML. Existing games use their own test and build scripts. Run relevant pure C#, build, player, replay and multiplayer checks when applicable. Distinguish skipped, failed and unrun tests.

Inspect a real screenshot of the affected view. For setup, capture the served wiki and check test results. Use temporary capture output to attach durable evidence to the wiki. Check the first image, thumbnails, media playback and downloads from the served pages. Record what worked, limitations, and how to reproduce. Verify the served journal after moving the card. End with the current milestone, outstanding decisions and next action when relevant.

## Improve

Distinguish a game decision from a reusable method. Record game-specific changes in that game's wiki. When changing a reusable wiki feature, carry it into this skill, its generator, both language templates, assets and regression tests in the same change. Keep game-specific art, names, routes and data in their project. Check the generated journal and handoff in disposable workspaces after discarding only the test fixtures in Captures. Run `python scripts/test_journal.py` from the skill folder for changes to the journal. Check collision refusal, journal transitions, served links and clean Git boundaries. Changes to the starter apply to future games. Migrate existing projects only within explicit scope.

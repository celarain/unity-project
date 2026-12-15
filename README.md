![Unity Project — A Codex skill for taking a game idea to a playable prototype](docs/cover.png)

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp; · &nbsp;
  <a href="#meet-beacon">Example project</a> &nbsp; · &nbsp;
  <a href="#inside-the-workspace">Workspace</a> &nbsp; · &nbsp;
  <a href="SKILL.md">Skill instructions</a>
</p>

**Start a Unity game with Codex. Come back next week and pick up where you left off.**

Unity Project gives your game a local wiki, a task board and a clean Unity starter. When you return, Codex can check the current milestone against Git, open tasks and test results. Your design decisions live alongside the project, so you can start a fresh chat without retelling the whole story.

## Quick start

**Windows** · **Unity 6000.7.0f1** · **Git** · **Python 3.10+** · **Codex**

Install the skill in your personal Codex skills folder from PowerShell.

```powershell
python -m pip install Markdown
git clone https://github.com/celarain/unity-project.git "$HOME\.codex\skills\unity-project"
```

Open a new Codex session in the parent folder where you keep your games. Use a short path such as `C:\Games` to leave room for Unity's package cache. Then try this prompt.

```text
$unity-project Create a game called beacon. I run a lighthouse with
one beam and two ships approaching the rocks. Set up the project
and suggest three ways to make the first 30 seconds interesting.
```

The starter includes two scenes, assembly boundaries and five EditMode tests. The lighthouse is your first design brief. Gameplay comes next, after you choose what to try.

## Meet Beacon

Should the player guide the nearest ship or help the one drifting fastest? Write that question on a card, build one small encounter and watch someone play it.

![Beacon's generated Spanish wiki showing the lighthouse milestone and the first gameplay task](docs/journal.png)

*The local wiki with sample project data. The skill is written in English. The bundled wiki and project rules default to Spanish.*

### Try these prompts in the same project

| Goal | Ask Codex |
| --- | --- |
| Explore | `$unity-project Compare a rotating beam with a click-to-aim beam. What would each teach us in one playtest?` |
| Plan | `$unity-project I choose click-to-aim. Record the decision and split the first encounter into testable cards.` |
| Build | `$unity-project Implement the first steering card with simple shapes and an instant restart.` |
| Review | `$unity-project Run the relevant tests and show me the moment when both ships need the light.` |
| Resume | `$unity-project Check Git and the board. What changed, what is blocked, and what can I play today?` |

## Inside the workspace

Each game gets three independent **local Git repositories**. Creating a workspace leaves your games off GitHub.

| Folder | What lives there |
| --- | --- |
| [`beacon/`](assets/unity) | Unity project, URP settings, Input System package, C# assembly definitions and project rules |
| [`beacon-wiki/`](assets/wiki_server.py) | Design decisions, proposals, milestones, task history and review evidence |
| [`beacon-data/`](assets/check.ps1) | Local builds, logs, screenshots and NUnit results, ignored by Git by default |

The [test runner](assets/check.ps1) checks a committed revision in a separate clone. It uses a four-core limit and below-normal priority. The [journal](assets/card.py) keeps review evidence attached to the task it belongs to.

<details>
<summary><strong>Run the generator directly from PowerShell</strong></summary>

From an existing, empty parent folder, run these commands instead of the creation prompt. The generator refuses to overwrite an existing workspace.

```powershell
$skill = "$HOME\.codex\skills\unity-project"
$env:PYTHONUTF8 = "1"
python "$skill\scripts\project.py" create beacon --root . --brief "Guide two ships with one light."
python "$skill\scripts\project.py" status .\beacon
$port = (Get-Content .\beacon-wiki\config.json -Raw | ConvertFrom-Json).port
Write-Host "Open http://127.0.0.1:$port/"
python .\beacon-wiki\tools\wiki_server.py
```

Press Ctrl+C to stop the local server. Direct generation leaves the initial commits, playtest plan and Unity validation to you or a later Codex session.

</details>

<details>
<summary><strong>Already have a Unity game?</strong></summary>

Open its folder in Codex and ask for a read-only assessment first.

```text
$unity-project Inspect this project's rules, repository layout and
test tools. Explain which parts of the workflow fit. Change nothing.
```

The resume workflow uses existing project conventions. The generator is for new folders.

</details>

---

[Read the workflow](SKILL.md) · [Explore the generator](scripts/project.py) · [Report an issue](https://github.com/celarain/unity-project/issues)

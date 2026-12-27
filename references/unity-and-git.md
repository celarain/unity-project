# Unity, the shared machine and Git

Read this before opening Unity, creating a worktree, merging a card or running anything heavy.

## Where work happens

| Place | Use |
| --- | --- |
| `<game>` | `main`, and the folder the user opens. No agent edits in it or runs Unity in it. |
| `_worktrees/<slug>/vNNNN` | One per card, branch `card/NNNN` from `main`. No Unity Library, so it costs almost nothing. |
| `_worktrees/<slug>-N` | A Unity clone, with its Library warm. One for most games, two or three while several agents work. Reuse them: a new one means a full import and many gigabytes. |

- Commit by path, never with `git add -A`: other people's half-done files may be there. Start the message with the card number.
- Integrate with `git rebase main` on the card's branch and then `git -C <game> merge --ff-only card/NNNN`. No force and no merge commits, so `main` always reads in order.
- Commit each finished part at once. Work without a commit is lost when an agent stops.
- Close with `git worktree remove`, without `--force`. If it refuses, something is unsaved: look at it. Keep the branch.
- No `git stash` in shared folders: the next `pop` may bring back somebody else's work.
- Agents commit and do not push. The coordinator syncs the private repositories at the end of the session, as SKILL.md says.
- Keep `.meta` files with their assets, and move or rename assets with Unity closed.

## Editor turns

- **At most three editors at once**, each in its own clone, with 5 GB of memory free, counting 4 more for each one that has just opened. One if the user is playing this game. None if they are playing another one.
- `python "<skill>/scripts/turn.py"` hands out the turns, with **one queue for every game on the PC**. It enforces the line above, chooses a free clone and skips whoever stops asking. Nobody opens Unity without it. `deliver.py` asks by itself.

```powershell
python "<skill>/scripts/turn.py" run "<game>" 0042 -- powershell -NoProfile -File Tools/batch/mine.ps1 {clone}   # wait, run, release
python "<skill>/scripts/turn.py" ask "<game>" 0042        # by hand: ask every 20 s until it says yes, then done ... ok|failed
python "<skill>/scripts/turn.py" show "<game>"            # who is inside and who waits
python "<skill>/scripts/turn.py" order "<game>" park/0042 # the coordinator changes the order
```

- `run` closes what it opened if the user starts a game. It knows Steam games. Write any other, and those with an anti-cheat, by program name, in `_worktrees/.turns/games.txt`.
- Each of the first two editors gets **four physical cores of its own**, and a third borrows two from each. All run with below-normal priority and `DOTNET_PROCESSOR_COUNT=4`. Two editors tied to the same cores were once the whole reason everything was slow.
- Always `-batchmode` with a log. Without output for five minutes, it is stuck: close your own process, by its id, and read the log.
- Prepare everything before asking for the turn. Compile and test pure C# with `dotnet` outside Unity where the project allows it. Whoever needs no editor stays out of the queue.
- When something is slow, measure before explaining: how many editor runs, how long each, what the processor is doing.

## Take care of the machine

- **Nothing that computes while the user plays another game**, not even a light job. The heat has restarted a machine that way. When they close it, wait five minutes and until the graphics card is under 60 °C.
- With their own copy of this game open: one editor, no windows, and do not touch the folder they are running.
- Games opened by agents are capped at 60 frames.
- A burst of display driver errors counts as one incident. Note the time, wait ten minutes, and go on with one editor. Two bursts in half an hour, or a hang: stop and tell the user.

## Nothing on the user's screen

- Run the game in batch mode or on a hidden desktop, muted: `python "<skill>/scripts/hidden.py" <program> <arguments>`. Start consoles hidden too (`-WindowStyle Hidden`, `start /b`).
- Network tests use only 127.0.0.1, so the firewall does not ask.
- Test runs use a separate save and settings folder, passed as an argument. Never the user's own.
- Remove virtual controllers when the test ends. A game sees them as a second player.
- Stop only the processes you started, by their id.

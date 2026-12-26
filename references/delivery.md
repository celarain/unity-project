# Versions and delivery

Read this before making a build, handing it over or touching the format of the saves.

## The version number

- **Small, in the main menu**, in the language of the game (`Version 0.0042`), only on the main page. Readable at 1280×800 with the largest text, and covering nothing.
- **Four decimals that rise with every build handed over.** A build that only fixes adds 0.0001. One that brings something new adds 0.0010, in normal addition: ten of these make 0.0100. No letters, dates or commit names. A number is never used twice, not even one from a withdrawn build.
- `deliver.py` raises it and writes it in `BUILD.json`. Whoever builds only says whether it is a fix or something new. The game, `BUILD.json`, the journal and the message to the user show the same number, because it is how they know what they are playing.
- Read it from `Application.version` or from `BUILD.json` beside the executable, and show nothing when there is none. A game that already counts keeps counting from where it is.

## One final test per delivery

While a game is in development, **nobody tests on the way**. Write everything, compile, make the build and test that build once. Then hand it over. Test batches, measurements, screenshots for approval and videos at every step are what makes work slow. The full suite runs only before [publishing](publishing.md) or when the user asks.

The final test is done by whoever builds, on the executable, with a separate save folder. It takes a few minutes:

1. It opens, and the menu shows the number about to be given.
2. A new game starts, saves, closes and continues from there.
3. A save from the previous version opens.
4. It plays for a moment where the change is, without errors in the log.

If something fails, fix that and hand over. Anything minor that turns up goes to the queue. Keep a card's note honest about what nobody has tried.

## From a commit to the user

1. Join the finished branches in `main`. One person joins and builds, in one pass.
2. Run the delivery. It waits for a turn, builds in a clone, runs the final test, and only when it passes changes what the user opens and sends it to the Deck. If any step fails, what they had stays in place.
3. Move the cards to review in that same step, and tell the user the number and what they can try, in two lines.

```powershell
python "<skill>/scripts/deliver.py" "<game>" main feature     # or fix: build, test, install, Deck
python "<skill>/scripts/deliver.py" "<game>" --install 42     # it was good, but the game was open or the Deck was off
python "<skill>/scripts/deliver.py" "<game>" main suite       # every EditMode test, before publishing
```

**Install the moment the test is green.** Do not hold a good build for photos, a video or the next change. Copies for trying something out live apart, with their own save folder and another name, and are never promoted.

## Saves

- The user's saves and settings are never touched, moved or deleted, not even to test. Copy them somewhere else and work with the copy.
- Every save carries a format number, and each change of format brings the step that converts the previous one. Keep one real save per old version as a frozen test file.
- Write the new file beside the old one, then swap, and keep the previous one as a copy. A cut halfway must leave a good file.
- A save from a newer version is not opened or overwritten. Say so on the screen.
- New games bring all this: `SaveData` is what is saved and how an old format is converted, and `Saves` is the file. It saves on pausing, on leaving, on losing the focus and every minute, because a Steam Deck may go to sleep without telling the game.
- On Windows, a program started from an agent's session may see a private copy of the registry and app folders. Check the user's real settings from a normal terminal before restoring anything.

## What the delivery needs from a game

`Tools/batch/playtest.json` says how to test it. Each step opens the finished build on a hidden desktop. The game does its part alone and **closes by itself with code 0**. The step fails with another code, an exception in the log, nothing saved, or no end in `seconds` (180).

| Field | Meaning |
| --- | --- |
| `args` | Go in every step. They must send saves **and options** to `{saves}`, mute the game and cap it at 60 frames. Without `{saves}` the test refuses to start. |
| `steps` | `name` and `args`. By default `-playtest new` starts a game, saves and quits, and `-playtest continue` loads it, plays a moment, saves and quits. |
| `"saves": "previous"` | That step opens a copy of the saves that the last version left. |
| `"expect": "{version}"` | Text that must be in the log. |
| `"run": [...]` | The game's own program instead of the build, with `{exe}`, `{saves}`, `{log}`, `{version}` and `{game}`. It must exit with 0 and open the game with `-logFile {log}`, or the game is taken for the user's. It lives in the repository, not in Captures. |
| `deck` | Folder of its saves on the Deck, such as `~/Games/saves`, once it can be played with a controller. They are copied first and compared afterwards, together with the version. With the game open there nothing is sent. `null` leaves the Deck out. |

- `../<slug>-data/Builds/0042/` is version 0.0042, with its files, the ZIP and `BUILD.json`. `Builds/latest/<Name>.exe` is the fixed path for the user, and `latest/FROM.txt` says where it comes from. The last build that failed its test is in `Builds/.failed/`. Logs are in `Logs/` and `Playtest/run/`.
- The test gives way to the user: if they open this game or another one made here, it stops and starts again later.
- `suite` runs with another product name in the clone, because tests write in the folder where the player's saves are.
- Exit code 3 means that the build is good and `latest` was in use. Report it and use `--install` later. Never close the user's game. Code 75 means that they opened another game and everything stopped.
- The last number used is in `../<slug>-data/version.txt`. In a game that already counts, write its number there before the first delivery.
- Notices, credits and instructions in `Tools/batch/player/` travel with every build.
- `python Tools/batch/publish_windows.py --verify 42` checks an archived build. The wiki serves `/builds/<Name>-<revision>-Windows.zip` from its `windows.json`, and keeps an attached `clip`.
- Older games keep their own build script until they are migrated. Check what theirs calls `latest` first.
- Which builds to keep and how to restore one is in [storage.md](storage.md).

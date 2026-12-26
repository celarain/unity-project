# Versions and delivery

Read this before making a build, handing it over or touching the format of the saves.

## The version number

- **Small, in the main menu**, in the language of the game (`Version 0.0042`), only on the main page. Readable at 1280×800 with the largest text, and covering nothing.
- **Four decimals that rise with every build handed over.** A build that only fixes adds 0.0001. One that brings something new adds 0.0010, in normal addition: ten of these make 0.0100. No letters, dates or commit names. A number is never used twice, not even one from a withdrawn build.
- The build script raises it. Whoever builds only says whether it is a fix or something new. The game, `BUILD.json`, the journal and the message to the user show the same number, because it is how they know what they are playing.
- Read it from `Application.version` or from `BUILD.json` beside the executable, and show nothing when there is none. A game that already counts keeps counting from where it is.

## One final test per delivery

While a game is in development, **nobody tests on the way**. Write everything, compile, make the build and test that build once. Then hand it over. Test batches, measurements, screenshots for approval and videos at every step are what makes work slow. The full suite runs only before [publishing](publishing.md) or when the user asks.

The final test is done by whoever builds, on the executable, with a separate save folder. It takes a few minutes:

1. It opens, and the menu shows the number about to be given.
2. A new game starts, saves, closes and continues from there.
3. A save from the previous version opens.
4. It plays for a moment where the change is, without errors in the log.

If something fails, fix that and hand over. Anything minor that turns up goes to the queue. Keep a card's note honest about what nobody has tried.

If the build script runs the project's tests and they grow past two minutes, give it the short set and keep the rest for publishing.

## From a commit to the user

1. Join the finished branches in `main`. One person joins and builds, in one pass.
2. Reserve a turn and build in a synchronized clone, **into a new folder**. Never write over the copy the user has, which may be open.
3. Run the final test on it.
4. Promote it to the fixed path the user always opens. If any step fails, what they had stays in place.
5. Put it on the Deck, following [steam-deck.md](steam-deck.md).
6. Move the cards to review in that same step, and tell the user the number and what they can try, in two lines.

**Install the moment the test is green.** Do not hold a good build for photos, a video or the next change. Copies for trying something out live apart, with their own save folder and another name, and are never promoted.

## Saves

- The user's saves and settings are never touched, moved or deleted, not even to test. Copy them somewhere else and work with the copy.
- Every save carries a format number, and each change of format brings the step that converts the previous one. Keep one real save per old version as a frozen test file.
- Write the new file beside the old one, then swap, and keep the previous one as a copy. A cut halfway must leave a good file.
- A save from a newer version is not opened or overwritten. Say so on the screen.
- On Windows, a program started from an agent's session may see a private copy of the registry and app folders. Check the user's real settings from a normal terminal before restoring anything.

## The tools of a generated project

From the game folder, with an editor turn:

```powershell
powershell -NoProfile -File Tools/batch/build_windows.ps1 -Card 42            # build, archive, update latest
powershell -NoProfile -File Tools/batch/build_windows.ps1 -Card 42 -NoLatest  # a copy for trying something
powershell -NoProfile -File Tools/batch/build_windows.ps1 -LatestOnly 42      # retry when the game was open
python Tools/batch/publish_windows.py --verify 42
```

- `../<slug>-data/Builds/0042/` keeps the executable with its files, the ZIP and `BUILD.json`. `Builds/latest/<Name>.exe` is the fixed path for the user, and `latest/FROM.txt` says where it comes from. Logs go to `Logs/`.
- Exit code 3 means that the build is good and `latest` was in use. Report it and retry later. Never close the user's game.
- Notices, credits and instructions in `Tools/batch/player/` travel with every build.
- The publisher writes `number`, `revision` and `sha256` in the wiki's `windows.json` and keeps an attached `clip`. The wiki serves `/builds/<Name>-<revision>-Windows.zip`. Older manifests without a number still work.
- Older games keep their own build script. Check how it packages and what it calls `latest` before changing it.
- Which builds to keep and how to restore one is in [storage.md](storage.md).

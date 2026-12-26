# Disk and cleanup

Read this before creating a clone or a large folder, when closing cards and when space runs low.

## Everyday rules

- **Everything lives in four places:** the game, `<slug>-data`, `<slug>-wiki` and `_worktrees`. Nothing in the root of a drive, loose beside the projects or in a folder invented for the occasion. Temporary work goes in `<slug>-data/Captures/NNNN/`.
- `Captures` is for things that will be thrown away. The wiki keeps its own copy of what matters. **Attach the evidence before moving the card**, because moving it to review or closed empties the images, video, sound and builds of that folder at once. Scripts, texts and saves stay.
- Never more than 15 GB in `Captures`. Do not wait for the disk to fill. Shared folders without a card are emptied by hand after a few hours.
- `NO-VACIAR.txt` inside a folder keeps it whole. Use it for originals from the user, clips waiting for an answer and what a test still needs, and remove it afterwards.
- A script that others depend on, such as the one that builds or hands out turns, moves from Captures to the game's `Tools/` and into Git as soon as it is used twice.
- Whoever makes a test copy of the game deletes the previous one of theirs. A clone, download or model that is no longer used is removed by whoever brought it.
- Builds, archives, logs, raw captures and bought packs never go to Git.
- Never delete what you did not create without looking at what it is. Saves, originals and other people's changes are never deleted to make space.

```powershell
python tools/clean_captures.py --lighten --apply 42   # from the wiki: empty the heavy files of a finished card
python tools/clean_captures.py --apply 42             # remove its whole folder once the journal copies are checked
```

Without `--apply` they only show what they would do.

## What to keep of each build

`latest`, the current one, the three most recent and those pinned stay whole. Older ones keep the verified ZIP and `BUILD.json`. With `"keep_archives": 0` in `Tools/batch/storage.json` they are removed whole, and with 5 only the last five ZIPs stay. Pin first any old build that must survive. Only numbered builds are removed, and never one with anything inside that the publisher did not write.

The commands below run from the game root. The installed skill also supports `python "<skill>/scripts/project.py" storage "<game>"`. Older projects can keep their existing scripts. Confirm their layout and publisher before migration.

## Inspect first

- `python Tools/batch/storage.py audit` prints logical byte counts, clone status and cleanup candidates. Add `--report` for a local JSON file under the local data folder under `Logs/`. Use `--shared` only for an authorized machine-wide audit. A shared report or maintenance log belongs in the user's private unity-project storage directory. Keep it outside game repositories and wikis.
- Reserve a turn, which picks the most recently used clone of the game. `python Tools/batch/storage.py slot` suggests a slot. Check the chosen branch, HEAD, changes, local commits, ignored files and owner before use. Bring a clean clone up to date by fast-forward only. A dirty or stale checkout blocks the test until reviewed. Check existing stashes before preserving generated settings again. Never drop, overwrite or silently stash someone else's work.
- Keep one warm clone per project, and another only while two editors work at once. Protect manual work with `.git/unity-owner`. This marker blocks all batch use. Remove only your own marker once your work is safe and you hold the editor queue. Keep the queue current. Use ordinary source checkouts for code-only work. Host-managed Git worktrees and linked folders stay outside cache cleanup.
- The free-space check warns below 100 GB, requires reuse below 50 GB and pauses heavy builds below 25 GB. Recheck after maintenance. A seven-day idle clone can be reviewed for retirement. Inspect all branches, stashes, changes, commits, ignored files, running processes, locks, queue and owner. No command here deletes a checkout.

## Maintenance

1. Run `python Tools/batch/storage.py clean` for a preview. Review candidates and the active tasks. `clean --cache <slug>-3 --apply` limits work to one clone. A different project's cache requires explicit permission and `clean --shared --cache <other-slug>-3 --apply`. Never use an unspecific shared cleanup.
2. `clean --apply` handles this project only. It can remove selected regenerable directories inside Library after 72 idle hours in secondary clones. It preserves source files, other Library content and Git history. It also checks release archives, compresses old logs when the checked gzip is smaller and updates the Git commit graph. Never perform a destructive prune.
3. After a delivery, `after-build` checks this project's builds and logs and refreshes the local report. This step never cleans editor caches. The defaults in `Tools/batch/storage.json` retain 30 days of plain logs and three recent numbered players. The current manifest and latest origin stay protected. Add four-digit strings to `pins` or place `.keep` in a numbered folder to preserve it. Historical folders without publication metadata stay untouched.
4. Only a complete, verified older player can be reduced to its ZIP and BUILD.json. Check the SHA-256 digest and every runtime file first. Restore with `python Tools/batch/storage.py restore --number 0042 --apply`. Verify with `python Tools/batch/publish_windows.py --verify 42 --no-latest`. Pin restored builds you intend to keep unpacked.
5. Keep original screenshots in the wiki, reuse matching evidence, and serve small in-memory thumbnails. Use the card-specific capture cleanup after validating all links. Never rewrite or delete original journal media for disk savings.

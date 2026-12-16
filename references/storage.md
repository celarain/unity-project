# Editor clones and local storage

Run the following from the game root. The installed skill also supports `python "<skill>/scripts/project.py" storage "<game>"`. Older projects can keep their existing scripts. Confirm their layout and publisher before migration.

## Inspect first

- `python Tools/batch/storage.py audit` prints logical byte counts, clone status and cleanup candidates. Add `--report` for a local JSON file under the data repository's ignored Logs folder. Use `--shared` only for an authorized machine-wide audit. A shared report or maintenance log belongs in the user's private unity-project storage directory. Keep it outside game repositories and wikis.
- Reserve the editor queue. Omit `-Slot` to prefer a clean, synchronized, recently used editor clone. `python Tools/batch/storage.py slot` suggests a slot. Check the chosen branch, HEAD, changes, local commits, ignored files and owner before use. Bring a clean clone up to date by fast-forward only. A dirty or stale checkout blocks the test until reviewed. Check existing stashes before preserving generated settings again. Never drop, overwrite or silently stash someone else's work.
- Keep one warm clone per project. Protect manual work with `.git/unity-owner`. This marker blocks all batch use. Remove only your own marker once your work is safe and you hold the editor queue. Keep the queue current. Use ordinary source checkouts for code-only work. Host-managed Git worktrees and linked folders stay outside cache cleanup.
- The free-space check warns below 100 GB, requires reuse below 50 GB and pauses heavy builds below 25 GB. Recheck after maintenance. A seven-day idle clone can be reviewed for retirement. Inspect all branches, stashes, changes, commits, ignored files, running processes, locks, queue and owner. No command here deletes a checkout.

## Maintenance

1. Run `python Tools/batch/storage.py clean` for a preview. Review candidates and the active tasks. `clean --cache <slug>-3 --apply` limits work to one clone. A different project's cache requires explicit permission and `clean --shared --cache <other-slug>-3 --apply`. Never use an unspecific shared cleanup.
2. `clean --apply` handles this project only. It can remove selected regenerable directories inside Library after 72 idle hours in secondary clones. It preserves source files, other Library content and Git history. It also checks release archives, compresses old logs when the checked gzip is smaller and updates the Git commit graph. Never perform a destructive prune.
3. After successful publication, `after-build` checks this project's builds and logs and refreshes the local report. This step never cleans editor caches. The defaults in `Tools/batch/storage.json` retain 30 days of plain logs and three recent numbered players. The current manifest and latest origin stay protected. Add four-digit strings to `pins` or place `.keep` in a numbered folder to preserve it. Historical folders without publication metadata stay untouched.
4. Only a complete, verified older player can be reduced to its ZIP and BUILD.json. Check the SHA-256 digest and every runtime file first. Restore with `python Tools/batch/storage.py restore --number 0042 --apply`. Verify with `python Tools/batch/publish_windows.py --verify 42 --no-latest`. Pin restored builds you intend to keep unpacked.
5. Keep original screenshots in the wiki, reuse matching evidence, and serve small in-memory thumbnails. Use the card-specific capture cleanup after validating all links. Never rewrite or delete original journal media for disk savings.

# Windows builds and wiki evidence

## Deliver a playable version

1. Read the local project rules, package tool and wiki config. Use the existing build depot. For a generated project, the depot is the local `<slug>-data/Builds/` directory. Resolve the name from `config.json` and the revision from the tested clone. Keep the previous working version until its replacement passes.
2. Reserve an editor turn. From the game run `Tools/batch/build_windows.ps1 -Card 42` against a synchronized clone. Use the delivery card number. The release includes the full runtime and the notices, instructions and credits supplied under `Tools/batch/player/`. Keep a tagged project’s own packager when it already packages and tests these files.
3. The publisher verifies the player against the ZIP and stores the complete runnable archive in `Builds/0042/`. The user always launches `Builds/latest/<Name>.exe`. Check the absolute origin recorded in `latest/FROM.txt` and run `python Tools/batch/publish_windows.py --verify 42`. Use `-NoLatest` for experiments and development. On a locked or failed promotion, report exit 3 and the numbered build, then retry with `Tools/batch/build_windows.ps1 -LatestOnly 42` when the game is closed. Follow [retention and restore](storage.md) for previous deliveries. Keep every verified ZIP and its metadata. Never force-close the user’s game.
4. The publisher sets `number` (four digits), `revision` and ZIP `sha256` in the wiki’s `windows.json`, preserving an attached `clip`. Test the extracted game with an isolated save. Verify the served `/builds/<Name>-<revision>-Windows.zip` against its digest. Existing project routes and manifests without a number remain supported. Give the player the fixed executable path, numbered directory, verified download, and tested revision.
5. Copy evidence to the journal. Once all dependent work is done, check the card, images and reports, then run `python tools/clean_captures.py 42` for a preview and `python tools/clean_captures.py --apply 42` from the wiki to remove the finished folder. Use specific card numbers only. Alternatively add `--clean` to a final review submission. Review and close run the same checks and then only empty media, compiled output and game copies (`--lighten`). Keep unresolved folders and active tests. Store reusable fixtures and user originals outside Captures. After cleanup verify the journal, media, archive, download and handoff again.

## Review a card

Use the wiki's own CLI from the wiki root. Check its help when working on an older project.

- For visual changes show a representative screenshot from the current revision first, with a specific caption. Keep the original reference separate. Use the card number and a clear caption for each additional view. For technical checks attach the report and explain the result and limits.
- Use `--front` to lead with new evidence. Repeat `--proof` and `--caption` in matching order. Reuse an existing wiki-owned `img/…` path for identical content. Use `attach` for context on an existing review and `move N review` with fresh evidence for another review.
- Confirm the cover precedes the notes in the diary and detail page. Verify board previews, filters, quick view, theme, search, thumbnails, zoom, keyboard navigation, audio and video. Link the optional gallery only when its page exists. Adapt the banner, palette and typography to the current game. Preserve readable layouts on narrow screens.
- Viewing, acceptance and closing are separate. Match pasted numbers and titles before recording `seen`. Check the pending count and Archive after the open tabs refresh. Preserve local selections on other cards. Leave incomplete work open and record the next concrete check.

## Optional gallery and theme

Use `docs/Galeria.md` in Spanish or `docs/Gallery.md` in English. The generated wiki adds its gallery link when the page exists. The cover, MP4 and ZIP links work independently. For a photo grid, use the existing journal viewer with an attached image's real filename.

```html
<div class="frames gallery-grid">
  <figure>
    <a class="frame" href="/img/FILE.png" data-label="Caption">
      <img loading="lazy" src="/img/FILE.png" alt="Caption">
    </a>
    <figcaption>Caption</figcaption>
  </figure>
</div>
```

Apply `tools/identity.py` as soon as the idea and concept are ready. Adjust the banner focus using `--focus` and refine the game's own theme in `tools/wiki.css`. Match the light and dark accents to the game and check both at desktop and mobile widths. Keep other games' names, images and assets out of the starter.

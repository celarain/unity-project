# Windows builds and wiki evidence

## Deliver a playable version

1. Read the local project rules, package tool and wiki config. Use the existing build depot. For a generated project, the depot is the data repository's `Builds/` directory. Resolve the name from `config.json` and the revision from the tested clone. Keep the previous working version until its replacement passes.
2. Build in an isolated editor slot. Put the complete player in `Builds/<Name>-<revision>/Windows/` and the ZIP beside the Windows folder. Package the full runtime, instructions, credits and applicable notices. Save a manifest with the tested revision and SHA-256. Test the extracted ZIP with an isolated save and compare the files against the manifest. Do not use a personal save as a fixture.
3. For the generated server, the archive is `Builds/<Name>-<revision>/<Name>-<revision>-Windows.zip`. Put `windows.json` in the wiki root only once the archive is ready. Set `revision` to the lowercase Git revision, `sha256` to the ZIP digest and optionally `clip` to the filename of an attached MP4 in `img/`. Download through `/builds/<Name>-<revision>-Windows.zip`. Existing games may use a different local route. Keep their public links stable.
4. Fetch the served ZIP and compare its SHA-256 to the local file. Check the actual executable path and attach a short report to the card. Link the release, controls, media and limits from the active board and handoff. Use the new release path everywhere the player is sent to play. Record historical tests as historical.
5. Check independence in a disposable workspace. After copying proofs, remove only the test fixture's temporary capture inputs. Reopen the diary, gallery and detail view, check archived cards, play the media, and verify the download still works. Re-run status and handoff with Captures absent. Never clear a live workspace to prove independence.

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

Set `--art` and `--art-focus` in `tools/wiki.css` to position the project's own banner. Match the light and dark accents to the game and check both at desktop and mobile widths. Keep other games' names, images and assets out of the starter.

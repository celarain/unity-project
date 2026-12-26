# Wiki, cards and evidence

Read this to give a game's wiki its look, use the card tool, show evidence or serve the journal. How cards are managed is in [team.md](team.md).

## Its own look

As soon as a game has both an idea and approved concept art, give the wiki its identity in that same pass, whether during creation, design or on resuming. If one of the two is missing, note it in the handoff and do it when it arrives.

- For a new project, add `--concept "<local image>" --tagline "<short premise>"` to `create`. For an existing generated wiki, run `python tools/identity.py --concept "<local image>" --tagline "<short premise>" --style technical --focus 72` from its root. Choose technical, rounded or editorial, adjust the focal point, and set the palette with `--sky "#122439" --accent "#ffbe66"`. Refine the theme in `tools/wiki.css`. An older wiki keeps its own theme and navigation.
- Check the home page and the journal on desktop and mobile, in light and dark: legibility, keyboard focus, framing of the cover, links, search, reviews and downloads.
- Keep concept art distinct from captures of the game. Link the visual direction from Vision.
- Nothing about other games, the machine or the disk goes into a wiki, its cards or its search.

## Serve it

**The wiki is open whenever a game is being worked on.** When a session starts or resumes work on a game, serve its wiki and show it beside the chat, without waiting to be asked, and open it again if the app restarts or the page is lost. A quick question does not need it. In Claude Code it is the `wiki` entry of `.claude/launch.json` in the browser pane.

Reuse the server if it is running and its title and board match the game. Otherwise run `python tools/wiki_server.py PORT` from the wiki, hidden and only on loopback. If another service has the port, choose a free one and update the settings and documents. Keep Home, Journal, Project, Proposals and Rules as separate sections, with proposals in `docs/Proposals` and rules in `docs/Rules`.

## The card tool

Run it from the wiki, and always use it to write. Look at `--help` first in an older game, since some have more options, such as marking a card as untested or linking it to a build.

```powershell
python tools/card.py list
python tools/card.py new --title "..." --lane gameplay --milestone H1 --state queued --quote "..." --note "..."
python tools/card.py move 2 doing
python tools/card.py note 2 "..."
python tools/card.py move 2 review --front --proof ../park-data/Captures/0002/result.png --caption "..." --note "..."
python tools/card.py attach 2 --proof ../park-data/Captures/0002/tests.xml
python tools/card.py seen 2
```

- States: `queued`, `doing`, `waiting`, `review`, `later`, `closed`. `retitle` only corrects a task that has not been delivered.
- `--proof` is a result and `--capture` a reference from the user. Repeat `--proof` and `--caption` in the same order.
- `attach` adds context without changing whether the card was read. A delivery that needs another look goes through `move N review` with new evidence.
- Moving to review or closed empties the heavy files of its Captures folder, so attach first.

## Evidence

- One good image of the current version first, before the notes, with a caption that says what to look at. Then the rest. An image from another milestone does not prove this one.
- For something that moves or sounds, a short clip. For a technical check, the report and one sentence on what it proves and what it does not.
- The wiki owns its copies in `img/`. Cards, gallery and downloads must work with Captures empty.
- An optional gallery appears in the menu when `docs/Gallery.md` or `docs/Galeria.md` exists. It uses the journal viewer:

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

## What the user has viewed

In the journal, Viewed and Mark all are kept in the browser, and Copy prepares a list for the chat. When the user pastes a `Viewed:` or `Vistas:` list, match numbers and titles, run `seen N` for each, and close with `move N closed` those that are finished. Keep open what has a correction pending. Viewed cards go to the Archive and disappear from pending. Viewing a card approves its content, not other ideas mentioned in it.

On a new project, run `python tools/test_reviews.py` once from the wiki, with Chrome installed, to check marking, filters, copying and clearing.

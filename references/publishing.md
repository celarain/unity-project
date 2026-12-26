# Publishing

Read this only when a version is going to leave the house: store page, demo, public test or release. None of it is done during development.

## Before anyone outside plays it

This is where the full suite belongs. On the exact version that will be published:

- [ ] All the automated tests.
- [ ] A whole game from zero to the end, and another with the controller only.
- [ ] Saves from every version that has been handed over.
- [ ] Both languages, every screen, three sizes and the largest text. Read by native speakers.
- [ ] The Deck, with a real controller. Suspend and resume, unplug, close.
- [ ] An hour in a row: memory, stutter, heat.
- [ ] A clean Windows machine, without Unity or development tools, and with a weak graphics card.
- [ ] If there is multiplayer, two machines on different networks, with a cut in the middle.
- [ ] Test shortcuts, cheats, internal texts and logs with paths or names taken out.
- [ ] The Unity splash screen off, and the icon, window name and company name correct.
- [ ] Credits with people, music, fonts, packs and tools. Licences included.
- [ ] Ten minutes of somebody who has never seen it. See [interface.md](interface.md).

## The demo

The same game with less content, from the same code and with a switch. Nothing works differently, the progress is kept if possible, and it ends inviting to go on.

## The store page

- It says only what the game already has. No promises.
- Look for the name in stores and trademark registers before spending on it, and have a professional confirm it before paying for the page.
- The same fact everywhere: name, age rating, platforms, languages, number of areas. Check the page, trailer, credits and website together.
- Captures of the real game as it is played, 16:9 and at least 1920×1080, and in the language of each page. The first four tell what you do.
- Trailer: the game from the first second, seen as it is played.
- Declare the use of generated content where the store asks for it.
- For Steam, check the current rules on their site and count on: a wait of some weeks between paying the fee and being able to publish, several working days for each review of the page and the build, and at least two weeks with the page visible. Start two months ahead.

## Who does what

The agents prepare the builds, texts, images and answers, and leave them ready to paste. **The user does the account, identity, bank, taxes, payments, contracts, content questionnaires and the last button.** Publishing, changing the price, writing in public and replying to players always needs a specific yes.

## After publishing

- Save the exact version: commit, build and symbols.
- Fixes start from the published version, without half-done work from `main`.
- Now each update does run the full suite, and old saves matter more than anything new.

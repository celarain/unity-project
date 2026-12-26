# Languages and texts

Read this before writing any text the player sees, and when creating the text system of a new game.

## From the first day

- **Spanish and English from the first playable version**, every text, chosen in the options. The first time, take the language of the system. Any other language is added in a single pass when the texts are final, because each change would have to be paid in all of them.
- No text inside code, scenes or images. Everything comes from one place, either tables with a key per text or a function that receives both versions side by side. The second makes it hard to forget one.
- Leave the values out of the sentence (`"{0} gold"`), and cover one and many. Dates, decimals and units follow the language.
- Key and button names in a text come from the current binding and device. Never write them by hand.
- Names of people and places have an owner and a list, so they are the same everywhere.
- Code, file names, keys and commit messages are in English. The wiki is in the language of the project.

## How it sounds

- **Write each language as someone who speaks it would say it.** A literal translation is noticed at once. Say it aloud before keeping it.
- To write or translate a line you need to know who says it, to whom, when and on which screen. Send that along with the text.
- Short and concrete. On a button, what will happen. No filler, no internal names, no text that is only there to complete the box.
- Dialogue: three lines per block at most, one idea per block, and each character recognizable without the name.
- A name or a joke that does not work in the other language gets one of its own.

## Nothing cut

- The same sentence can be a third longer in the other language, and larger with the text size of the player. Design each box for the longest case, not the one on your screen.
- Before publishing, build every screen in both languages at 1280×800, 1920×1080 and 3440×1440, with the default and the largest text. Nothing cut, overlapping or outside its box. Measure it with a test. By eye you will miss some.
- Another test fails on a missing key, on an empty text, and on a text that is identical in both languages and not on the list of allowed ones, such as proper names.
- Fonts include every accent, sign and symbol of each language.
- Before publishing, someone who speaks each language natively reads it all in the game.

## In public

Captures, trailers and store pages in English, plus Spanish where the store allows a version for each language.

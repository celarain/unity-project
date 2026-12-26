# Art, sound and paid services

Read this before producing or changing art, effects, music, voices or texts for images, and before spending anything.

## One approved sample first

- Finish **one** piece completely, show it, and make the rest only after the yes. Ten half-done pieces cannot be judged, and all of them are redone.
- Once a standard is approved, new content that reaches it goes in without asking again. A change of style asks.
- Compare each piece with the best one already in the game, side by side and at the same size. If it is worse, it is not finished. Nothing that already looks wrong to you goes to the user.
- Finished means the material, edges, wear and light of the game, not a clean basic shape with a colour.
- A character has a whole body with correct proportions, even if a table will cover half of it.
- The interface uses few materials and a clear hierarchy. Decoration goes after reading.

## Show it as it will be seen

- **In the game, at real size**, in the place where it goes. Sketches and boards are only for choosing a direction at the start.
- **Effects and animation in motion**, at real speed, in a short clip. A still image hides what bothers.
- Look at a large close-up yourself first: seams, repeated edges, things that float, letters inside an image.
- When replacing something, old and new together. When choosing, numbered variants so that a number is an answer.
- Tell the user what is final and what is provisional. A concept is never presented as a capture.

## Sound

- **Effects are made with ElevenLabs**, model `eleven_text_to_sound_v3`, from the first version with sound. Name the model in the call: without it the API uses an older one. Noise and tones made by code are only for a prototype that nobody will hear, and packs or libraries only when the user asks. Propose it with its cost in the first question, instead of offering something else and leaving it out.
- One prompt, one action: who or what, the material, the place, how it ends, and what must not be heard. Ask for it close and dry, and let the game add the room. Several steps, hits or creaks in one take are cheaper than one by one, and are cut into variations afterwards.
- Single effects come as WAV at 48 kHz. Loops are asked for with `loop` and come as Opus. Measured cost: 11 to 12 credits for each second, a good deal less than the website says.
- Each sound starts when the thing happens on screen: the step when the foot touches the ground, not every so many metres.
- Agents cannot hear. They check length, volume and clipping, and the user decides.
- Send several takes numbered in one short clip, not dozens of separate files. Change one thing in each round, and after two that do not please, ask for an example they like.
- What repeats a lot is short, soft and varied. A bright effect that is nice once is unbearable a hundred times.
- Music around −19 LUFS, no clipping, loops without a gap. Effects are heard above it, and separate volumes exist from the start.

## Where it comes from

- Original work or with a licence that allows selling. Record for each piece where it comes from, the licence, and the tool and prompt when it was generated.
- Packs that were bought or downloaded stay outside Git and follow their licence. Never copy another game's art.
- Generated images come without text. The letters are added by the game, so they can be translated.
- Keep the source files: the layered image, the model, the clean take.

## Paid services

- **Ask before spending**, for each batch: what for, how many, how much, on which account. A yes covers that batch only. If the user has given a standing permission for a game, it is written in that game's documents with its service and limits, and does not extend to another game or service.
- Always with a limit per batch and an amount below which the account does not go, because several games may share it. Note the balance before and after.
- Two paid attempts without a good result: stop, and show what came out.
- Use what is free first: change what already exists, make it by code, or make it with a subscription already paid. Sound effects are the exception: see above.
- Keys stay in their local file. Never in Git, a log, a message or a brief.

# Steam Deck and controller

Read this when designing any screen or control, and before a build goes to the Deck. The `steam-deck` skill does the installation, the library entry and its artwork. Follow it instead of copying files by hand.

## Every game can be played on it

- **1280×800 is a size to design for**, not an afterthought. It is 16:10, taller than a monitor, so check full-screen drawings and anything tied to an edge.
- **Text has to be readable from the hands.** The small screen gets larger text by default, and there is an option to enlarge it more. As a floor, no lowercase letter under 7.5 pixels high at 1280×800. Check small print first: prices, hints, dates, bars.
- **Everything can be done without a cursor**, from the main menu to the last screen, including closing the game. A cursor moved with the stick is not enough.
- 60 frames by default in light games and 45 in heavy ones, with 45, 60 and 90 to choose from. On a still screen 30, and 10 when the game is not in front. It is battery and heat. A connected match never rests: the others would wait.
- Detect the Deck, but keep each default as a default. If the player chose something, that wins.
- The game closes properly, and pausing or suspending never loses progress. Under Proton, Unity may crash while closing even with everything saved. Save first, and then end the process directly.

## Controller

- Every menu works with **mouse, keyboard, stick and directional pad**, all four in the same places. The current choice is obvious at a glance, and does not depend on colour alone.
- Moving goes to what is in that direction on the screen. On opening a screen something useful is already selected, and on going back the previous choice is still there.
- Bottom button accepts, right button goes back, always. Use physical position, so it is the same on Xbox, PlayStation and Nintendo. Unity's default menu actions do not: on a Nintendo controller they accept with the right one.
- The prompts follow the last device touched and change at once. Draw the buttons of that controller.
- A button shows only when it does something there. The same action keeps the same button on every screen.
- Keys and buttons can be changed. Accept, back, pause and moving through menus stay fixed, so nobody is left without them. Offer an alternative to holding a button.
- Under Steam any controller may present itself as an Xbox one. Let the player choose the drawings as well.
- New games bring all this in `Controls`, `Glyph`, `Hints` and `ControlsPage`.
- Unplugging the controller pauses the game. Reconnecting does not produce a ghost press.
- A simulated controller is good for tests, and says nothing about comfort. Write "not tried with a real one" until someone has.

## Fluid on it

- **Processor and graphics card must work at the same time.** Unity on Windows prepares two frames ahead (`QualitySettings.maxQueuedFrames`). Under Proton the next one may not start until the previous one has been shown, so the processor waits with nothing to do. Look at `WaitForLastPresentationAndUpdateTime` in the player loop: if it takes long and raising the frame limit changes nothing, try 3, only on the Deck. In one game heavy scenes went from 38 to 44 frames per second. It adds up to one frame of delay to the controls, so try it with a real controller.
- After that, look for the most expensive part of the main thread. Both share the same power, so saving on one also helps the other.
- **Measure on the Deck itself** with a copy of the game in a folder of its own, with its own Proton prefix, copied saves and the user's options. Never next to the real saves. Start it with `systemd-run --user`: with `nohup` it dies when the connection closes. Do not query the Deck while it measures.
- **A measuring run looks like a frozen console:** it holds the screen and ignores the controls. Say so before each batch, with how long it takes, and do it only when the user says the Deck is free. The run must end by itself and give the screen back when a button is touched, the power key is pressed, the connection drops or its time is up. Test those exits first. If the user took the Deck, do not start it again without asking.
- Before measuring, check that no game is open there. Afterwards, check that the saves are unchanged and remove the copies.

## Handing over

- Standing yes for every game that is already playable with a controller: **each build goes to the Deck as well**, without asking each time. If a game is not ready for a controller, say what is missing instead of installing it. If the Deck is off or the game is open there, say so in one line and leave it for the next build. Never close a game for the user, and ask before restarting Steam.
- Copy the saves first and check that the copy contains the real save file with a date that makes sense. A folder with only logs is not a backup. Find out where that game writes on the Deck, since it may not be the folder it uses on Windows.
- Compare the files after copying, and confirm that the menu shows the new number.
- Library artwork is five pieces: cover, header, hero, logo and icon. Draw them for the game. Do not crop a screenshot.

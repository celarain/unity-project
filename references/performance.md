# Compatibility and performance

Read this for options, screens, quality levels, stutter, memory or heat.

## What every game brings

- **Frame limit at the monitor's refresh rate by default**, 165 at most, and changeable in the options, with "no limit" as a choice. More frames than the screen shows are only heat: without a limit a simple menu can keep the graphics card at 99 %. Windows reports 59, 143 or 164 for 60, 144 and 165, so round them.
- V-sync off in every quality level, or the limit does nothing.
- An argument to cap test runs, and it wins over the option.
- Full screen without borders at the monitor's own resolution by default, plus window and size. Alt+Enter changes it without triggering anything in the game.
- Quality levels for weak machines, chosen the first time by the graphics memory. If the game does not know, high.
- Text size, volume by type, screen shake, reduced flashes, help for colour blindness and remapping, from early on. Adding text size at the end means redoing every screen.
- When a default changes, players who never chose anything get the new one, and whoever chose keeps theirs. Store the number of the defaults to tell them apart.

## Screens

- Three sizes for every screen: **1280×800, 1920×1080 and 3440×1440**. Everything important in the central area, art that reaches the edges in all three. No black bars and no stretched drawings.
- Judge at real size from the built executable, not in the editor or a reduced picture. Small captures and test cameras flatter: they hide blurry letters and thin lines.
- Look at it as well **with the user's own options**, not only with the defaults. A problem may show only there.

## Runs well on a modest machine

- The goal is that it also plays well on a modest computer. As a reference, a frame costs about 6 ms at most on the development machine. The Deck and a laptop are several times slower.
- Stutter bothers more than fewer frames. The usual causes:
  - Creating objects or memory during play. Build the interface once, and reuse effects and projectiles from a pool.
  - Showing and hiding by activating whole screens. Use `Canvas.enabled` or a `CanvasGroup`.
  - Drawing or loading something for the first time in front of the player. Do it behind the loading curtain, or before it is needed.
  - Reading back from the graphics card, saving files or searching long lists on the main thread.
- Memory goes flat after entering and leaving the same place many times. If it keeps rising, something is not released.
- Rules and simulation do not depend on the frame rate. The result is the same at 30 and at 165.

## Measuring

- Only when something feels slow or before publishing. Never on each change.
- In a build and alone on the machine: no other editor or game open, same place, same options and same size as the user. Two measurements that do not meet this cannot be compared.
- Note the longest frame as well as the average, what was being done and the build number.
- Find out which part costs before changing anything. Do one change, one measurement, and keep it only if it shows.
- On the user's machine, follow the rules on heat in [unity-and-git.md](unity-and-git.md).

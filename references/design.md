# Design

Read this when proposing an idea, a mechanic, a reward or a new area, and when the user shows another game.

## Find out whether it is fun

- **Grey and playable before pretty.** The riskiest decision is tried with plain shapes, a fast restart and nothing else. No art, music, menus or numbers of balance until the user has played it and wants more.
- Only the user says whether it is fun. Bots and tests say that it works and that it can be won, nothing else.
- An idea is ready to try when it says what the player does, what they decide, what they see happen and why they would repeat it.
- For open questions, offer two or three different options, each with what it costs and the smallest way to try it. Recommend one.

## Other games are ideas

When the user sends a picture or names a game, find out **what they like about it** and rebuild that with our own world, rules and material. Never copy the layout, the names or the look. Study how the picture is organized: what is large, what is empty, what is seen first.

## Before adding anything

1. Does something already in the game do this?
2. What does it make pointless?
3. Who else uses it: enemies, allies, other areas, the controller?
4. What does it do to the difficulty and the rewards?
5. Is it understood without a message?

If it fails one, change it or leave it out. **Removing a rule is better than explaining it.** Optional content brings something of its own, not a larger number.

## Fair and consistent

- **The first area first.** It is what everybody plays, and the one that gets forgotten. Every improvement is tried there before the rest.
- The rules are the same everywhere. What changes from one area to another is who and what you meet.
- Do the arithmetic before the user has to play it: how much damage in how long, against how much life, at the level they will arrive with.
- Difficulty comes from what the enemy does and can be learned. A failure has to be understood and avoidable next time.
- A reward is noticed and changes something in how you play.
- The player's progress is not taken away. If a change affects an old save, decide what they keep.

## Simulation

Where there is a simulation (strategy, multiplayer, daily seeds, replays), it is plain C# without Unity: integers, explicit seed, fixed step, stable order. Input gives orders, the simulation resolves them and the presentation only reads. The same orders give the same result, and that makes it testable without opening the editor. In a game that does not need it, do not force it.

## If it is played with others

Decide it before the prototype grows, because adding it later means redoing the rules.

- Settle first who decides what happened: one machine, a server, or all of them computing the same thing.
- Two clients on one machine must end with the same state. Compare it by a number at the end of the match, and record the orders so a failure can be repeated.
- Different versions do not play together, and the screen says why.
- Losing the connection, coming back, pausing and somebody leaving are part of the game from the first test.
- It also has to be fun alone, or say clearly that it needs others.

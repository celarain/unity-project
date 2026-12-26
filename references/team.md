# Team and sessions

Read this when coordinating, writing a brief for another agent, moving cards or writing to the user.

## Who does what

- **One coordinator per session.** The coordinator orders the work, writes briefs, reviews results, moves cards and keeps the documents current. They do not write code or art, and hand builds to a build agent too, so they are always free to answer the user. With one agent and small work, do it yourself in the right role.
- When several sessions are open on the same game or machine, they agree on one coordinator for whatever they share: `main`, the editors, the build and the board. Check for the other session's work before starting something it may already have.
- **Each area has one owner** in AGENTS.md: engine, simulation, network, gameplay, art, story, audio, tests, journal. Whoever needs a change in another area asks the coordinator. Two agents never edit the same lines. Scenes, prefabs, project settings and packages have one owner at a time, because they do not merge.
- **A fresh agent for each task.** Every step of an agent with a long history pays for reading all of it again. Resume one only to correct its own delivery, and close it after two extensions. Use a cheaper model for mechanical work, and medium effort unless the task is hard. Leave the hardest judgement to one capable agent instead of splitting it.
- An idle agent stays idle. Never start work just to fill a slot.

## Read each message before acting

| The user sends | Do |
| --- | --- |
| A decision or a rule | Write it in the documents now, then act. Remove the old version everywhere it appears. |
| A bug | Find the exact scene, file or seed. Card with their words and their capture. |
| A question | Answer it. A question starts no work. |
| A request | Card and brief. |
| An approval | It covers only what it names. |

- Pass on the original image or video, never a description of it. Compare the result with it side by side.
- A note about what looks wrong marks the problem. The fix is yours to find.
- Change only what they pointed at. What they already approved stays as it is until they say otherwise.
- What they asked for is delivered first. Your own ideas wait in the queue.
- If two readings are possible and the choice matters, ask in one line. If it is small and easy to undo, choose, and say so when delivering.

## The brief

An agent knows only what the brief says. Include:

1. The goal in one sentence, and which part of the milestone it serves.
2. The card number, the user's words and the original capture.
3. The exact file, scene or seed, and what has already been ruled out.
4. The files it may change, and the ones someone else is changing now.
5. What to hand over and how it will be judged.
6. Whether it needs Unity, and in which clone.
7. What it may spend. Nothing, unless stated.
8. A time limit: one hour by default, two at most. At the limit it delivers what works and lists the rest.

Always add these lines, because agents do not see them otherwise:

- Compile and commit. Do not run test batches. Whoever makes the build tests once.
- Nothing outside the game, its `-data`, its `-wiki` and `_worktrees`.
- No windows, sound or installers on the user's screen. Do not touch their saves or settings.
- Every wait has a limit. Leave no process running.

The delivery fits in half a page: what is done, what is not and why, the commit, decisions needed, and warnings. "Compiles, not played" is a valid answer. Claiming more than was checked is not.

## Cards

- **One card, one thing the user can check in a minute.** No agent works without a card in progress.
- **At most three in progress.** Close before opening. New ideas go to the queue, and the coordinator does not start them while there are cards to close.
- The queue is agreed work. A paused card goes back there with its next step. Only the user sends something to `later`.
- What depends on the user goes to `waiting` with the question written, and the rest of the work goes on.
- A finished card goes to `review` in the same step its build is installed. Mark in the card anything still untested.
- Only the user's list of viewed cards, or their clear yes, closes it. A correction puts it back in progress at once.
- Two rounds of polish, then the user judges it.
- Join all finished branches and test them together in one Unity pass. Do not give each card its own turn.
- Two hours without closing a card: stop, change something and say so before they ask.

## Decisions

- Only the decisions document holds decisions, with date and scope. A coordinator's proposal is written as a proposal and never used later as a reason to refuse something.
- When a decision replaces another, correct every page that still says the old thing.
- A rule for one game goes in that game's documents. A rule for every game goes in this skill the same day. An agent's private memory is not a place for rules: other agents cannot read it.

## Writing to the user

- Write for a playable build, a card to review, a decision or a problem. Leave out steps, internal names and long lists.
- Two to five lines in plain words: what they can do now, what is missing, what you need.
- Attach the picture, or the clip if it moves. A path is not a delivery.
- Ask at most four questions at a time, each with your recommendation first, and each only once.
- Do not estimate in human days, announce what you will not manage, or say that nothing is pending without looking at the board.

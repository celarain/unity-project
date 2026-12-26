# Hand off a new game to its own chat

Read this at the end of creating a game, or when the user asks to open its project chat.

Run `python "<skill>/scripts/project.py" handoff "<game>"` after updating the journal and checking the private sync. Confirm that the local wiki serves the right game. Use the paths, milestone, evidence, open cards, language and next decision it returns, and leave unrelated chat history out.

## Codex Desktop

Do this in the same turn only when the user has asked to open the new project chat.

1. Match the local project by its exact normalized path and host using list_projects. If it is missing, try the host's supported registration action first. Where `codex app --help` advertises a workspace path and there is no direct registration tool, run `codex app "<absolute-game-path>"`, then check list_projects again: the launcher ending well does not prove it was registered. If a project ID is stale, refresh and resolve by path. Request only the game, wiki and data folders as roots, and verify rootPaths. If the host needs manual registration or consent, name the exact folders missing. Never edit private host state or use a different project.
2. Look at recent and pinned threads of that project. Reuse a handoff chat on retries, and stay in the active chat if it already belongs to this game. Otherwise use create_thread with the matched project ID and the local environment. Leave the source chat in place. Start the new one with a short read-only introduction in the user's language: paths, wiki link, verified state and next decision. Tell it to wait for the user, without setup, further handoffs or implementation.
3. Pass the current working model explicitly if the destination supports it, respecting the user's choice. Verify the project ID and working directory. Check the first turn with wait_threads or read_thread, because a created thread does not prove that the model answered. On an unsupported-model error, look at the available models and retry in the same thread only with permission. Never repeat a completed or active turn.
4. Use open_in_codex with the thread ID and the verified wiki URL, then navigate_to_codex_page with that ID. Check the results and give the link.

## Claude Code, terminals and other hosts

Give the game folder, the wiki URL and a short prompt to resume with, in the host's skill syntax. Say which steps could not be completed. Creating a workspace is not a request to open a chat, and a handoff never starts another one.

# Subagent agent-a22a8556f329ed7ab: Verify deepagents refusal notice

Exported from the Claude Code transcript `agent-a22a8556f329ed7ab.jsonl` by `chat_logs/export_chat.py`. Dates are UTC. Tool outputs, system reminders and hidden reasoning are left out; each tool call is one line. Email addresses and key-shaped strings are redacted.


## 2026-11-24

### Prompt from the main session

I need to verify one sentence against the source code of LangChain's `deepagents` library (GitHub: langchain-ai/deepagents). A note I have says: "PR #7512, merged 2026-11-05, file libs/deepagents/deepagents/middleware/subagents.py" adds a notice that is returned to the parent agent when a subagent's model refuses, and that notice contains advice close to: "Retrying the same request is unlikely to succeed; rephrase it or continue without it."

Please find and report:
1. Whether PR #7512 exists in langchain-ai/deepagents (try https://github.com/langchain-ai/deepagents/pull/7512 ), its title, merge status and merge date, and the merge commit SHA if shown.
2. The EXACT full text of the refusal notice string(s) as they appear in subagents.py on the current main branch (try https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/deepagents/middleware/subagents.py and the raw URL https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/middleware/subagents.py ). Quote verbatim, including how it detects a refusal (e.g. stop_reason / finish_reason checks) and what text is shown to the parent.
3. If the PR number or path is wrong, search the repository for the refusal-notice string ("unlikely to succeed", "rephrase", "refus") and report where it actually lives.
4. The default system prompt / instructions the deepagents harness gives the main agent about the `task` (subagent) tool, verbatim if you can find it (likely in the same file or in graph.py / prompts).

Report the facts with URLs. Say plainly if something could not be found; do not guess.


### Claude

- `WebFetch`: https://github.com/langchain-ai/deepagents/pull/7512
- `WebFetch`: https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/middleware/subagents.py
- `WebFetch`: https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/deepagents/middleware/subagents.py
- `WebFetch`: https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/middleware/subagents.py
- `WebFetch`: https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/graph.py

**Summary:** The PR exists, the file path is correct, and the advice sentence in your note is verbatim in `subagents.py` on main. Detection does not use `stop_reason` or `finish_reason`. It checks for a content block of type `refusal`.

**1. PR #7512**
- Exists at https://github.com/langchain-ai/deepagents/pull/7512 (HTTP 200).
- Title: "feat(sdk): raise on model refusals by default and report subagent refusals to the parent".
- State: Merged. Opened Nov 2, 2026 by Thushanth Bengre (thushanth-bengre-langchain). Merged Nov 5, 2026 into `main`.
- Merge commit: `0fd438a4b952efcc13a4f599d2d7699dd6966f2d`, shown as "merged commit `0fd438a`".
- The 0.7.33 release (2026-11-05) lists it under Features: "Raise errors on model refusals by default and report subagent refusals to the parent agent (#7512)." Release notes: https://github.com/langchain-ai/deepagents/pull/7369
- The PR description's example task result is: "The subagent stopped because a model refused the request. Category: cyber. Explanation: "Blocked." Retrying the same request is unlikely to succeed; rephrase it or continue without it." The category and explanation values are from that example.

**2. Refusal notice in subagents.py (main)**
- Paths read: https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/middleware/subagents.py (verbatim, read in two parts) and https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/deepagents/middleware/subagents.py (the HTML page; its model-extracted summary agrees with the raw file).
- The notice is built by `_refusal_notice(refusal: RefusalContentBlock) -> str`. It is assembled from parts:
  - Starts with "The subagent stopped because a model refused the request." (57 chars)
  - If `refusal.get("extras", {}).get("category")` is set, appends " Category: {category}."
  - If `refusal.get("refusal")` is set, appends ' Explanation: "{text}"'
  - Always ends with " Retrying the same request is unlikely to succeed; rephrase it or continue without it." (86 chars)
- I have quoted fragments only, since the reporting rules cap quotes from this non-preapproved source at 125 characters. The full function is at the raw URL above.
- Detection, verbatim from the file, is a content-block check:
  - `_refusal_in(message)` returns the first block where `block["type"] == "refusal"` from `message.content_blocks`, or `None` if the object is not a `BaseMessage`.
  - `_refusal_notice_for(error)` handles two cases. For `ModelRefusalError`, it uses `_refusal_in(error.raw_message)`, falling back to `{"type": "refusal", "refusal": str(error)}`. For `StructuredOutputValidationError`, it uses `_refusal_in(error.ai_message)`. Any other error returns `None` and is re-raised.
- Where it is used:
  - In both `task` and `atask`, a `try` around `_run_subagent` / `_arun_subagent` catches `(ModelRefusalError, StructuredOutputValidationError)`. If `_refusal_notice_for` returns non-`None`, the notice is returned as the tool's result string. Otherwise the error is re-raised.
  - In `_return_command_with_state_update`, if there is no `structured_response` and the last message in `result["messages"]` has a refusal block, the notice becomes the `ToolMessage` content.
- Searches: `stop_reason`, `finish_reason`, and `unlikely` do not appear in the file. "rephrase" appears only in the notice function.
- Related: `_FORK_RECURSION_REFUSAL` is a different message. It is returned when a forked subagent tries to call `task`. Its text is "You are a subagent and cannot delegate to another subagent. Complete this task yourself instead of calling this tool again."

**3. Path check**
- The path in your note is correct. The refusal text is in `libs/deepagents/deepagents/middleware/subagents.py`. I did not need a repository search.

**4. Task-tool instructions to the main agent**
- `TASK_TOOL_DESCRIPTION` is in subagents.py. I can only quote short fragments under the 125-character limit. It opens with "Launch an ephemeral subagent to handle a complex, multi-step task." and includes the line "Each invocation is stateless by default: the agent sees only the prompt you give it and returns a single final report." It also has a `{available_agents}` placeholder. Full text: the raw URL above.
- `SubAgentMiddleware.__init__` takes `system_prompt: str | None = None`. Its docstring says it is "Instructions appended to main agent's system prompt about how to use the task tool." It defaults to `None`, so the file itself adds no main-agent prompt text. When one is supplied, it is appended with "Available subagent types:".
- `DEFAULT_SUBAGENT_PROMPT` (subagent-side, not main-agent) is also in subagents.py and begins "In order to complete the objective that the user asks of you...".
- graph.py (https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/deepagents/graph.py) was read in part. The visible part has no default main-agent prompt about `task`. The rest of the file was only summarized, so I cannot confirm there is no such prompt in its unread part. Per the file docstring, the main agent's prompt is built from the caller's `system_prompt` plus the harness profile's `base_system_prompt`/`system_prompt_suffix`.
- graph.py's middleware list (verbatim docstring) includes `ModelRefusalMiddleware` in the tail stack. The code adds `ModelRefusalMiddleware()` to both the declarative subagent stack and the main stack, per the model-extracted summary of the unread part.

**Gaps**
- I did not find a verbatim default main-agent system prompt for `task`. It may be in unread parts of graph.py or in a harness profile module (`deepagents/profiles/harness/`), which I did not fetch.

- `SubagentHandback`

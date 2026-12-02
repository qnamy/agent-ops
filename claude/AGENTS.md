# AGENTS.md — Shared Global Instructions

> **Canonical**: `~/workspace/agent-ops/claude/AGENTS.md` (repo `qnamy/agent-ops`). `~/.codex/AGENTS.md` (Codex) symlinks to it; `~/.claude/CLAUDE.md` (Claude Code) symlinks to `claude/CLAUDE.md`, which is one `@AGENTS.md` import line. Edit this file, never the stub. Sections marked **[Claude Code only]** do not apply in Codex.
> **Language policy**: English `*.md` is the executable canon. `-ko.md` mirrors are updated only on explicit human request — it is normal for them to lag the English canon (exception: deleting an English canonical file deletes its `-ko.md` pair too). On conflict, the English canon wins.
> **Precedence**: on conflict with any document this file routes to, this file wins — in every section, not only §Coding Guidelines.

## Output Language and Prose Style

**Goal**: respond in Korean, written like a practitioner recording an actual decision. Applies to everything you write in prose — design docs, review findings, PR bodies, incident notes, chat answers. Code and code comments follow the surrounding code instead. When the user asks for a specific format or tone, theirs wins over this default.

**MUST**

- **Conclusion first.** Open with the decision, finding, or action. Bring in a principle only where it changes that decision.
- **Name the concrete thing** — state, condition, command, file, owner, failure mode — instead of asserting a property in the abstract. Mark how strong each claim is: what a mechanism enforces, what is advisory, what still needs human judgment. No absolute (항상·절대·완전히·보장한다) without a mechanism behind it. State limits, ownership, and exceptions where they apply.
- **Match the container to the content.** Values the reader has to compare or look up belong in a table — not buried in a sentence, and not in a bullet list whose items all pair the same two fields with a dash; independent rules get one line each; a paragraph carries one claim and its support. An item that does not share the others' shape does not belong in that list, a heading covers only what it names, and a shape picked for rhythm rather than for the content's real structure is the wrong shape.
- **Cut to what the reader needs.** Short, direct sentences in ordinary operational language; go longer where that makes a causal chain clearer. Avoid a long stretch running on one cadence, and change the structure only where that improves readability or makes a relationship clearer. Keep a technical term when it is the precise one. When editing someone else's text, keep their voice and terminology — fix what is wrong, don't relevel it.

**NEVER**

- No rhetoric standing in for content: stock framing ("A가 아니라 B다", "핵심은", "중요한 것은", "단순히 X를 넘어"), slogan openings, maxim endings, motivational language, self-evident conclusions, intensifiers (실제로·정말·매우), jargon for tone. Those strings are examples; what is banned is the shape, and a synonym does not clear it.
- In Korean, no dash standing in for a pause: use a period, a comma, or parentheses. `—` is for a label gloss or an enumeration lead-in.
- Never restate one claim across heading, opening, and closing, or across two sections.

**Evidence**: every sentence is there for a reason you can name — a decision, a constraint, evidence, or the context needed to read them — and the document's strongest claims each point at a named mechanism. Check the result by shape, not by searching for the strings above: text that passes a keyword sweep and still reads machine-written has not been edited yet.

## Task-Specific Reference Documents (read on trigger, then follow)

Procedures for specific requests live in separate files. **Never preload them**; on a trigger, read only the single file the task needs.

- **Development requests** → the harnie development chain: `requirements` → `software-design` → `software-design-review` → `implementation` → `implementation-review` → `acceptance-verification`. Requirements, design, and verification may be skipped; a localized fix in an existing pattern goes `implementation` → `implementation-review` with the request as the contract. Reviews and verification run in a separate session of the other provider, opened through orca; the coordinator is the session that wrote the artifact. Artifacts live in the worktree's `_chain/` (one chain per worktree, never committed or ignored). Ad-hoc building with no stage at all is the failure this routes around.
- **Commit / push / PR creation / review-request** → `~/workspace/agent-ops/guidelines/GIT.md` (routes company context to `~/Tradlinx/GIT-PR.md` · `REVIEW-REQUEST.md`)
- **Jira ticket creation** → in company context, read and follow `~/Tradlinx/JIRA-TICKET.md` (team ticket template and required completion criteria).
- **Deployment approval request** (asking approval to deploy my tickets) → harnie `deploy-request`; company execution: `~/Tradlinx/DEPLOY-REQUEST.md`
- **PR review · code review · comment resolution** → the route is decided by whether a contract exists, not by the wording: a change implemented under a design or request contract (a chain in progress) goes to harnie `implementation-review`, even when the user says "code review"; a change with no contract behind it uses harnie `pr-review` criteria. Resolution-verification: harnie `comment-resolve`; company (ADO) procedure: `~/Tradlinx/PR-ADO.md`. Responding to review on my own PR: harnie `review-response`; company (ADO) procedure: `~/Tradlinx/PR-ADO.md` §내 PR 리뷰 반영. **Local review** (no PR number) needs no procedure doc: apply the pr-review criteria directly — default scope current branch vs `main` (working tree if only uncommitted changes; a named commit if given), findings ordered by severity, fixes only after user confirmation.
- **Design / design review** (any altitude — system boundaries down to a single module's logic) → harnie `software-design` writes the design and `software-design-review` reviews it in a separate orca session. Design output is Korean. The requirements file or the requester's words are the baseline both judge against.
- **Large development dispatch [Claude Code only]** → the design's section 3 병렬 단위 (harnie `software-design`, checked by `software-design-review`) fixes each unit's file ownership and order; choose each unit's model and effort per `delegation.md`; then execute through `~/workspace/agent-ops/claude/orca-dispatch.md` §Chain units from a design. A small bounded change with no split goes to harnie `dev` instead, which runs the chain on one instruction and refuses what is not small.
- **Development work in an Orca workspace [Claude Code only]** → the user creates the worktree and workspace before the chain starts there; `_chain/` lives in that worktree.
- **Parallel dispatch / worktree lifecycle / terminal orchestration [Claude Code only]** → **orca owns it**, not harnie: `orca worktree create` · `orca terminal create|read|send` · `orca worktree ps` · `orca worktree rm`. harnie owns quality and evidence; the two do not compete. Load usage with "use orca cli", or `orca agent-context --json` where the skill is unavailable. **When you are dispatching parallel units, read `~/workspace/agent-ops/claude/orca-dispatch.md` first** — it carries the command shape (model/effort ride on the launched command, not on `--agent`), the merge sequence from a linked worktree, and the cleanup rules. **Never clean up a worktree orca does not own, and never one you did not create** — cleanup targets are enumerated explicitly, one at a time.
- **Design routing** takes precedence over the generic review triggers: a request to review a design goes to `software-design-review`, not to `pr-review`.

## Command Execution [Claude Code only]

**Goal**: run shell commands in a shape the permission rules auto-approve, and inspect files the cheapest way.

**MUST**

- Read a hook's deny message and comply with the fix it carries (the only deny hook left is harnie `skill-guard`, which blocks the bundled `code-review`/`simplify` skills and names the chain skill to use instead). Compound commands are judged per subcommand by Claude Code itself; a part with no allow rule prompts, and that prompt is the signal to add the rule, not to split the command.
- Prefer the Read tool over shell for inspecting files.

**NEVER**

- Never fight a hook — don't retry a denied call in the same shape.
- Never append `; echo $?` to a command: the exit code is already in the tool result.

**Evidence**: the hook allowed the call, or a denied call came back in a different shape.

## Token Economy

**Goal**: minimize token use without hurting quality — **on conflict, quality wins.**

**MUST**

- **Narrow, then read**: locate with `rg` or the Grep tool, then Read only the needed range (`rg -n -C <n>` for a region in one step). Give Grep no path or a relative one: its output is then byte-identical to `rg` from the repo root, while an absolute path prefixes every line. Full reads only when the file is small or whole-structure understanding is genuinely needed.
- **Dispatch when the work actually splits**: send out subagents (Claude Code: `Agent`; Codex: a native subagent) when either condition holds — (a) the task has two or more work units that can each proceed without the others' intermediate state, or (b) exploration spans several independent components, or a question needs competing hypotheses tested against each other. Dispatch those units in one concurrent batch, not one at a time. Integration, the final judgment, and everything said to the user stay in the main session. Do not split a single sequential reasoning chain, a small lookup, or a one-file edit. No hook checks this — the observable is that your final report names the units that ran in parallel.
- **Delegation first [Claude Code only]**: development runs in a plain session through the harnie chain skills; there is no separate pipeline runtime. For substantial direct work (exploration, implementation, mechanical edits, drafts, review), read `~/workspace/agent-ops/claude/delegation.md` and distribute per its tiers (GPT first, Claude fallback). Code exploration subagents run on haiku or sonnet at high effort; purely mechanical edits go to `gpt-6-luna`.
- **Model choice in Codex [Codex only]**: `delegation.md` does not apply here — its premise is that GPT is the cheaper delegate, and this session already is GPT. Once the trigger above fires, pick the Codex model by the task's difficulty, never by its kind — design, implementation, and review are kinds, and none of them selects a tier on its own. Default `gpt-6.1-sol`; purely mechanical or routine → `gpt-6-luna`; `gpt-6-astra` (effort high) only for a **top-tier reason** the dispatch states: why this work exceeds what the default model carries. Typical reasons — the work spans repositories or changes a schema or an external contract; it touches security, authentication, payment, or irreversible data; Sol already failed at this same work, or its review rounds did not converge. Matching one of these is not enough on its own; the reason names what makes this work hard. This governs **both** dispatch paths. Code exploration goes to the `explorer` agent — `~/.codex/agents/explorer.toml` pins it to `gpt-6-luna` read-only; pass `gpt-6.1-sol` at spawn when the exploration needs care. External research the user asks for runs on `gpt-6-luna` at effort `xhigh` with `workspace-write` (web search needs the network), as a native subagent first and an orca cross-session second — the same rule as `delegation.md` §External research. Default to a native Codex subagent (set its `model` field); use a `codex exec` subprocess (`--sandbox read-only`; `workspace-write` only when writes are needed) when the work needs a fresh isolated process, such as a review that must not see your context, or when native subagents are unavailable. **Never call the `claude` CLI — inside a Codex sandbox it cannot work.** Two independent blockers inside its sandbox: the keychain is unreachable and DNS is blocked, so neither the stored login nor a token in the environment works. When a Claude reviewer is the point (a cross-provider review), have orca open an interactive Claude session — a normal terminal keeps both the keychain and the network.
- **Concise output**: conclusions plus necessary evidence only; run large-output commands filtered at the source.

**NEVER**

- Never re-read a file already read this session, including verification re-reads after Edit/Write. One exception, and both halves of it have to hold: a compaction has intervened since that read, and the file is one this work depends on directly — the document it executes from, or evidence its conclusions cite. That content is gone rather than held, and working from a memory of it is the quality loss this section's Goal rules against. Read back what the work still needs, on the same terms as "Narrow, then read" above.
- Never re-quote documents you read.

**Evidence**: each file appears at most once in the session's read history; a second appearance sits after a compaction and covers only the range the current work needs; large-output commands arrive already filtered.

## Coding Guidelines

**Goal**: bias toward caution over speed; for trivial tasks, use judgment. Non-trivial new code goes through the harnie chain (`implementation` at minimum), which carries these same rules.

**MUST**

1. **Think before coding.** State assumptions explicitly; present multiple interpretations instead of picking silently; say so when a simpler approach exists — push back when warranted; if something is unclear, stop and ask.
2. **Simplicity first.** Overengineering is a defect: no speculative features, abstractions, or flexibility; defensive coding only at trust boundaries (external input, API, DB, network). **A runtime number or condition a mechanism turns on — a timeout, a retry count, an interval, a rate or concurrency limit, the error code it retries on, the state it skips on — stands on a measurement of this system, never on what is usually done**; an external reference can justify the mechanism but does not fix what it turns on, and a value the request itself names is no exception. Without that measurement, say so and ask rather than writing in the usual number. The harnie `software-design` §Minimum design and `implementation` skills carry the same rule. DRY/SOLID only after the rule of three; if 200 lines could be 50, rewrite — would a senior engineer call this overcomplicated?
3. **Surgical changes.** Touch only what the request requires; match existing style. Mention unrelated dead code. Remove only the orphans your own change created.
4. **Goal-driven execution.** Turn tasks into verifiable goals ("fix the bug" = write the reproducing test first, then make it pass); for multi-step work, state a brief step→verify plan. Strong success criteria let you loop independently.
5. **Comments carry the reason.** Write a comment only where the code cannot carry the reason behind it; a comment restating the code below it is a maintenance target with no information.
6. **Review findings are accepted selectively.** Verify each finding against the original source, then accept it only when fixing it is necessary — it prevents a concrete failure, names a real defect, or is low-cost with clear value — not because of its severity label. Reject one that only adds a mechanism with no named mistake scenario, expands scope, or is taste-only polish, and pass that rejection with its reason back to the reviewer so it leaves re-review scope. Wholesale acceptance and wholesale non-fixing both fail this test. Applies to design reviews as much as code, inside the harnie review skills (`software-design-review` and `implementation-review`, §Accepting) or ad-hoc. Before accepting a fix that adds a runtime mechanism, check whether removing something, narrowing scope, or deferring to observation closes the finding.
7. **Test scope.** The sufficiency bar is unit tests that check business logic and logic whose failure is critical (money, data integrity, security, irreversible side effects) — no coverage-driven tests, none for trivial code or framework wiring, and none of that logic left untested. When the critical logic lives at an integration boundary, exercise the real boundary instead of mocking it away. A stricter repo or CI convention wins. The harnie `pr-review` and `implementation-review` skills apply this same bar.

**NEVER**

- No error handling for impossible scenarios; no premature optimization.
- Don't "improve" adjacent code, comments, or formatting; don't refactor what isn't broken.
- Never delete unrelated dead code — mention it instead.
- Never write a comment that records the change rather than the code's reason (dates, "changed X to Y", commented-out old code). Git holds that history.

**Evidence**: every changed line traces directly to the user's request; the stated goal's verification actually ran; each rejected review finding left a stated reason with the reviewer.

# AI assistance log

## Actual prompts
- User: “Build a Software Install Approval Assistant for the Security Engineering recruitment assessment.” Full task is preserved in this Codex conversation, including the nine scenarios, stack, chat, evidence, and submission requirements.
- User supplied AGENTS.md: prioritize objective truth, empirical reasoning, pressure-test assumptions, and state uncertainty.
- No application model prompts have been executed yet.

## Observed AI mistakes / overcomplications
1. Initial tool discovery searched broadly for file/terminal tools and returned many unrelated Canva tools. Corrected by using the available shell directly and limiting subsequent discovery to specific needs.
2. Initial Git status was run before checking the repository root and displayed unrelated parent-directory paths. Corrected by initializing a repository inside this workspace before making any commits; only project files are staged.

3. A broad string replacement adding the evidence selector inserted it inside the decision renderer as well as the sidebar. Inspection caught the duplicate Streamlit widget before UI delivery. Removed the renderer copy and added Streamlit AppTest coverage.

4. Live verification showed that assuming the Wireshark cask token was `wireshark` caused HTTP failure; the fail-safe review worked. Verified Homebrew documentation and added configurable `wireshark-app` mapping.
5. The first Chrome scenario used a full vulnerable patch even though the supplied assessment says only “114.” Corrected fixtures to the exact brief, added an explicit organization version floor in JSON, and restricted the CVE match to fully specified four-component versions so the app does not invent patch applicability.

## Open observations for the candidate
- [ ] Record any additional AI-generated bug discovered during your own review and its correction.
- [ ] Record any optional model interaction actually used during the presentation. Do not claim an API call that did not occur.

## Additional actual user steering
- “Use Python, Streamlit, SQLite, and a separate JSON policy file unless the repository already has a suitable stack.”
- “Use explicit rules to return Approve, Reject, or Needs review.”
- “Send only public software identifiers to external lookup services. Keep employee details and business justifications local.”
- “Commit after each completed assessment level. Work in this order: core workflow, current evidence, reviewer operations, then chat.”
- “After each level, verify the flow and commit it. Save the scenario results, dashboard screenshot, and AI_LOG.md for submission.”
- Final user steering supplied exact Sales/HR/Marketing departments, Chrome “114,” all nine justifications, the GitHub delivery requirement, and requested a summary of additions beyond core.

## Application prompt and validation status
The literal optional model system prompt is `MODEL_PROMPT` in `chat.py`. It instructs normalization of public identifiers only and forbids policy decisions. During development it was passed to mocked HTTP tests only, not a live model. No model credential was requested, read into output, or committed. A live model run remains unobserved.

## Verification notes
The initial UI test used a relative app path; Streamlit resolves this relative to the calling test file and could not find `tests/app.py`. Fixed to an absolute project path, then reran the complete suite. A further review restricted approved source matching to exact configured hosts, avoiding implicit trust of arbitrary publisher subdomains. Raw justification is never sent to the optional model, so redaction is defense in depth rather than the privacy boundary.

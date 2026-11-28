# AI assistance log

## Actual prompts
- User: “Build a Software Install Approval Assistant for the Security Engineering recruitment assessment.” Full task is preserved in this Codex conversation, including the nine scenarios, stack, chat, evidence, and submission requirements.
- User supplied AGENTS.md: prioritize objective truth, empirical reasoning, pressure-test assumptions, and state uncertainty.
- No application model prompts have been executed yet.

## Observed AI mistakes / overcomplications
1. Initial tool discovery searched broadly for file/terminal tools and returned many unrelated Canva tools. Corrected by using the available shell directly and limiting subsequent discovery to specific needs.
2. Initial Git status was run before checking the repository root and displayed unrelated parent-directory paths. Corrected by initializing a repository inside this workspace before making any commits; only project files are staged.

3. A broad string replacement adding the evidence selector inserted it inside the decision renderer as well as the sidebar. Inspection caught the duplicate Streamlit widget before UI delivery. Removed the renderer copy and added Streamlit AppTest coverage.

## Open observations for the candidate
- [ ] Record any additional AI-generated bug discovered during your own review and its correction.
- [ ] Record any optional model interaction actually used during the presentation. Do not claim an API call that did not occur.

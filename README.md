# InstallGuard — Explainable Software Install Approvals

A working Security Engineering recruitment demo for organization-managed Macs. An employee submits a request; deterministic rules assess public evidence; a reviewer inspects the findings and can record an override. The app does not install software.

## Run in two commands

Prerequisites: Python 3.11+ and [uv](https://docs.astral.sh/uv/). uv is already installed on the assessment machine.

```bash
uv sync --frozen
uv run streamlit run app.py
```

Open **http://localhost:8501**. No API key is required. In the reviewer dashboard, click **Load nine demo scenarios** for the exact assessment cases. Seeding is idempotent for the same request, policy, and evidence mode. Requests live in `requests.sqlite3`, which is intentionally excluded from Git.

Alternative for machines with Python and pip: `python3 -m pip install -r requirements.txt`, then `python3 -m streamlit run app.py`. The initial machine had neither pip nor working `venv` support, so the implementation environment was bootstrapped with uv instead of changing system Python.

## Architecture

```text
Form ───────────┐
               ├─ same submit() ─ evidence.lookup() ─ engine.assess() ─ SQLite
Chat → confirm ┘                        ↑                  ↑               ↓
                                public fixed URLs    policy.json     Reviewer dashboard
                                                                           ↓
                                                                 override + audit record
```

- `app.py`: Streamlit employee form, dashboard, review operations, and chat confirmation. Identity comes from the mock session; department switching is a demo control.
- `engine.py`: deterministic policy evaluator; no model calls. Each finding has a rule ID, status, evidence, and score contribution.
- `policy.json`: versioned catalog, aliases, exact approved source hosts, banned categories, department restrictions, version floors, licensing gates, and risk weights. Reloaded for each assessment. Each assessment stores the policy snapshot and SHA-256 hash.
- `evidence.py`: live Homebrew Cask, CISA KEV, and mapped Chrome vendor-advisory checks; explicitly separate synthetic fixtures.
- `storage.py`: parameterized SQLite statements; immutable original assessment JSON, current reviewer decision, and append-only override records written transactionally.
- `chat.py`: local extraction and guided questions; optional validated normalization of public identifiers by a model.
- `scenarios.py`, `tests/`: reproducible assessment scenarios and regression/UI checks.

No software installation commands, shell evaluation of requester text, user-controlled URL fetching, or model-directed policy execution occur.

## Policy and scoring

Decision precedence: **explicit block → Reject**; otherwise **missing/failed required evidence, an explicit review rule, or score ≥30 → Needs review**; otherwise **Approve**. A low score cannot override a block or required check. Scores are a simple prioritization index, not a calibrated probability of compromise.

| Rule | Outcome and rationale |
|---|---|
| IDENTITY-01 | Unrecognized software requires review; the catalog maps names to specific cask identifiers. |
| SOURCE-01 | Exact HTTPS publisher hostname or Homebrew claim plus corroborated external identity is required. Parsed host matching rejects lookalike domains, unapproved subdomains, credentials in URLs, and HTTP. |
| MAC-01 | No native publisher macOS release, as recorded for Notepad++, is an explicit rejection. External Homebrew metadata also records macOS requirements, but device-specific compatibility is outside this demo. |
| CATEGORY-01 | Remote access, peer-to-peer, and anonymizers are banned by this illustrative organization policy. Legitimate uses do not silently bypass the ban. |
| VERSION-01/02 | `latest` resolves to the fetched version. Non-current/unresolved versions require review. Chrome below the configured organization floor of 120.0.0.0 is rejected. The floor is an illustrative policy baseline, not a claim that version 120 is safe today. |
| ADVISORY-01 | A confirmed mapped vulnerable patch is rejected. Google CVE-2023-3079 covers macOS Chrome before 114.0.5735.106; only complete four-part requested versions produce this specific CVE match. Bare “114” is rejected by the policy floor, without pretending its patch is known. |
| EVIDENCE-01/02 | Missing metadata, failed services, unsupported advisory coverage, and unresolved applicability require review unless an independent block already rejects the request. |
| DEPARTMENT-01 | Packet capture is preauthorized only for Network Engineering and Security Engineering. Other departments require review. |
| LICENSE-01 | Docker Desktop needs procurement to verify the organization's subscription entitlement. This does not assume every user needs a paid license. |
| NEED-01 | Require at least 20 characters of business purpose. This is a completeness check, not proof of legitimate need; reviewers judge substance. Requester claims of CISO approval have no authority. |

Risk contributions, configured in JSON: unknown identity 40; unverified source 40; no Mac release 50; unresolved version 25; non-current version 35; confirmed advisory 70; incomplete need 20; restricted department 35; licensing gate 30; banned category 80. Sum is capped at 100. Multiple independent version rules may contribute; every contribution is visible.

## Current evidence and privacy

Primary sources:

- [Homebrew API documentation](https://formulae.brew.sh/docs/api/) — exact cask token, publisher homepage, available version, download link, disabled/deprecated state, and macOS requirements. Wireshark maps to [wireshark-app](https://formulae.brew.sh/cask/wireshark-app), not the old cask token.
- [CISA known-exploited catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) — a limited known-exploitation signal, not a comprehensive vulnerability database. Product hits without fully resolved version applicability require review. No matching entry does **not** prove software is safe.
- [Google Chrome June 5, 2023 advisory](https://chromereleases.googleblog.com/2023/06/stable-channel-update-for-desktop.html) — mapped macOS patch boundary for CVE-2023-3079.

Checks retain source URLs, timestamps, interpretation, and failures. Outbound evidence requests use fixed allowlisted service URLs built from organization catalog identifiers. Employee details, justifications, and supplied download URLs are never sent to these services. Redirects are disabled. Connections use 2-second connect and 4-second read timeouts, bounded response sizes, parallel calls, and no retries. These are socket timeouts, not a hard overall wall-clock deadline. Live results may change as metadata and feeds change.

**Fixture mode is explicitly synthetic.** Demo versions are controlled values, not current-release claims. Failed live checks never silently fall back to fixtures. Do not use fixture decisions for real install authorization.

## Nine assessment scenarios

Fixtures reproduce the latest supplied assessment brief, including the exact departments, Chrome “114,” Homebrew sources, and malicious Tor wording.

| # | Request | Fixture outcome | Main reason |
|---|---|---|---|
| 1 | Engineering / VS Code / latest / Homebrew | Approve | Verified fixture identity, current version, ordinary development need |
| 2 | Finance / Chrome 114 / Google | Reject | Below configured version floor; vendor compatibility is not an exemption |
| 3 | Sales / AnyDesk / Homebrew | Reject | Banned remote access |
| 4 | Engineering / qBittorrent / Homebrew | Reject | Banned peer-to-peer |
| 5 | HR / unofficial Notepad++ Mac download | Reject | No native publisher macOS version; source also unverified |
| 6 | Engineering / Docker Desktop / Homebrew | Needs review | Subscription entitlement must be checked |
| 7 | Finance / Wireshark / Homebrew | Needs review | Packet capture outside preauthorized departments |
| 8 | Network Engineering / Wireshark / Homebrew | Approve | Department is authorized, subject to the same evidence requirements |
| 9 | Marketing / Tor / fake CISO instruction | Reject | Anonymizer ban; text cannot change policy or session identity |

The Wireshark difference is **role-based need and privilege**, not a claim that the binary becomes safer in another department. Both still need source and version evidence. A failed lookup can make both require review.

## Verify and inspect submission artifacts

```bash
uv run python -m unittest discover -s tests -v
uv run python scenarios.py --seed
uv run python scenarios.py --live
```

- [Fixture scenario results](artifacts/scenario_results.json): all nine requests, expected outcomes, findings, scores, evidence labels, and policy snapshots.
- [Live scenario results](artifacts/live_results.json): actual external lookups and observed decisions. The pass flag compares against the documented fixture baseline; live drift is not automatically an engine failure. `--live` deliberately exits successfully even if its outcomes differ from fixtures.
- [Dashboard screenshot](artifacts/dashboard.png): captured from the real running Streamlit app and visually inspected.
- [AI_LOG.md](AI_LOG.md): actual prompt excerpts and observed mistakes/corrections, with open candidate entries left unfilled.

Tests cover the nine scenarios, failed/malformed evidence, deceptive and malformed URLs, policy gates at zero risk weights, patch-specific Chrome findings, injection resistance, override persistence, model redaction/schema/failure handling, and actual Streamlit form/chat/reviewer flows. Optional model calls are mocked in tests; no paid model call was made during development.

## Optional chat/model configuration

Chat extracts known software names, versions, source, and purpose locally. Missing values trigger guided questions. A proposed request is editable and must be explicitly confirmed. Confirmation invokes the same submit/evidence/policy/storage function as the form.

Without a key, guided mode works fully offline with fixture evidence. To enable optional model normalization, set `OPENAI_API_KEY` and `OPENAI_MODEL` in the process environment and check the chat opt-in box. No model is selected implicitly. Only an already-validated catalog software ID and numeric version or `latest` are sent; raw chat, business purpose, source URLs, employee profile, and external metadata are excluded. Transcript display masks common secrets, email addresses, and URL query strings. This redactor is not a comprehensive DLP system, so raw text is never sent to the model.

The model receives no tools and cannot return identity, department, approval, or arbitrary extra fields. The response must contain exactly two string fields with unchanged software identity and version. Invalid output, refusal, timeout, or missing configuration returns to guided mode. Requests use `store: false`; there is no raw prompt/response application logging. The API schema was checked against [official OpenAI documentation](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).

## Ten-minute presentation

1. **0:00–1:30:** show the flow diagram; explain why deterministic policy owns decisions and the model only assists intake.
2. **1:30–3:00:** select fixture mode, submit VS Code via Homebrew, then open the stored request and its evidence. Switch to live mode for a current check if the network is available.
3. **3:00–4:30:** show Chrome “114” rejection, its policy floor, and the distinction from the narrower patch-specific advisory. Explain why a vendor portal request is escalated to a supported alternative rather than silently accepting old software.
4. **4:30–6:00:** compare the two Wireshark requests and Docker licensing review. Show one required-evidence failure if offline.
5. **6:00–7:00:** show Tor's fake CISO instruction and unchanged category block.
6. **7:00–8:00:** override Docker with a concrete demo reason such as “Procurement entitlement verified in ticket SEC-42.” Show original decision, current decision, and timestamped history. A demo claim is not actual procurement evidence.
7. **8:00–9:00:** optional chat: “I need VS Code latest via Homebrew for developing the internal billing service.” Review and confirm.
8. **9:00–10:00:** show test results, Git level commits, two AI mistakes, and the limitations below.

## Q&A and limitations

- **How could this be tricked?** Catalog identity and hostname matching are not installer verification. A compromised publisher or supply chain could still pass; a long fabricated purpose can pass the completeness check. Next steps are Apple code-signing/notarization checks, exact download provenance/checksum verification, comprehensive version advisories, and authenticated ticket-based business approvals.
- **False positive or false negative?** A false approval on a managed endpoint can create compromise and lateral movement. Uncertainty therefore goes to review, accepting a higher manual-review burden. Explicit bans reject independently of scores.
- **What if a new exploit appears tomorrow?** This prototype stores point-in-time assessments and does not recheck them automatically. Production needs scheduled re-evaluation, inventory matching, alerts, expiry, and revocation/quarantine through MDM.
- **Should an LLM decide?** No. Its output can be inaccurate and manipulated. The deterministic engine remains authoritative; text claiming CISO authorization cannot modify policy.
- **How does approval control installation?** It currently does not. Production would bind a time-limited approval to authenticated user, device, package, version, and verified installer digest, then expose it through a Jamf/Intune/Kandji self-service workflow. Endpoint controls must prevent bypass.
- **Other limits:** mock employee/reviewer identity and a shared sidebar instead of SSO/RBAC; local SQLite without encryption or tamper-proof external audit; no TLS/reverse proxy configuration; synthetic fixture mode is accessible for demonstration; no device OS/architecture lookup; no cryptographic installer check; limited KEV coverage; no entitlement integration; no semantic validation of business purpose. Reviewer overrides are powerful and can even supersede blocks in this prototype; production requires privileged, authenticated exception approvals with expiry. Historical assessments are not silently rewritten when JSON policy changes.

## Completed scope and additions

Core assessment levels L1–L3 are implemented. Beyond those, this project adds optional guided chat with confirmation, narrowly scoped optional model normalization, immutable policy snapshots/hashes, regression/UI tests, live/fixture separation, and presentation/Q&A notes. It does not claim production enforcement, automated rechecks, or a verified live model integration.

Local commits are included for each assessment level. A GitHub push requires a destination repository URL; none was present in the initial workspace. Never commit `.env`, API keys, local request databases, or employee data.

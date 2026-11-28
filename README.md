# InstallGuard

Security Engineering assessment prototype. Python + Streamlit + SQLite; policy in `policy.json`.

## Setup (two commands)

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

The core workflow stores requests and immutable policy assessments locally. No software is installed. Evidence checks are added in the next assessment level. Until those checks succeed, requests require review.

## Evidence (level 2)

Live mode fetches only fixed Homebrew cask endpoints, the CISA KEV feed, and (for Chrome) Google's June 2023 advisory. Public catalog identifiers are the only lookup inputs. Employee data, justifications, and supplied download URLs never leave the app. HTTPS source matching uses parsed hostname boundaries, not substring matching. A publisher-domain match corroborates identity, not binary signing or notarization.

Source references: https://formulae.brew.sh/docs/api/ ; https://www.cisa.gov/known-exploited-vulnerabilities-catalog ; https://chromereleases.googleblog.com/2023/06/stable-channel-update-for-desktop.html . The Chrome advisory fixed macOS CVE-2023-3079 in 114.0.5735.106. A request for 114.0.5735.90 is covered; a bare “114” is conservatively treated as below that patch and also non-current.

CISA is a limited known-exploited catalog, not a full vulnerability database. Any product-level hit without fully mapped version applicability requires review. Every failed required lookup causes review unless an independent explicit policy block already requires rejection. Requests have per-connection/read timeouts, response limits, and no automatic retries. Fixtures are synthetic, prominently labeled, never substituted silently for failed live calls.

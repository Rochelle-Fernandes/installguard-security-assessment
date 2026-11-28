# InstallGuard

Security Engineering assessment prototype. Python + Streamlit + SQLite; policy in `policy.json`.

## Setup (two commands)

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

The core workflow stores requests and immutable policy assessments locally. No software is installed. Evidence checks are added in the next assessment level. Until those checks succeed, requests require review.

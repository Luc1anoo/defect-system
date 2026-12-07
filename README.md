# Defect Management System (MVP)

Python + Streamlit + SQLite + Plotly demonstration for wafer/quartz surface defect management.

## Features

- Query and Summary across site, substrate, process, inspection equipment, recipe and time.
- Single-substrate and multi-substrate defect MAP.
- Defect size histogram and stacked distribution.
- SPC trends for counts, average size and density (demonstration limits only).
- Microscope-style generated photos and defect position lookup.
- Human review retaining the instrument's original classification.
- SPC SPEC management.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed_data.py
streamlit run app.py
```

Open http://localhost:8501.

**Test data are synthetic.** The image set and SQLite database are generated locally by `seed_data.py` and should not be committed as production data. This is a demonstration MVP, not a production-qualified fab quality system. Formal SPC, authentication, permissions, approval flow, equipment ingestion and audited change control remain future work.

RoadSense — Complaint history and model-review patch
===================================================
This is an overlay for RoadSense_deployment_ready, not a new project.
Stop Streamlit. Extract the ZIP and copy ALL files into your existing
RoadSense_deployment_ready folder (where app_streamlit.py lives).
Choose Replace files when prompted. Do not delete .venv, models, .env or outputs.
No new packages or API keys are needed.

PowerShell, with the existing .venv activated:
  $env:PUBLIC_DEMO="1"
  $env:ENABLE_GEOCODING="0"
  $env:VLM_PROVIDER="offline"
  python -m pytest -q
  streamlit run app_streamlit.py

PUBLIC_DEMO=1: Streamlit stores private session history in a temporary SQLite
database. The count, history table, severity/damage/location charts, map, and
saved PDF download work within that session. A browser reload/new session or
server restart may clear the history. PDF/image files are temporarily stored
on the host and opportunistically cleaned after an hour. Never upload private
photos or sensitive coordinates. No complaint is sent to a government agency.

For durable local history, stop Streamlit and run:
  $env:PUBLIC_DEMO="0"
  $env:ENABLE_GEOCODING="1"
  streamlit run app_streamlit.py
Records then use your original outputs/database/complaints.db.
Never run with PUBLIC_DEMO=0 on a publicly accessible anonymous server.
GPS location lookup is optional; when offline, charts group approximate GPS.
Built-in demo road names and coordinates are illustrative, not verified.

Try Live Demo -> Pothole (Automatic), then Alligator Crack (choose Alligator
Crack in optional human review), then Transverse Crack (choose Transverse
Crack in optional human review). All three should appear in Complaint History.
Click Damage Map for their locations. Each successful run creates a new draft.

MODEL FINDINGS
Existing best.pt (four classes, 22.5 MB) and alternate best.pt.zip (PyTorch
checkpoint stored in the original archive, 207 MB, RDD classes D00/D10/D20/D40)
were compared using actual CPU inference at confidence 0.15, IoU 0.45, 640 px.
Preset                 Existing top       Alternate top
Pothole                Pothole 85.2%      Pothole 80.1%
Alligator              Pothole 71.2%      Pothole 50.6%
Longitudinal           Pothole 66.0%      Pothole 34.6%
Transverse             No boxes           No boxes
Severe                 No boxes           No boxes
These are sample observations, not formal evaluation metrics.
The original smaller model is retained. The hard-coded pothole-first ranking
was replaced with confidence ranking. Human review explicitly labels the
reported class separately from the raw model boxes and scores. If there are
no confident boxes, a manually reviewed draft has REVIEW severity and no
automatic priority. It never fabricates boxes. Real model accuracy needs
a balanced labeled validation set and potentially retraining.

The three previously unsaved public demos cannot be restored automatically.
The legacy Gradio UI was not changed; public deployment uses Streamlit.
Docker and GitHub Actions remain in your existing project, unchanged.
No external deployment, paid service, or new API dependency is included.

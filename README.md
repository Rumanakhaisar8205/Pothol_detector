# RoadSense AI — Road Damage Detection and Draft Reporting

Deployment-ready portfolio revision of Team B6's Pothole Detection Report Generator. It reuses the original custom YOLOv8s model, severity logic, PDF generator, SQLite module and Gradio/Streamlit interfaces. No retraining or invented detection results.

**Original team:** Rumanakhaisar P (ML and detection lead), Karen P (backend logic), Vijeta H (PDF/VLM), Soujanaya T (UI/integration). Preserve credits. Confirm team permission and applicable dataset/model licenses before publishing the checkpoint and example images. The checkpoint metadata indicates Ultralytics AGPL-3.0; check its obligations before distribution. This is a portfolio demo, not a municipal reporting service.

## Architecture
Photo → validation → cached YOLOv8 CPU detection → confidence gate → heuristic priority → optional location lookup → offline description → draft PDF. SQLite complaint history, severity/type/location charts and map. Local mode stores persistent records in outputs/database/complaints.db. Public Streamlit mode stores records in a private temporary SQLite database per browser session; it is not shared or durable across session termination; generated images and PDFs remain temporarily on the server and are opportunistically cleaned after one hour on subsequent requests. Do not upload personal photos or sensitive coordinates. No external API keys required.

## Quick start (Windows PowerShell, Python 3.11 or 3.12)
From this extracted folder:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip check
$env:PUBLIC_DEMO="1"
$env:ENABLE_GEOCODING="0"
$env:VLM_PROVIDER="offline"
$env:OMP_NUM_THREADS="1"
python -m pytest -q
streamlit run app_streamlit.py
```
Visit http://localhost:8501. The legacy Gradio alternative is `python app.py` (http://localhost:7860); its HTTP startup was not verified in this environment. Set PUBLIC_DEMO=0 for persistent private local history (do not use this setting on an anonymous public host). Optional legacy VLM paths are not part of this deployment and are not validated; offline mode is the default.

## Docker
```powershell
docker build -t roadsense:local .
docker run --rm --entrypoint python roadsense:local -m pytest -q tests
docker run --rm -p 7860:7860 roadsense:local
```
Visit http://localhost:7860. Image uses the verified Streamlit interface, Python 3.12, CPU-only PyTorch, pinned direct packages, non-root user, health check and serialized inference. Model checksum is verified during build. Docker is a reproducibility tool, not a hosting service.

## Zero-budget hosting recommendation
**Streamlit Community Cloud** (existing `app_streamlit.py`): free managed hosting with resource limits and sleep/cold-start behavior. Actual hosting remains unverified until you try it. It installs requirements directly, not from Docker. Local measured peak RSS: approximately 534 MiB running the Streamlit AppTest with real model inference; Render Free advertises 512 MB, so do not deploy the current unoptimized Gradio/PyTorch image there. Hugging Face CPU Basic has free compute but new compute-backed Spaces require a paid plan. Do not create a paid service.

1. Verify your team permits publishing the model and samples (or use a permitted private repo). Never upload the original ZIP or .env.
2. Clone your existing repository locally, create a branch named deployment-ready, then copy this package's files into that clone (do not copy runtime outputs). Keep existing git history. If you have permission to commit the model, run `git add -f models/best.pt` (22.5 MB, intentionally ignored by default); add other files explicitly and inspect `git status` / `git diff --cached`. Commit, push the branch and create PR to main.
3. The included GitHub Actions workflow automatically builds Docker and runs tests including real checkpoint inference, PDF generation, Streamlit demo and server health checks. Check the Actions tab. Do not merge a failing PR.
4. Enable branch protection / required check `test` for main if your repo settings permit. Merge only once CI succeeds.
5. Open https://share.streamlit.io, sign in with your GitHub account, create app from the repo, branch main, main file `app_streamlit.py`, Python 3.12. Select a free service only; no secrets required. The repo must contain the checkpoint at `models/best.pt`. Streamlit's GitHub integration auto-updates on merged changes; CI precedes CD through branch protection. The GitHub Actions workflow itself does not call any paid or external deploy endpoint.
6. Test a sample and a new photo, check PDF download, restart behavior, and model error handling. Add the real URL to README only after validation. If this service cannot build or fit memory within an hour, stop and keep a recording/local demo.

## Model limitations
Checkpoint includes four class names; this is not evidence of equal accuracy. Both supplied checkpoints were tested on the original demo images; neither correctly classified the crack examples. The smaller original best.pt is retained. Primary classification now follows the highest confidence instead of a pothole-first rule. Optional human review explicitly separates reported type from raw YOLO output and allows a draft marked REVIEW when no sufficiently confident detection exists. No retraining or accuracy improvement is claimed. Local sample inference predicted potholes on two crack-labelled samples and detected nothing on two other samples. The known positive sample produced two boxes with 85.2% top confidence. Confidence is a model score, not accuracy. Severity is a rule-based estimate, not structural engineering assessment. Coverage is summed bounding-box area relative to the image (capped at 100%, may double-count overlaps), not measured road-surface area. No official complaint is sent.

## Sources for platform feasibility
- https://render.com/pricing
- https://render.com/docs/free
- https://huggingface.co/docs/hub/spaces-overview
- https://docs.streamlit.io/deploy/streamlit-community-cloud
- https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app

See DEPLOYMENT_CHECKS.md for results and the remaining verification steps.

# Validation report — 21 December 2026

## Verified locally
- Original ZIP: custom best.pt 22,520,682 bytes; checkpoint SHA-256 in models/SHA256SUMS. Inspected checkpoint metadata without initially loading pickle; actual inference subsequently loaded the user-supplied checkpoint using Ultralytics 8.4.57.
- Python 3.12 / CPU PyTorch 2.6.0+cpu; installed core libraries and both UI libraries.
- `python -m pip check`: No broken requirements found.
- `python -m compileall -q .`: success.
- `python -m pytest -q --disable-warnings` (public demo, offline description, online geocoding disabled): 38 passed, 1 warning.
- Local Streamlit HTTP health endpoint returned ok. Actual Streamlit AppTest: starts, demo page runs inference, shows YOLO source, enables one PDF download, no exceptions.
- Actual model test: four expected class names; known pothole photo detects 2 boxes with top confidence 0.8520. Sample runs on CPU after warmup ~82–141 ms in the detector-only test; timing depends on CPU, includes preprocessing/postprocessing, and is not a cloud benchmark. Streamlit cold test ~2.96 seconds for inference, ~534 MiB process peak RSS.
- Detector-only model peak ~520 MiB; Render free advertised 512 MB is not a safe fit.
- Actual predictions on 5 demo images: Pothole (pothole sample), Pothole (alligator-labelled sample), Pothole (longitudinal-labelled sample), No Damage detected (transverse-labelled sample), No Damage detected (severe-labelled sample). This is not an accuracy evaluation and illustrates the known model limitations.
- PDF smoke test checks actual PDF bytes; missing/corrupt model or image and unconfirmed damage cannot generate fabricated detections.
- Original ZIP had .env; it was excluded from this delivery, as were .git, training archives, local DB, uploads and outputs. Rotate any credentials ever committed publicly. No secrets were read or sent.

## Not verified / pending
- No Docker executable in this workspace, so Dockerfile build/run and GitHub Actions are configured but not executed here. Run them on your Docker Desktop or GitHub Actions.
- Gradio served HTTP was not verified: initial import failed due to the environment's SOCKS proxy client dependency; attempted isolated startup did not establish a reachable endpoint. Streamlit is the recommended and locally AppTest-tested UI.
- Streamlit Community Cloud account eligibility, dependency install, serving memory, cold start and full public URL still require a real deploy. No cloud resource or GitHub branch was created and no files were pushed.
- Local SQLite history and online VLM/geocoding are not part of public demo testing. Public mode temporarily writes generated images/PDFs; use only non-sensitive photos. Do not treat generated reports as official complaints.
- Team approval and licenses for distributing model/examples require confirmation by owner; no external distribution performed.

## Complaint history restoration
- 41 tests passed (one dependency deprecation warning) after restoration, including true model inference, draft PDFs, Streamlit navigation, SQLite isolation, location grouping and human review. See the patch installation guide for final validation.
- Public Streamlit history is session-private, not a shared database. For durable local history use PUBLIC_DEMO=0. The legacy Gradio UI is unchanged.
- Both model checkpoints were evaluated on the original demo images. Both report class 3 on alligator and longitudinal examples and no boxes for the transverse preset. No replacement weights or retraining are included.
- Prior public demo analyses were never saved; they cannot be recovered automatically. No cloud deployment has been performed.

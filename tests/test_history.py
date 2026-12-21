from database import save_complaint, get_stats, get_all_complaints, location_counts
from pathlib import Path

def test_complaint_storage_and_location_counts(tmp_path):
    db = tmp_path / "complaints.db"
    other = tmp_path / "other.db"
    for i, road in enumerate(("PB Road", "PB Road", "Dharwad Road")):
        assert save_complaint(dict(complaint_id=str(i), timestamp="2026-12-21", road=road, severity="HIGH"), db)
    assert get_stats(db) == {"total": 3, "high": 3, "medium": 0, "low": 0}
    assert location_counts(get_all_complaints(db)) == {"PB Road": 2, "Dharwad Road": 1}
    assert get_stats(other)["total"] == 0

def test_review_preserves_model_predictions(monkeypatch, tmp_path):
    import detector
    from run_pipeline import run_pipeline
    img = tmp_path / "road.jpg"
    img.touch()
    monkeypatch.setattr(detector, "detect", lambda _: {
        "damage_type": "Pothole", "class_id": 3, "confidence": .8,
        "num_detections": 1, "damage_coverage_pct": 6,
        "all_detections": [{"class_name": "Pothole", "confidence": .8}],
        "source": "yolo",
    })
    pdf = tmp_path / "report.pdf"
    pdf.write_bytes(b"%PDF")
    monkeypatch.setattr("pdf_generator.create_pdf", lambda _: str(pdf))
    monkeypatch.setattr("run_pipeline.PUBLIC_DEMO", True)
    db = tmp_path / "review.db"
    result = run_pipeline(str(img), 15.3, 75.1, db_path=db,
                          reviewed_type="Alligator Crack", demo_location="Test road")
    assert result["damage_type"] == "Alligator Crack"
    assert result["model_damage_type"] == "Pothole"
    assert result["all_detections"][0]["class_name"] == "Pothole"
    assert result["confidence"] == 80
    row = get_all_complaints(db)[0]
    assert row["damage_type"] == "Alligator Crack"
    assert "Raw YOLO top prediction: Pothole" in row["vlm_description"]

def test_review_without_confident_detection(monkeypatch, tmp_path):
    import detector
    from run_pipeline import run_pipeline
    img = tmp_path / "road.jpg"
    img.touch()
    monkeypatch.setattr(detector, "detect", lambda _: {
        "damage_type": "No Damage", "class_id": -1, "confidence": 0,
        "num_detections": 0, "damage_coverage_pct": 0,
        "all_detections": [], "source": "yolo",
    })
    monkeypatch.setattr("pdf_generator.create_pdf", lambda _: str(tmp_path / "report.pdf"))
    result = run_pipeline(str(img), db_path=tmp_path / "review.db", reviewed_type="Transverse Crack")
    assert result["severity"] == "REVIEW" and result["priority"] == 0
    assert result["all_detections"] == [] and result["confidence"] == 0
    assert get_stats(tmp_path / "review.db")["total"] == 1

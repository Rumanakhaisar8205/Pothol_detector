from pathlib import Path
import hashlib
import pytest
import detector
from PIL import Image
from run_pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]

def test_checkpoint_integrity():
    expected = (ROOT / 'models/SHA256SUMS').read_text().split()[0]
    assert hashlib.sha256((ROOT / 'models/best.pt').read_bytes()).hexdigest() == expected

def test_actual_model_and_pdf(monkeypatch):
    monkeypatch.setattr('run_pipeline.PUBLIC_DEMO', True)
    path = str(ROOT / 'demo_images/demo_01_pothole.jpg')
    r = detector.detect(path)
    assert not r['error'], r
    assert r['source'] == 'yolo'
    assert r['damage_type'] == 'Pothole' and r['num_detections'] > 0
    assert r['confidence'] >= 0.20
    assert detector.load_model() is detector.load_model()
    report = run_pipeline(path)
    assert 'error' not in report, report
    assert report['status'] == 'DRAFT — NOT SUBMITTED'
    assert Path(report['pdf_path']).read_bytes().startswith(b'%PDF')
    assert report['source'] == 'yolo'

def test_corrupt_image(tmp_path):
    p = tmp_path / 'bad.jpg'
    p.write_text('not an image')
    assert detector.detect(str(p))['error']

def test_unconfirmed_image_no_report(monkeypatch, tmp_path):
    p = tmp_path / 'road.jpg'
    Image.new('RGB', (64,64)).save(p)
    monkeypatch.setattr(detector, 'detect', lambda _: {'error':'', 'num_detections':0,'confidence':0})
    assert 'error' in run_pipeline(str(p))

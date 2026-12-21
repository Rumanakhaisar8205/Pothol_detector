from pathlib import Path
from database import get_stats, get_all_complaints

def test_streamlit_demo(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("PUBLIC_DEMO","1")
    monkeypatch.setenv("ENABLE_GEOCODING","0")
    monkeypatch.setattr("run_pipeline.PUBLIC_DEMO", True)
    path = str(Path(__file__).resolve().parents[1] / "app_streamlit.py")
    app = AppTest.from_file(path, default_timeout=90).run()
    assert not app.exception
    assert all(any(b.key == key for b in app.button) for key in ("nav_map", "nav_history"))
    app.button(key="nav_demo").click().run()
    app.button(key="run_demo").click().run()
    assert not app.exception
    assert len(app.get("download_button")) == 1
    assert any("Source: yolo" in c.value for c in app.caption)
    db = Path(app.session_state["complaint_db_dir"].name) / "complaints.db"
    assert get_stats(db)["total"] == 1
    assert get_all_complaints(db)[0]["road"] == "PB Road, Hubballi"
    app.selectbox(key="demo_choice").set_value("🕸️ Alligator Crack — Dharwad Road").run()
    app.selectbox(key="demo_review").set_value("Alligator Crack").run()
    app.button(key="run_demo").click().run()
    assert not app.exception and get_stats(db)["total"] == 2
    app.selectbox(key="demo_choice").set_value("↕️ Transverse Crack — Keshwapur").run()
    app.selectbox(key="demo_review").set_value("Transverse Crack").run()
    app.button(key="run_demo").click().run()
    assert not app.exception and get_stats(db)["total"] == 3
    assert {r["damage_type"] for r in get_all_complaints(db)} == {"Pothole", "Alligator Crack", "Transverse Crack"}
    app.button(key="nav_history").click().run()
    assert not app.exception
    assert len(app.dataframe) == 1
    app.button(key="nav_map").click().run()
    assert not app.exception
    other = AppTest.from_file(path, default_timeout=90).run()
    other_db = Path(other.session_state["complaint_db_dir"].name) / "complaints.db"
    assert other_db != db and get_stats(other_db)["total"] == 0

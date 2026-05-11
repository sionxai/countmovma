import pytest

import web.app as web_app


def make_payload(**output_overrides):
    output = {
        "path": "out/test.mp4",
        "format": "h264",
        "width": 320,
        "height": 240,
        "fps": 30,
        "duration": 1.0,
        "bg_color": "#000000",
    }
    output.update(output_overrides)
    return {
        "output": output,
        "value": {
            "keyframes": [
                {"t": 0.0, "v": 0, "ease": "linear"},
                {"t": 1.0, "v": 100, "ease": "linear"},
            ],
        },
    }


@pytest.fixture(autouse=True)
def clear_jobs():
    with web_app._jobs_lock:
        web_app._jobs.clear()
    yield
    with web_app._jobs_lock:
        web_app._jobs.clear()


@pytest.fixture
def client():
    web_app.app.config["TESTING"] = True
    return web_app.app.test_client()


def run_render_immediately(job_id, config):
    web_app._run_render(job_id, config)


def instant_render(config, progress_callback=None):
    if progress_callback is not None:
        progress_callback(1, 1, 0.0)
    return config.output.path


def test_render_rejects_too_large_width(client, monkeypatch):
    monkeypatch.setattr(web_app, "MAX_WIDTH", 100)
    monkeypatch.setattr(web_app, "MAX_HEIGHT", 100)

    response = client.post("/api/render", json=make_payload(width=101, height=100))

    assert response.status_code == 400
    assert response.get_json()["error"] == "최대 해상도 초과: 101x100 > 100x100"


def test_render_rejects_too_long_duration(client, monkeypatch):
    monkeypatch.setattr(web_app, "MAX_DURATION", 0.5)

    response = client.post("/api/render", json=make_payload(duration=1.0))

    assert response.status_code == 400
    assert response.get_json()["error"] == "최대 렌더 시간 초과: 1s > 0.5s"


def test_render_accepts_valid_request_and_returns_job_id(client, monkeypatch):
    monkeypatch.setattr(web_app, "countmov_render", instant_render)
    monkeypatch.setattr(web_app, "_start_render_thread", run_render_immediately)

    response = client.post("/api/render", json=make_payload())

    assert response.status_code == 200
    job_id = response.get_json()["job_id"]
    assert job_id
    with web_app._jobs_lock:
        assert web_app._jobs[job_id]["status"] == "done"


def test_render_rejects_when_concurrent_job_limit_is_reached(client, monkeypatch):
    monkeypatch.setattr(web_app, "MAX_CONCURRENT_JOBS", 1)
    with web_app._jobs_lock:
        web_app._jobs["busy"] = {"status": "rendering", "created_at": 1}

    response = client.post("/api/render", json=make_payload())

    assert response.status_code == 429
    assert response.get_json()["error"] == "동시 렌더링 작업 한도 초과: 최대 1개"


def test_render_trims_oldest_finished_jobs_to_history_limit(client, monkeypatch):
    monkeypatch.setattr(web_app, "MAX_JOB_HISTORY", 3)
    monkeypatch.setattr(web_app, "countmov_render", instant_render)
    monkeypatch.setattr(web_app, "_start_render_thread", run_render_immediately)
    with web_app._jobs_lock:
        for index in range(3):
            web_app._jobs[f"old-{index}"] = {
                "status": "done",
                "created_at": index,
                "updated_at": index,
            }

    response = client.post("/api/render", json=make_payload())

    assert response.status_code == 200
    job_id = response.get_json()["job_id"]
    with web_app._jobs_lock:
        assert len(web_app._jobs) == 3
        assert "old-0" not in web_app._jobs
        assert job_id in web_app._jobs

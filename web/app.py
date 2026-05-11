"""
app.py — countmov 웹 UI Flask 서버
"""
from __future__ import annotations
import os
import sys
import json
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory

# 프로젝트 루트를 path에 추가
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from countmov.config import CountmovConfig
from countmov.core import render as countmov_render
from countmov.easing import EASING_FUNCTIONS

MAX_WIDTH = int(os.environ.get("COUNTMOV_MAX_WIDTH", "3840"))
MAX_HEIGHT = int(os.environ.get("COUNTMOV_MAX_HEIGHT", "2160"))
MAX_DURATION = float(os.environ.get("COUNTMOV_MAX_DURATION", "60"))
MAX_CONCURRENT_JOBS = int(os.environ.get("COUNTMOV_MAX_CONCURRENT_JOBS", "2"))
MAX_JOB_HISTORY = int(os.environ.get("COUNTMOV_MAX_JOB_HISTORY", "50"))

app = Flask(__name__, template_folder="templates", static_folder="static")

# 렌더링 작업 상태 저장
_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()
_ACTIVE_JOB_STATUSES = {"queued", "rendering"}
_TERMINAL_JOB_STATUSES = {"done", "error"}

OUT_DIR = ROOT / "out"
OUT_DIR.mkdir(exist_ok=True)


# ─────────────────────────────────────────────
# 페이지
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ─────────────────────────────────────────────
# API
# ─────────────────────────────────────────────

@app.route("/api/easings")
def api_easings():
    """사용 가능한 이징 목록 반환"""
    return jsonify(list(EASING_FUNCTIONS.keys()))


@app.route("/api/presets")
def api_presets():
    """내장 프리셋 목록 반환"""
    preset_dir = ROOT / "countmov" / "presets"
    presets = []
    for f in sorted(preset_dir.glob("*.json")):
        with open(f, encoding="utf-8") as fp:
            data = json.load(fp)
        presets.append({
            "name": f.stem,
            "label": f.stem.replace("_", " ").title(),
            "config": data,
        })
    return jsonify(presets)


@app.route("/api/preview", methods=["POST"])
def api_preview():
    """
    설정을 받아 타임라인 데이터(시간별 값)를 반환한다.
    실제 렌더링 없이 그래프 미리보기용.
    """
    data = request.get_json()
    try:
        config = CountmovConfig.from_dict(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    from countmov.timeline import Timeline
    timeline = Timeline(config.value, config.output.duration)

    fps = min(config.output.fps, 60)  # 미리보기는 최대 60fps
    total = int(config.output.duration * fps)
    points = []
    for i in range(total + 1):
        t = i / fps
        v = timeline.value_at(t)
        text = timeline.format_value(v)
        points.append({"t": round(t, 4), "v": round(v, 4), "text": text})

    return jsonify({
        "points": points,
        "duration": config.output.duration,
        "keyframes": [
            {"t": kf.t, "v": kf.v, "ease": kf.ease, "pause": kf.pause}
            for kf in config.value.keyframes
        ],
    })


@app.route("/api/render", methods=["POST"])
def api_render():
    """비동기 렌더링 시작. job_id 반환."""
    data = request.get_json()
    try:
        config = CountmovConfig.from_dict(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    limit_error = _validate_render_limits(config)
    if limit_error is not None:
        return jsonify({"error": limit_error}), 400

    job_id = str(uuid.uuid4())[:8]
    out_filename = f"countmov_{job_id}.{_ext(config.output.format)}"
    config.output.path = str(OUT_DIR / out_filename)

    with _jobs_lock:
        if _active_job_count_locked() >= MAX_CONCURRENT_JOBS:
            return jsonify({
                "error": f"동시 렌더링 작업 한도 초과: 최대 {MAX_CONCURRENT_JOBS}개"
            }), 429

        _jobs[job_id] = {
            "status": "queued",
            "progress": 0,
            "total": int(config.output.duration * config.output.fps),
            "elapsed": 0,
            "output": None,
            "error": None,
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        _trim_job_history_locked()

    _start_render_thread(job_id, config)

    return jsonify({"job_id": job_id})


@app.route("/api/render/<job_id>/status")
def api_render_status(job_id: str):
    """렌더링 진행 상태 반환"""
    with _jobs_lock:
        job = _jobs.get(job_id)
    if job is None:
        return jsonify({"error": "작업을 찾을 수 없습니다."}), 404
    return jsonify(job)


@app.route("/api/render/<job_id>/download")
def api_render_download(job_id: str):
    """렌더링 완료된 파일 다운로드"""
    with _jobs_lock:
        job = _jobs.get(job_id)
    if job is None or job["status"] != "done":
        return jsonify({"error": "파일이 준비되지 않았습니다."}), 404
    return send_file(job["output"], as_attachment=True)


# ─────────────────────────────────────────────
# 내부 함수
# ─────────────────────────────────────────────

def _ext(fmt: str) -> str:
    return {"prores4444": "mov", "h264": "mp4", "png_sequence": "zip"}.get(fmt, "mov")


def _validate_render_limits(config: CountmovConfig) -> str | None:
    output = config.output
    if output.width > MAX_WIDTH or output.height > MAX_HEIGHT:
        return (
            f"최대 해상도 초과: "
            f"{output.width}x{output.height} > {MAX_WIDTH}x{MAX_HEIGHT}"
        )
    if output.duration > MAX_DURATION:
        return f"최대 렌더 시간 초과: {output.duration:g}s > {MAX_DURATION:g}s"
    return None


def _active_job_count_locked() -> int:
    return sum(
        1 for job in _jobs.values()
        if job.get("status") in _ACTIVE_JOB_STATUSES
    )


def _trim_job_history_locked() -> None:
    while len(_jobs) > MAX_JOB_HISTORY:
        terminal_jobs = [
            (job.get("created_at", job.get("updated_at", order)), order, job_id)
            for order, (job_id, job) in enumerate(_jobs.items())
            if job.get("status") in _TERMINAL_JOB_STATUSES
        ]
        if not terminal_jobs:
            return

        _, _, oldest_job_id = min(terminal_jobs)
        del _jobs[oldest_job_id]


def _start_render_thread(job_id: str, config: CountmovConfig) -> None:
    thread = threading.Thread(target=_run_render, args=(job_id, config), daemon=True)
    thread.start()


def _run_render(job_id: str, config: CountmovConfig) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is None:
            return
        job["status"] = "rendering"
        job["updated_at"] = time.time()

    def progress(current, total, elapsed):
        with _jobs_lock:
            job = _jobs.get(job_id)
            if job is None:
                return
            job["progress"] = current
            job["elapsed"] = round(elapsed, 1)
            job["updated_at"] = time.time()

    try:
        output_path = countmov_render(config, progress_callback=progress)
        with _jobs_lock:
            job = _jobs.get(job_id)
            if job is None:
                return
            job["status"] = "done"
            job["progress"] = job["total"]
            job["output"] = output_path
            job["updated_at"] = time.time()
    except Exception as e:
        with _jobs_lock:
            job = _jobs.get(job_id)
            if job is None:
                return
            job["status"] = "error"
            job["error"] = str(e)
            job["updated_at"] = time.time()


if __name__ == "__main__":
    host = os.environ.get("COUNTMOV_HOST", "127.0.0.1")
    port = int(os.environ.get("COUNTMOV_PORT", "7860"))
    print(f"countmov UI 서버 시작: http://{host}:{port}")
    app.run(host=host, port=port, debug=False)

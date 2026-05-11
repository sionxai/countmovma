import zipfile

import pytest

from countmov.config import OutputConfig
from countmov.encoder import _build_ffmpeg_cmd, _zip_png_sequence


def test_build_ffmpeg_cmd_prores4444(tmp_path):
    output_path = tmp_path / "out.mov"
    cfg = OutputConfig(
        path=str(output_path),
        format="prores4444",
        width=320,
        height=240,
        fps=30,
    )

    cmd = _build_ffmpeg_cmd(cfg)

    assert cmd[:14] == [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", "320x240",
        "-pix_fmt", "rgba",
        "-r", "30",
        "-i", "pipe:0",
    ]
    assert cmd[-11:] == [
        "-vcodec", "prores_ks",
        "-profile:v", "4444",
        "-pix_fmt", "yuva444p10le",
        "-vendor", "apl0",
        "-bits_per_mb", "8000",
        str(output_path),
    ]


def test_build_ffmpeg_cmd_h264(tmp_path):
    output_path = tmp_path / "out.mp4"
    cfg = OutputConfig(
        path=str(output_path),
        format="h264",
        width=1280,
        height=720,
        fps=24,
    )

    cmd = _build_ffmpeg_cmd(cfg)

    assert "-s" in cmd
    assert cmd[cmd.index("-s") + 1] == "1280x720"
    assert "-r" in cmd
    assert cmd[cmd.index("-r") + 1] == "24"
    assert cmd[-9:] == [
        "-vcodec", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "fast",
        str(output_path),
    ]


def test_build_ffmpeg_cmd_png_sequence_uses_frame_pattern_in_temp_dir(tmp_path):
    frame_dir = tmp_path / "frames"
    cfg = OutputConfig(
        path=str(tmp_path / "out.mov"),
        format="png_sequence",
        width=640,
        height=360,
        fps=60,
    )

    cmd = _build_ffmpeg_cmd(cfg, png_sequence_dir=str(frame_dir))

    assert cfg.path == str(tmp_path / "out.zip")
    assert cmd[-7:] == [
        "-vcodec", "png",
        "-pix_fmt", "rgba",
        "-start_number", "1",
        str(frame_dir / "frame_%04d.png"),
    ]


def test_zip_png_sequence_writes_sorted_frames_with_normalized_names(tmp_path):
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "frame_0002.png").write_bytes(b"second")
    (src_dir / "frame_0001.png").write_bytes(b"first")
    (src_dir / "notes.txt").write_text("ignored", encoding="utf-8")

    zip_path = _zip_png_sequence(str(src_dir), str(tmp_path / "out"))

    assert zip_path == str(tmp_path / "out.zip")
    with zipfile.ZipFile(zip_path) as zf:
        assert zf.namelist() == ["frame_0001.png", "frame_0002.png"]
        assert zf.read("frame_0001.png") == b"first"
        assert zf.read("frame_0002.png") == b"second"


def test_zip_png_sequence_rejects_empty_directory(tmp_path):
    src_dir = tmp_path / "src"
    src_dir.mkdir()

    with pytest.raises(RuntimeError, match="PNG"):
        _zip_png_sequence(str(src_dir), str(tmp_path / "out.zip"))

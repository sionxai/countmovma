"""
cli.py — countmov 커맨드라인 인터페이스
사용법: countmov render config.json
"""
from __future__ import annotations
import sys
import os
import json
import argparse
import time


def cmd_render(args) -> None:
    from .config import CountmovConfig
    from .core import render

    config_path = args.config
    if not os.path.exists(config_path):
        print(f"[오류] 설정 파일을 찾을 수 없습니다: {config_path}", file=sys.stderr)
        sys.exit(1)

    try:
        config = CountmovConfig.from_json(config_path)
    except Exception as e:
        print(f"[오류] 설정 파일 파싱 실패:\n{e}", file=sys.stderr)
        sys.exit(1)

    total_frames = int(config.output.duration * config.output.fps)
    print(f"렌더링 시작: {config.output.path}")
    print(f"  해상도: {config.output.width}x{config.output.height} @ {config.output.fps}fps")
    print(f"  길이: {config.output.duration}초 ({total_frames}프레임)")
    print(f"  포맷: {config.output.format}")

    last_print = [0.0]

    def progress(current, total, elapsed):
        now = time.time()
        if now - last_print[0] >= 0.5 or current == total:
            pct = current / total * 100
            fps_rate = current / elapsed if elapsed > 0 else 0
            eta = (total - current) / fps_rate if fps_rate > 0 else 0
            bar_len = 30
            filled = int(bar_len * current / total)
            bar = "█" * filled + "░" * (bar_len - filled)
            print(f"\r  [{bar}] {pct:5.1f}% | {current}/{total}f | {fps_rate:.0f}fps | ETA {eta:.1f}s  ",
                  end="", flush=True)
            last_print[0] = now

    start = time.time()
    output_path = render(config, progress_callback=progress)
    elapsed = time.time() - start
    print(f"\n완료! → {output_path}  ({elapsed:.1f}초)")


def cmd_list_presets(args) -> None:
    import glob
    preset_dir = os.path.join(os.path.dirname(__file__), "presets")
    presets = glob.glob(os.path.join(preset_dir, "*.json"))
    if not presets:
        print("프리셋이 없습니다.")
        return
    print("사용 가능한 프리셋:")
    for p in sorted(presets):
        name = os.path.splitext(os.path.basename(p))[0]
        print(f"  {name}")


def cmd_init(args) -> None:
    """기본 config.json 생성"""
    template = {
        "output": {
            "path": "out/output.mov",
            "format": "prores4444",
            "width": 1920,
            "height": 1080,
            "fps": 60,
            "duration": 4.0
        },
        "value": {
            "keyframes": [
                {"t": 0.0, "v": 0,    "ease": "out_expo"},
                {"t": 3.0, "v": 10000, "ease": "linear"},
                {"t": 4.0, "v": 10000, "ease": "linear"}
            ],
            "jitter": {"amount": 0, "freq": 30},
            "format": {"thousands": ",", "prefix": "", "suffix": ""}
        },
        "style": {
            "font": "fonts/Inter-Bold.ttf",
            "size": 200,
            "color": "#FFFFFF",
            "align": "center",
            "position": [0.5, 0.5],
            "position_mode": "ratio"
        },
        "effects": {
            "glow":  {"enabled": False, "radius": 12, "intensity": 0.6},
            "shake": {"enabled": False, "amount": 0,  "freq": 10},
            "blur":  {"enabled": False, "radius": 0}
        }
    }
    out_path = args.output if args.output else "config.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(template, f, indent=2, ensure_ascii=False)
    print(f"설정 파일 생성: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="countmov",
        description="숫자 카운팅 애니메이션 영상 생성 도구",
    )
    sub = parser.add_subparsers(dest="command")

    # render
    p_render = sub.add_parser("render", help="config.json으로 영상 렌더링")
    p_render.add_argument("config", help="설정 파일 경로 (.json)")
    p_render.set_defaults(func=cmd_render)

    # presets
    p_presets = sub.add_parser("presets", help="내장 프리셋 목록 보기")
    p_presets.set_defaults(func=cmd_list_presets)

    # init
    p_init = sub.add_parser("init", help="기본 config.json 생성")
    p_init.add_argument("-o", "--output", help="출력 파일명 (기본: config.json)")
    p_init.set_defaults(func=cmd_init)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    main()

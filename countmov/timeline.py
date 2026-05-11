"""
timeline.py — 시간 t(초)에서의 숫자 값을 계산하는 핵심 엔진
"""
from __future__ import annotations
import math
import random
from .config import ValueConfig, Keyframe
from .easing import get_easing


class Timeline:
    """
    keyframes 배열을 받아 임의의 시간 t에서의 숫자 값을 반환한다.
    pause 구간, jitter(떨림), 이징을 모두 처리한다.
    """

    def __init__(self, config: ValueConfig, total_duration: float):
        self.config = config
        self.total_duration = total_duration
        self._rng = random.Random(42)  # 재현 가능한 jitter
        self._jitter_cache: dict[int, float] = {}

        # pause를 반영한 실제 타임라인 구간 계산
        self._segments = self._build_segments()

    def _build_segments(self) -> list[dict]:
        """
        각 keyframe 사이의 구간 정보를 계산한다.
        pause가 있으면 해당 값에 도달한 뒤 다음 tween 전에 유지 구간을 추가한다.
        """
        kfs = self.config.keyframes
        segments = []
        cursor = 0.0

        for i in range(len(kfs) - 1):
            a = kfs[i]
            b = kfs[i + 1]

            if a.pause > 0:
                segments.append({
                    "type": "pause",
                    "t_start": cursor,
                    "t_end": cursor + a.pause,
                    "v": a.v,
                })
                cursor += a.pause

            seg_start = cursor
            seg_end = cursor + (b.t - a.t)
            segments.append({
                "type": "tween",
                "t_start": seg_start,
                "t_end": seg_end,
                "v_start": a.v,
                "v_end": b.v,
                "ease": a.ease,
            })
            cursor = seg_end

        last = kfs[-1]
        if last.pause > 0:
            segments.append({
                "type": "pause",
                "t_start": cursor,
                "t_end": cursor + last.pause,
                "v": last.v,
            })

        return segments

    def value_at(self, t: float) -> float:
        """시간 t(초)에서의 숫자 값 반환 (jitter 포함)"""
        raw = self._raw_value_at(t)
        jitter = self._jitter_at(t)
        return raw + jitter

    def _raw_value_at(self, t: float) -> float:
        """jitter 없는 순수 보간 값"""
        if not self._segments:
            return self.config.keyframes[0].v if self.config.keyframes else 0.0

        # 범위 밖 처리
        if t <= self._segments[0]["t_start"]:
            return self.config.keyframes[0].v
        if t >= self._segments[-1]["t_end"]:
            return self.config.keyframes[-1].v

        for seg in self._segments:
            if seg["t_start"] <= t <= seg["t_end"]:
                if seg["type"] == "pause":
                    return seg["v"]

                duration = seg["t_end"] - seg["t_start"]
                if duration <= 0:
                    return seg["v_end"]

                local_t = (t - seg["t_start"]) / duration
                local_t = max(0.0, min(1.0, local_t))

                ease_fn = get_easing(seg["ease"])
                progress = ease_fn(local_t)

                return seg["v_start"] + (seg["v_end"] - seg["v_start"]) * progress

        return self.config.keyframes[-1].v

    def _jitter_at(self, t: float) -> float:
        """jitter 설정에 따른 떨림 값 반환"""
        jitter = self.config.jitter
        if jitter.amount <= 0:
            return 0.0

        # 주파수에 따라 프레임 단위로 캐시
        frame_idx = int(t * jitter.freq)
        if frame_idx not in self._jitter_cache:
            self._jitter_cache[frame_idx] = (
                self._rng.uniform(-jitter.amount, jitter.amount)
            )
        return self._jitter_cache[frame_idx]

    def format_value(self, v: float) -> str:
        """숫자를 설정에 따라 포맷팅 (천단위 콤마, 접두/접미사, 소수점)"""
        fmt = self.config.format
        decimals = fmt.decimals

        if decimals > 0:
            formatted = f"{v:,.{decimals}f}"
        else:
            formatted = f"{int(round(v)):,}"

        if fmt.thousands != ",":
            formatted = formatted.replace(",", fmt.thousands)

        return f"{fmt.prefix}{formatted}{fmt.suffix}"

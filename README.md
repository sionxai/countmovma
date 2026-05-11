# countmov

**숫자 카운팅 애니메이션 영상 생성 도구**

숫자가 올라가고, 내려가고, 멈추고, 빠르게 치솟고, 느리게 감속하는 — 모든 움직임을 JSON 설정 하나로 제어하여 **알파 채널 포함 영상(.mov/.mp4)**으로 출력합니다.

---

## 빠른 시작

### 1. 의존성 설치

```bash
pip install flask pydantic pillow numpy
```

FFmpeg도 필요합니다:
- **macOS**: `brew install ffmpeg`
- **Ubuntu**: `sudo apt install ffmpeg`
- **Windows**: [ffmpeg.org](https://ffmpeg.org/download.html) 에서 다운로드 후 PATH 추가

### 2. 웹 UI 실행

```bash
# macOS / Linux
./start.sh

# Windows
start.bat
```

브라우저에서 **http://localhost:7860** 열기

기본 웹 서버는 보안을 위해 `127.0.0.1`에만 바인딩됩니다. 같은 LAN의 다른 기기에서 접속해야 할 때만 명시적으로 열어주세요.

```bash
COUNTMOV_HOST=0.0.0.0 ./start.sh
```

### 3. CLI 사용

```bash
# 기본 config.json 생성
python -m countmov.cli init

# 영상 렌더링
python -m countmov.cli render config.json

# 내장 프리셋 목록
python -m countmov.cli presets
```

---

## 환경변수

| 변수 | 기본값 | 설명 |
|---|---:|---|
| `COUNTMOV_HOST` | `127.0.0.1` | 웹 서버 바인딩 주소. LAN 노출이 필요할 때만 `0.0.0.0` 사용 |
| `COUNTMOV_PORT` | `7860` | 웹 서버 포트 |
| `COUNTMOV_MAX_WIDTH` | `3840` | 웹 렌더 요청의 최대 너비 |
| `COUNTMOV_MAX_HEIGHT` | `2160` | 웹 렌더 요청의 최대 높이 |
| `COUNTMOV_MAX_DURATION` | `60` | 웹 렌더 요청의 최대 길이(초) |
| `COUNTMOV_MAX_CONCURRENT_JOBS` | `2` | 동시에 실행 가능한 웹 렌더 작업 수 |
| `COUNTMOV_MAX_JOB_HISTORY` | `50` | 완료/실패 작업 기록 보관 한도 |

예시:

```bash
COUNTMOV_MAX_DURATION=120 COUNTMOV_MAX_CONCURRENT_JOBS=1 ./start.sh
```

---

## 개발 / 테스트

```bash
# 개발 의존성 설치
pip install -e ".[dev]"

# 테스트 실행
pytest -v
```

---

## 웹 UI 기능

| 기능 | 설명 |
|---|---|
| **프리셋** | Count Up, Stock, HUD % 등 즉시 로드 |
| **키프레임 편집기** | 시간·값·멈춤·이징을 직접 편집 |
| **타임라인 차트** | 숫자 움직임을 그래프로 실시간 확인 |
| **숫자 미리보기** | 슬라이더로 임의 시점의 숫자 확인 + 재생 |
| **포맷 설정** | 천단위 콤마, $접두사, %접미사, 소수점 |
| **스타일** | 폰트 크기, 색상, 위치 |
| **이펙트** | 글로우, 쉐이크, 블러 |
| **렌더링** | ProRes 4444 / H.264 / PNG 시퀀스 선택 후 다운로드 |

---

## JSON 설정 구조

```json
{
  "output": {
    "path": "out/output.mov",
    "format": "prores4444",
    "width": 1920,
    "height": 1080,
    "fps": 60,
    "duration": 4.0,
    "bg_color": null
  },
  "value": {
    "keyframes": [
      { "t": 0.0, "v": 0,    "ease": "out_expo" },
      { "t": 1.5, "v": 5000, "ease": "linear", "pause": 0.3 },
      { "t": 1.8, "v": 2000, "ease": "in_quad" },
      { "t": 4.0, "v": 9999, "ease": "out_cubic" }
    ],
    "jitter": { "amount": 5, "freq": 20 },
    "format": { "thousands": ",", "prefix": "$", "suffix": "" }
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
    "glow":  { "enabled": true,  "radius": 12, "intensity": 0.6 },
    "shake": { "enabled": false, "amount": 0,  "freq": 10 },
    "blur":  { "enabled": false, "radius": 0 }
  }
}
```

### 키프레임 설명

| 필드 | 설명 |
|---|---|
| `t` | 시간(초) |
| `v` | 이 시점의 숫자 값 |
| `ease` | 다음 키프레임까지의 이징 방식 |
| `pause` | 이 값에 도달 후 멈추는 시간(초) |

### 사용 가능한 이징

`linear`, `in_quad`, `out_quad`, `in_out_quad`, `in_cubic`, `out_cubic`, `in_out_cubic`, `in_expo`, `out_expo`, `in_out_expo`, `in_elastic`, `out_elastic`, `in_bounce`, `out_bounce`

---

## 배치 렌더링

```bash
for f in configs/*.json; do
  python -m countmov.cli render "$f"
done
```

---

## 프로젝트 구조

```
countmov/
├─ countmov/
│   ├─ __init__.py
│   ├─ cli.py          # CLI 진입점
│   ├─ config.py       # Pydantic 설정 모델
│   ├─ timeline.py     # 숫자 보간 엔진
│   ├─ easing.py       # 이징 함수 14종
│   ├─ renderer.py     # Pillow 프레임 렌더러
│   ├─ encoder.py      # FFmpeg 파이프 인코더
│   ├─ core.py         # 렌더링 파이프라인
│   └─ presets/        # 내장 프리셋 JSON
├─ web/
│   ├─ app.py          # Flask 웹 서버
│   └─ templates/
│       └─ index.html  # 웹 UI
├─ fonts/              # 폰트 파일 위치
├─ out/                # 출력 영상 저장
├─ start.sh            # macOS/Linux 실행
├─ start.bat           # Windows 실행
└─ README.md
```

---

## 폰트 추가

`fonts/` 폴더에 `.ttf` 파일을 넣고 설정에서 경로를 지정하세요.

```json
"style": { "font": "fonts/NanumGothicBold.ttf" }
```

---

## 출력 포맷

| 포맷 | 특징 | 용도 |
|---|---|---|
| `prores4444` | 알파 채널 포함, 무손실에 가까움 | 프리미어/다빈치 합성 |
| `h264` | 작은 파일 크기 | 미리보기, 소셜 미디어 |
| `png_sequence` | 프레임별 PNG | AE 임포트, 최고 품질 |

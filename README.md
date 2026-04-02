# Discord Trade Stream Tracker MVP

This project is a local-first Python MVP that watches a fixed Discord stream region on your screen, OCRs a few configured regions of interest, infers likely trade entry and exit events, and saves artifacts so you can review why it fired.

It is an alerting tool, not an auto-trading system.

## What it does

- Captures a fixed region of the screen with `mss`
- Crops configured ROIs like `symbol`, `position`, `pnl`, and `popup`
- Preprocesses each ROI for OCR
- Runs OCR through a swappable backend interface
- Parses position text into `LONG`, `SHORT`, `FLAT`, or `UNKNOWN`
- Uses persistence and cooldown logic to reduce duplicate alerts
- Emits console alerts and optional webhook alerts
- Saves frame snapshots, ROI crops, preprocessed ROI images, and observation JSON on each alert

## Prerequisites

- Python 3.11+
- Discord desktop app open with the stream visible in a stable location
- A configured screen region and ROIs that match your layout

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The requirements use `opencv-python-headless` so `cv2` works cleanly in headless or containerized environments too.

## Configuration

Start from `configs/example_streamer.yaml`.

### Set capture region

Update:

- `capture.region.x`
- `capture.region.y`
- `capture.region.width`
- `capture.region.height`

These are coordinates relative to the configured monitor.

### Set ROIs

Each ROI coordinate is relative to the capture region, not the full desktop.

The main ROIs are:

- `symbol`
- `position`
- `pnl`
- `popup`

Each ROI can point to a preprocessing profile with `preprocess_profile`.

## Commands

### Inspect mode

Capture one frame, draw ROI boxes, and save an annotated image:

```bash
python -m app.main inspect --config configs/example_streamer.yaml
```

Output goes under `artifacts/inspect/inspect.png`.

### Test OCR mode

Run OCR against a live capture:

```bash
python -m app.main test-ocr --config configs/example_streamer.yaml
```

Or test OCR against a saved image:

```bash
python -m app.main test-ocr --config configs/example_streamer.yaml --image sample.png
```

### Live monitoring

```bash
python -m app.main run --config configs/example_streamer.yaml
```

The app logs each frame, the OCR output, parsed state, and alert decisions.

## Alert payloads

Each alert includes:

- timestamp
- event type
- symbol
- inferred side and quantity if available
- confidence
- screenshot path

## Artifact layout

On each emitted alert, the app creates a timestamped folder under `artifacts/` with:

- full captured frame
- ROI crops
- preprocessed ROI images
- `observation.json`

## OCR tips

- Start with `inspect` and make sure ROI boxes line up with the visible trading UI.
- If OCR is unstable, create a stronger preprocessing profile with more contrast or a different threshold.
- Keep Discord zoom, theme, and stream size fixed while calibrating.
- Test saved screenshots with `test-ocr --image ...` before running live.

## Known limitations

- Fixed-layout only
- Single streamer only
- OCR quality depends heavily on ROI placement and text clarity
- No audio transcription in v1
- No direct window-handle capture; the MVP uses fixed screen-region capture
- EasyOCR is the default backend for lower setup friction; PaddleOCR is not wired into `requirements.txt` by default
- The project uses `opencv-python-headless`, which is API-compatible for this MVP but avoids GUI-linked OpenCV install issues in some environments

## Optional extensions

- Add PaddleOCR and select it in config
- Add an audio/transcription module alongside the OCR pipeline
- Add more parser heuristics for streamer-specific UI text

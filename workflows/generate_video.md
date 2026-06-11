# Workflow: Generate Promotional Video from Building Spec

## Objective
Accept a JSON building specification, produce a vertical (9:16) MP4 promotional video with two scenes: construction phase and finished exterior. Ready for Instagram Reels / TikTok upload.

## Required Inputs
- Building spec JSON (v1 flat or v2 nested format — see `examples/`)
- `ANTHROPIC_API_KEY` set in `.env`
- `FAL_KEY` set in `.env`
- `VIDEO_MODEL` set in `.env` (default: `fal-ai/minimax-video-01-live`)

## Steps

1. **Normalize input** (`tools/normalize_input.py`)
   - Detects v1 (flat) vs v2 (nested) format automatically
   - Outputs unified `BuildingSpec` model
   - Required fields: `name`, `city`, `num_floors`

2. **Generate scene prompts** (`tools/generate_prompts.py`)
   - Calls Claude (`claude-sonnet-4-6`)
   - Returns 2 prompts: construction scene, finished exterior
   - Prompts are pre-optimized for fal.ai (camera movement, lighting, materials)
   - ~$0.01 per call

3. **Generate video clips** (`tools/generate_clip.py`)
   - Calls fal.ai with each prompt
   - Model: controlled by `VIDEO_MODEL` env var
   - Duration: 4, 6, or 8 seconds (requested duration snaps to nearest supported)
   - Aspect ratio: 9:16 vertical native
   - Downloads clip to `.tmp/clips/{job_id}_clip_{n}.mp4`
   - Typical wait: 60-180 seconds per clip

4. **Compose final video** (`tools/compose_video.py`)
   - Uses FFmpeg (bundled via `imageio-ffmpeg` — no system install required)
   - Scales/pads each clip to 1080×1920 (9:16)
   - Applies 0.5s crossfade transition between clips
   - Outputs to `.tmp/output/{job_id}.mp4`

## Outputs
- Final MP4 at `.tmp/output/{job_id}.mp4`
- Downloadable via `GET /jobs/{job_id}/download`
- Suitable for direct upload to Instagram Reels or TikTok (1080×1920, H.264, AAC)

## API Usage

```bash
# Submit job
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d @examples/sample_building_4_andes_macul.json

# Poll status
curl http://localhost:8000/jobs/{job_id}

# Download when status == "done"
curl -O http://localhost:8000/jobs/{job_id}/download
```

## Cost Estimates

| Model | Per clip (8s) | 2-clip video total |
|---|---|---|
| Minimax Hailuo 02 (default) | $0.36 | ~$0.73 |
| Google Veo 3.1 Fast (premium) | $0.80 | ~$1.61 |

Claude prompt generation: ~$0.01/video

## Edge Cases & Known Constraints

- **fal.ai queue delays**: During peak hours, clip generation can take up to 5 minutes. The pipeline handles this via synchronous subscribe (blocks until done).
- **Audio**: AI-generated clips may have no audio. The composer handles silent clips gracefully via `amix`.
- **Duration snapping**: Minimax supports 4, 6, 8 seconds. Requested durations are snapped to nearest. A request for 10s → 8s.
- **Aspect ratio**: If a model ignores `aspect_ratio: 9:16`, the compose step will pad/crop to 1080×1920 regardless.
- **Model field names**: `veo3` models use `duration_seconds` param; Minimax uses `duration`. `generate_clip.py` handles this automatically.
- **Job persistence**: Jobs live in memory only. Restarting the server clears all jobs and video files remain in `.tmp/`.

## Improvement Opportunities (post-MVP)
- Add text caption overlay (project name + city) via FFmpeg `drawtext` filter
- Add royalty-free background music via FFmpeg audio mix
- Persist jobs to SQLite or Redis for multi-instance deployments
- Add a `/jobs/{id}/retry` endpoint for failed jobs
- Support uploading client-provided renders as image-to-video input

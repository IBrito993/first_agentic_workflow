"""
Generate two cinematic video prompts from a BuildingSpec using Claude.

Scene 1 — Construction: dramatic shot of the building under construction (cranes, activity, structure rising)
Scene 2 — Finished exterior: cinematic reveal of the completed building

Usage:
    python tools/generate_prompts.py examples/sample_building_4_andes_macul.json
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import anthropic
from src.models import BuildingSpec


_SYSTEM = """\
You are a cinematographer writing prompts for an AI video generator (fal.ai) to create \
promotional real estate videos. Your prompts will be used to generate short (4-8 second) \
video clips for Instagram and TikTok in 9:16 vertical format.

Prompt style rules:
- Lead with camera movement (e.g. "Slow upward drone ascent", "Cinematic dolly-in")
- Then describe the subject, materials, and atmosphere
- Include lighting conditions (golden hour, blue hour, overcast dramatic sky, etc.)
- Keep each prompt under 120 words
- Be vivid and specific — reference exact materials and colors from the spec
- Do NOT mention brand names, people, text overlays, or watermarks
- Output JSON only: {"scene_1": "...", "scene_2": "..."}
"""

_USER_TEMPLATE = """\
Building spec:
{spec_json}

Generate prompts for exactly 2 scenes:
- scene_1: The building under construction — structure rising, cranes, raw materials, building activity
- scene_2: The finished building exterior — completed, polished, ready to market

Both must be for 9:16 vertical video, photorealistic, cinematic quality.
"""

_USER_TEMPLATE_WITH_IMAGES = """\
Building spec:
{spec_json}

Generate prompts for exactly 2 scenes:
- scene_1: The building under construction — structure rising, cranes, raw materials, building activity.
  Write a full cinematic description (camera, materials, lighting, atmosphere).
- scene_2: A real photo of this FINISHED building will be used as the anchor frame for image-to-video.
  Write ONLY a camera movement and atmospheric description — do NOT describe the building's appearance,
  materials, or colors since those are already captured in the photo.
  Example: "Slow upward pedestal rise, golden hour warm light, slight lens bokeh in foreground, cinematic."

Both must be for 9:16 vertical video, photorealistic, cinematic quality.
"""


def generate_prompts(spec: BuildingSpec) -> list[str]:
    """Return a list of exactly 2 prompt strings: [construction, finished_exterior]."""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    has_images = bool(spec.image_paths)

    spec_summary = {
        "name": spec.name,
        "city": spec.city,
        "country": spec.country,
        "num_floors": spec.num_floors,
        "architectural_style": spec.architectural_style,
        "facade_materials": spec.facade_materials,
        "color_scheme": spec.color_scheme,
        "amenities": spec.amenities[:5],
        "video_style": spec.video_style.value,
    }

    template = _USER_TEMPLATE_WITH_IMAGES if has_images else _USER_TEMPLATE
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        system=_SYSTEM,
        messages=[
            {"role": "user", "content": template.format(spec_json=json.dumps(spec_summary, indent=2))}
        ],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.split("\n")
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    parsed = json.loads(raw)
    return [parsed["scene_1"], parsed["scene_2"]]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/generate_prompts.py <path_to_json>")
        sys.exit(1)

    from tools.normalize_input import process_json_file
    spec = process_json_file(sys.argv[1])
    prompts = generate_prompts(spec)

    print("\n=== Scene 1: Construction ===")
    print(prompts[0])
    print("\n=== Scene 2: Finished Exterior ===")
    print(prompts[1])

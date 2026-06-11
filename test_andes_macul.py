"""
End-to-end pipeline test for Andes Macul (with image-to-video for Scene 2).
Saves final video to .tmp/output/andes_macul_test.mp4
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from tools.normalize_input import process_json_file
from tools.generate_prompts import generate_prompts
from tools.generate_clip import generate_clip
from tools.compose_video import compose_video
from tools.upload_images import upload_images

SPEC_PATH = "examples/JSON/sample_building_4_andes_macul.json"
CLIP_A = ".tmp/clips/andes_macul_clip_0.mp4"
CLIP_B = ".tmp/clips/andes_macul_clip_1.mp4"
OUTPUT = ".tmp/output/andes_macul_test.mp4"

Path(".tmp/clips").mkdir(parents=True, exist_ok=True)
Path(".tmp/output").mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("STEP 1: Normalize input")
print("=" * 60)
spec = process_json_file(SPEC_PATH)
print(f"  Name:        {spec.name}")
print(f"  City:        {spec.city}, {spec.country}")
print(f"  Floors:      {spec.num_floors}")
print(f"  Style:       {spec.video_style}")
print(f"  Duration:    {spec.duration}s per clip")
print(f"  Images found: {len(spec.image_paths)}")
for p in spec.image_paths:
    print(f"    {Path(p).name}")

print()
print("=" * 60)
print("STEP 2: Upload reference images to fal.ai CDN")
print("=" * 60)
image_urls: list[str] = []
if spec.image_paths:
    image_urls = upload_images(spec.image_paths)
    print(f"  Uploaded {len(image_urls)} image(s)")
else:
    print("  No images — skipping upload")

print()
print("=" * 60)
print("STEP 3: Generate scene prompts (Claude)")
print("=" * 60)
prompts = generate_prompts(spec)
print(f"\n  [Scene 1 - Construction]\n  {prompts[0][:150]}...")
print(f"\n  [Scene 2 - Finished Exterior {'(I2V)' if image_urls else '(T2V)'}]\n  {prompts[1][:150]}...")

print()
print("=" * 60)
print("STEP 4: Generate video clips (fal.ai)")
print("=" * 60)
print(f"  Clip 1/2 (construction, T2V) -> {CLIP_A}")
generate_clip(prompts[0], spec.duration, CLIP_A, image_url=None)
size_a = Path(CLIP_A).stat().st_size
print(f"  Clip 1 done: {size_a:,} bytes")

scene2_image = image_urls[0] if image_urls else None
mode = "I2V" if scene2_image else "T2V"
print(f"  Clip 2/2 (finished exterior, {mode}) -> {CLIP_B}")
generate_clip(prompts[1], spec.duration, CLIP_B, image_url=scene2_image)
size_b = Path(CLIP_B).stat().st_size
print(f"  Clip 2 done: {size_b:,} bytes")

print()
print("=" * 60)
print("STEP 5: Compose final video (FFmpeg)")
print("=" * 60)
compose_video([CLIP_A, CLIP_B], OUTPUT)
final_size = Path(OUTPUT).stat().st_size
print(f"  Final video: {OUTPUT}")
print(f"  Size: {final_size:,} bytes ({final_size / 1024 / 1024:.1f} MB)")

print()
print("=" * 60)
print(f"DONE - {OUTPUT}")
print("=" * 60)

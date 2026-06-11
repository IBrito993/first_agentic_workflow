"""
Normalise v1 (flat) and v2 (nested) building JSON specs into a unified BuildingSpec.

Usage:
    python tools/normalize_input.py examples/sample_building_4_andes_macul.json
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.models import BuildingSpec, BuildingType, VideoStyle

# Root of the project (one level up from tools/)
_PROJECT_ROOT = Path(__file__).parent.parent
_IMG_DIRS = ["examples/img", "examples/IMG"]
_IMG_EXTENSIONS = {".webp", ".jpg", ".jpeg", ".png"}


def _slugify(name: str) -> str:
    """'Andes Macul' -> 'andes-macul'"""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _find_images(name: str, explicit: list) -> list[str]:
    """Return local image paths: explicit JSON list takes priority, folder scan as fallback."""
    if explicit:
        return [str(p) for p in explicit if Path(p).exists()]

    slug = _slugify(name)
    seen_names: set[str] = set()
    found: list[Path] = []
    for img_dir in _IMG_DIRS:
        folder = _PROJECT_ROOT / img_dir
        if not folder.exists():
            continue
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() in _IMG_EXTENSIONS and slug in f.name.lower():
                if f.name not in seen_names:  # deduplicate across case-variant dir names
                    seen_names.add(f.name)
                    found.append(f)

    return [str(p) for p in found[:3]]  # cap at 3 images


def _map_duration(raw: int | None) -> int:
    if raw is None:
        return 8
    supported = [4, 6, 8]
    return min(supported, key=lambda x: abs(x - raw))


def _parse_color_scheme(raw) -> list[str]:
    if not raw:
        return ["white", "gray"]
    if isinstance(raw, list):
        result = []
        for item in raw:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                result.append(item.get("name") or item.get("hex") or str(item))
        return result or ["white", "gray"]
    return ["white", "gray"]


def normalize(data: dict) -> BuildingSpec:
    """Accept either v1 (flat) or v2 (nested) JSON and return a BuildingSpec."""

    # ── Detect format ──────────────────────────────────────────────────────────
    if "building" in data:
        return _normalize_v2(data)
    return _normalize_v1(data)


def _normalize_v1(d: dict) -> BuildingSpec:
    building_type_raw = d.get("building_type", "residential")
    try:
        building_type = BuildingType(building_type_raw)
    except ValueError:
        building_type = BuildingType.residential

    video_style_raw = d.get("video_style", "cinematic")
    try:
        video_style = VideoStyle(video_style_raw)
    except ValueError:
        video_style = VideoStyle.cinematic

    color_raw = d.get("color_scheme", [])
    colors = [c for c in color_raw if isinstance(c, str)] if color_raw else ["white", "gray"]

    name = d.get("project_name") or d.get("name") or "Unnamed Project"
    return BuildingSpec(
        name=name,
        building_type=building_type,
        city=d.get("city", "Unknown City"),
        country=d.get("country"),
        address=d.get("address"),
        num_floors=int(d.get("num_floors", 1)),
        total_units=d.get("total_units"),
        architectural_style=d.get("architectural_style", "modern"),
        facade_materials=d.get("facade_materials", ["concrete", "glass"]),
        color_scheme=colors,
        amenities=d.get("special_features") or d.get("amenities") or [],
        image_paths=_find_images(name, d.get("images") or []),
        video_duration_seconds=_map_duration(d.get("video_duration_seconds")),
        video_style=video_style,
    )


def _normalize_v2(d: dict) -> BuildingSpec:
    b = d["building"]
    v = d.get("video", {})

    phys = b.get("physical_characteristics", {})
    facade = b.get("facade", {})
    addr = b.get("address", {})

    building_type_raw = phys.get("type", "residential")
    try:
        building_type = BuildingType(building_type_raw)
    except ValueError:
        building_type = BuildingType.residential

    video_style_raw = v.get("style", "cinematic")
    try:
        video_style = VideoStyle(video_style_raw)
    except ValueError:
        video_style = VideoStyle.cinematic

    name = b.get("name") or "Unnamed Project"
    return BuildingSpec(
        name=name,
        building_type=building_type,
        city=addr.get("city", "Unknown City"),
        country=addr.get("country"),
        address=addr.get("formatted") or addr.get("street_address"),
        num_floors=int(phys.get("floors", 1)),
        total_units=phys.get("total_units"),
        architectural_style=phys.get("architectural_style", "modern"),
        facade_materials=facade.get("materials", ["concrete", "glass"]),
        color_scheme=_parse_color_scheme(facade.get("color_scheme")),
        amenities=b.get("common_areas_and_amenities") or [],
        image_paths=_find_images(name, b.get("images") or []),
        video_duration_seconds=_map_duration(v.get("duration_seconds")),
        video_style=video_style,
    )


def process_json_file(path: str) -> BuildingSpec:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return normalize(data)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/normalize_input.py <path_to_json>")
        sys.exit(1)
    spec = process_json_file(sys.argv[1])
    print(spec.model_dump_json(indent=2))

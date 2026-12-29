"""Download & normalize Microsoft Fluent Emoji Flat SVGs (MIT) into services/renderer/assets/.

Falls back to Google Noto Color Emoji SVGs (Apache 2.0) when a Fluent Flat path is
unavailable or uses unsupported SVG constructs. Output SVGs are stripped of filters,
masks, and unsupported tags so Manim's SVGMobject renders them cleanly and offline.

Usage (from services/renderer):
    .\\.venv\\Scripts\\python.exe scripts\\fetch_fluent_svgs.py
"""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ASSETS_ROOT = Path(__file__).resolve().parents[1] / "assets"

FLUENT_BASE = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets"
NOTO_BASE = "https://raw.githubusercontent.com/googlefonts/noto-emoji/main/svg"

# (category, id) -> (fluent_folder_or_None, fluent_file_or_None, noto_codepoint_hex)
ASSET_MAP: list[tuple[str, str, str | None, str | None, str]] = [
    # Characters (6)
    ("characters", "boy", "Boy/Default", "boy_flat_default.svg", "1f466"),
    ("characters", "girl", "Girl/Default", "girl_flat_default.svg", "1f467"),
    ("characters", "child", "Child/Default", "child_flat_default.svg", "1f9d2"),
    ("characters", "teacher", "Woman teacher/Default", "woman_teacher_flat_default.svg", "1f469_200d_1f3eb"),
    ("characters", "student", "Student/Default", "student_flat_default.svg", "1f9d1_200d_1f393"),
    ("characters", "human", "Person standing/Default", "person_standing_flat_default.svg", "1f9cd"),
    # Fruits (4)
    ("fruits", "apple", "Red apple", "red_apple_flat.svg", "1f34e"),
    ("fruits", "banana", "Banana", "banana_flat.svg", "1f34c"),
    ("fruits", "orange", "Tangerine", "tangerine_flat.svg", "1f34a"),
    ("fruits", "mango", "Mango", "mango_flat.svg", "1f96d"),
    # Food (3)
    ("food", "pizza", "Pizza", "pizza_flat.svg", "1f355"),
    ("food", "cake", "Birthday cake", "birthday_cake_flat.svg", "1f382"),
    ("food", "chocolate", "Chocolate bar", "chocolate_bar_flat.svg", "1f36b"),
    # Vehicles (7)
    ("vehicles", "car", "Automobile", "automobile_flat.svg", "1f697"),
    ("vehicles", "bus", "Bus", "bus_flat.svg", "1f68c"),
    ("vehicles", "bicycle", "Bicycle", "bicycle_flat.svg", "1f6b2"),
    ("vehicles", "rocket", "Rocket", "rocket_flat.svg", "1f680"),
    ("vehicles", "airplane", "Airplane", "airplane_flat.svg", "2708"),
    ("vehicles", "train", "Locomotive", "locomotive_flat.svg", "1f682"),
    ("vehicles", "boat", "Sailboat", "sailboat_flat.svg", "26f5"),
    # Everyday (18)
    ("everyday", "ball", "Soccer ball", "soccer_ball_flat.svg", "26bd"),
    ("everyday", "box", "Package", "package_flat.svg", "1f4e6"),
    ("everyday", "basket", "Basket", "basket_flat.svg", "1f9fa"),
    ("everyday", "book", "Open book", "open_book_flat.svg", "1f4d6"),
    ("everyday", "desk", "Briefcase", "briefcase_flat.svg", "1f4bc"),
    ("everyday", "house", "House", "house_flat.svg", "1f3e0"),
    ("everyday", "keyboard", "Keyboard", "keyboard_flat.svg", "2328"),
    ("everyday", "cpu", "Desktop computer", "desktop_computer_flat.svg", "1f5a5"),
    ("everyday", "monitor", "Television", "television_flat.svg", "1f4fa"),
    ("everyday", "clock", "Alarm clock", "alarm_clock_flat.svg", "23f0"),
    ("everyday", "coin", "Coin", "coin_flat.svg", "1fa99"),
    ("everyday", "bottle", "Bottle with popping cork", "bottle_with_popping_cork_flat.svg", "1f9c3"),
    ("everyday", "chair", "Chair", "chair_flat.svg", "1fa91"),
    ("everyday", "umbrella", "Umbrella", "umbrella_flat.svg", "2602"),
    ("everyday", "school", "School", "school_flat.svg", "1f3eb"),
    ("everyday", "phone", "Mobile phone", "mobile_phone_flat.svg", "1f4f1"),
    ("everyday", "laptop", "Laptop", "laptop_flat.svg", "1f4bb"),
    ("everyday", "traffic_light", "Vertical traffic light", "vertical_traffic_light_flat.svg", "1f6a6"),
    # Science (21)
    ("science", "tree", "Deciduous tree", "deciduous_tree_flat.svg", "1f333"),
    ("science", "sun", "Sun", "sun_flat.svg", "2600"),
    ("science", "earth", "Globe showing americas", "globe_showing_americas_flat.svg", "1f30d"),
    ("science", "moon", "Crescent moon", "crescent_moon_flat.svg", "1f319"),
    ("science", "planet", "Ringed planet", "ringed_planet_flat.svg", "1fa90"),
    ("science", "cloud", "Cloud", "cloud_flat.svg", "2601"),
    ("science", "atom", "Atom symbol", "atom_symbol_flat.svg", "269b"),
    ("science", "battery", "Battery", "battery_flat.svg", "1f50b"),
    ("science", "bulb", "Light bulb", "light_bulb_flat.svg", "1f4a1"),
    ("science", "mountain", "Mountain", "mountain_flat.svg", "26f0"),
    ("science", "water_drop", "Droplet", "droplet_flat.svg", "1f4a7"),
    ("science", "flower", "Cherry blossom", "cherry_blossom_flat.svg", "1f338"),
    ("science", "leaf", "Leaf fluttering in wind", "leaf_fluttering_in_wind_flat.svg", "1f343"),
    ("science", "bird", "Bird", "bird_flat.svg", "1f426"),
    ("science", "fish", "Tropical fish", "tropical_fish_flat.svg", "1f420"),
    ("science", "thermometer", "Thermometer", "thermometer_flat.svg", "1f321"),
    ("science", "magnet", "Magnet", "magnet_flat.svg", "1f9f2"),
    ("science", "prism", "Rainbow", "rainbow_flat.svg", "1f308"),
    ("science", "gear", "Gear", "gear_flat.svg", "2699"),
    ("science", "pendulum", "Compass", "compass_flat.svg", "1f9ed"),
    ("science", "beaker", "Test tube", "test_tube_flat.svg", "1f9ea"),
    # Mathematics (7)
    ("mathematics", "die", "Game die", "game_die_flat.svg", "1f3b2"),
    ("mathematics", "circle", "Blue circle", "blue_circle_flat.svg", "1f535"),
    ("mathematics", "square", "Green square", "green_square_flat.svg", "1f7e9"),
    ("mathematics", "rectangle", "Orange square", "orange_square_flat.svg", "1f7e7"),
    ("mathematics", "triangle", "Red triangle", "red_triangle_flat.svg", "1f53a"),
    ("mathematics", "ruler", "Straight ruler", "straight_ruler_flat.svg", "1f4cf"),
    ("mathematics", "balance_scale", "Balance scale", "balance_scale_flat.svg", "2696"),
]

# SVG tags Manim's SVGMobject handles reliably
KEEP_TAGS = {
    "svg", "g", "path", "circle", "ellipse", "rect", "polygon", "polyline", "line",
}
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _download(url: str, timeout: int = 15) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": "manim-app-svg-fetcher/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return resp.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    return None


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _clean_svg(raw: bytes) -> str:
    """Strip filters/masks/defs/clipPaths and inline basic fills so SVGMobject succeeds."""
    text = raw.decode("utf-8", errors="replace")
    # Remove XML comments
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    root = ET.fromstring(text)

    # Extract any linearGradient/radialGradient first-stop colors for flat fallback
    grad_colors: dict[str, str] = {}
    for elem in root.iter():
        t = _local_tag(elem.tag)
        if t in ("linearGradient", "radialGradient") and elem.get("id"):
            gid = elem.get("id", "")
            for child in elem:
                if _local_tag(child.tag) == "stop":
                    sc = child.get("stop-color")
                    if not sc:
                        st = child.get("style", "")
                        m = re.search(r"stop-color\s*:\s*([^;]+)", st)
                        if m:
                            sc = m.group(1).strip()
                    if sc and sc.startswith("#"):
                        grad_colors[gid] = sc
                        break

    # Remove unsupported elements recursively
    def _prune(node: ET.Element) -> None:
        to_remove: list[ET.Element] = []
        for child in list(node):
            ct = _local_tag(child.tag)
            if ct not in KEEP_TAGS:
                to_remove.append(child)
                continue
            # Clean attributes
            for attr in list(child.attrib.keys()):
                la = _local_tag(attr)
                if la in ("filter", "mask", "clip-path", "class"):
                    del child.attrib[attr]
            # Replace fill="url(#gid)" with flat first stop color
            for col_attr in ("fill", "stroke"):
                val = child.get(col_attr)
                if val and val.startswith("url(#"):
                    gid = val[5:].rstrip(")")
                    child.set(col_attr, grad_colors.get(gid, "#64748B"))
            # Parse simple inline style into attributes
            st = child.get("style")
            if st:
                for part in st.split(";"):
                    if ":" in part:
                        k, v = part.split(":", 1)
                        k, v = k.strip(), v.strip()
                        if k in ("fill", "stroke", "stroke-width", "opacity", "fill-opacity", "stroke-opacity"):
                            if v.startswith("url(#"):
                                gid = v[5:].rstrip(")")
                                v = grad_colors.get(gid, "#64748B")
                            child.set(k, v)
                del child.attrib["style"]
            _prune(child)
        for ch in to_remove:
            node.remove(ch)

    _prune(root)
    if not root.get("viewBox"):
        w = root.get("width", "32").replace("px", "")
        h = root.get("height", "32").replace("px", "")
        root.set("viewBox", f"0 0 {w} {h}")
    return ET.tostring(root, encoding="unicode")


def main() -> int:
    ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, str]] = []
    ok_fluent = 0
    ok_noto = 0
    failed: list[str] = []

    for cat, oid, folder, fname, noto_hex in ASSET_MAP:
        out_dir = ASSETS_ROOT / cat
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{oid}.svg"

        source = ""
        raw: bytes | None = None

        if folder and fname:
            # Handle both <Folder>/Flat/<fname> and <Folder>/Default/Flat/<fname>
            encoded_folder = "/".join(urllib.parse.quote(p) for p in folder.split("/"))
            url = f"{FLUENT_BASE}/{encoded_folder}/Flat/{urllib.parse.quote(fname)}"
            raw = _download(url)
            if raw:
                source = "fluent_flat"
                ok_fluent += 1

        if raw is None:
            url = f"{NOTO_BASE}/emoji_u{noto_hex}.svg"
            raw = _download(url)
            if raw:
                source = "noto_color"
                ok_noto += 1

        if raw is None:
            print(f"[FAIL] {cat}/{oid}")
            failed.append(f"{cat}/{oid}")
            continue

        try:
            cleaned = _clean_svg(raw)
        except ET.ParseError as exc:
            print(f"[XML_ERR] {cat}/{oid}: {exc}")
            failed.append(f"{cat}/{oid}")
            continue

        out_path.write_text(cleaned + "\n", encoding="utf-8")
        print(f"[OK:{source}] {cat}/{oid} ({len(cleaned)} bytes)")
        results.append({"category": cat, "id": oid, "source": source, "file": f"{cat}/{oid}.svg"})

    # Write manifest & license attribution
    (ASSETS_ROOT / "manifest.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    attribution = f"""# Bundled SVG Asset Attribution

All vector icons in this directory are bundled locally for offline, zero-AI rendering in Manim CE.
Every SVG has been normalized (filters, masks, clip-paths, and gradients flattened) for reliable `SVGMobject` rendering.

## Summary
- **Microsoft Fluent Emoji Flat** (MIT License): {ok_fluent} assets
  - Repository: https://github.com/microsoft/fluentui-emoji
  - Copyright (c) Microsoft Corporation. Licensed under the MIT License.
- **Google Noto Color Emoji** (Apache License 2.0): {ok_noto} assets
  - Repository: https://github.com/googlefonts/noto-emoji
  - Copyright Google LLC. Licensed under the Apache License, Version 2.0.
- **Total bundled**: {len(results)} / {len(ASSET_MAP)} objects
"""
    (ASSETS_ROOT / "ATTRIBUTION.md").write_text(attribution, encoding="utf-8")
    print(f"\nDone: {ok_fluent} Fluent Flat, {ok_noto} Noto Color, {len(failed)} failed.")
    if failed:
        print("Failed:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

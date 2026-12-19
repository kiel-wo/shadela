"""Make the app's globe textures from NASA Blue Marble Next Generation (July 2004, public domain).

Usage (from /analysis):  uv run python globe_textures.py

Downloads (once, git-ignored) into data/bluemarble/:
  world.200407.3x21600x10800.jpg  whole world, ~1.9 km/px (NASA Visible Earth)
  socal_*.jpg                     the patch at 500 m/px, in tiles from NASA GIBS (WMS layer
                                  BlueMarble_NextGeneration, the same mosaic)
Writes into unity/Assets/ShadeLA/Globe/:
  BlueMarble_2004-07_16384.jpg  whole globe at Unity's maximum texture size (~2.4 km/px)
  BlueMarble_SoCal.jpg          500 m/px patch over California and the Southwest, laid on the
                                globe so the fly-in to Los Angeles stays sharp (bbox in
                                GlobePatch.cs)
"""

from __future__ import annotations

import urllib.parse
import urllib.request

from PIL import Image

from shadela.config import DATA_DIR, REPO_ROOT

SOURCE = "https://eoimages.gsfc.nasa.gov/images/imagerecords/74000/74092/"
WORLD = "world.200407.3x21600x10800.jpg"
GIBS = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
PX_PER_DEG = 240  # Blue Marble's native 500 m (1/240 degree).
# Must match GlobePatch.Bbox in Unity: [min_lon, min_lat, max_lon, max_lat].
PATCH_BBOX = (-127.0, 26.0, -104.0, 44.0)
TILE_DEG = 6.0  # GIBS WMS answers up to a few thousand pixels a side; fetch the patch in tiles.
GLOBE_WIDTH = 16384  # Unity's maximum texture size.
OUT_DIR = REPO_ROOT / "unity" / "Assets" / "ShadeLA" / "Globe"

Image.MAX_IMAGE_PIXELS = None  # The world image is 233 Mpx, above PIL's bomb-check default.


def fetch(name: str, url: str) -> object:
    path = DATA_DIR / "bluemarble" / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {name}...")
        urllib.request.urlretrieve(url, path)
    return path


def gibs_tile(west: float, south: float, east: float, north: float) -> Image.Image:
    w, h = round((east - west) * PX_PER_DEG), round((north - south) * PX_PER_DEG)
    query = urllib.parse.urlencode({
        "SERVICE": "WMS", "REQUEST": "GetMap", "VERSION": "1.3.0",
        "LAYERS": "BlueMarble_NextGeneration", "CRS": "EPSG:4326", "FORMAT": "image/jpeg",
        "BBOX": f"{south},{west},{north},{east}", "WIDTH": w, "HEIGHT": h})  # 1.3.0: lat first
    name = f"socal_{west:g}_{south:g}_{east:g}_{north:g}.jpg"
    with Image.open(fetch(name, f"{GIBS}?{query}")) as im:
        return im.convert("RGB")


def patch_image() -> Image.Image:
    min_lon, min_lat, max_lon, max_lat = PATCH_BBOX
    out = Image.new("RGB", (round((max_lon - min_lon) * PX_PER_DEG),
                            round((max_lat - min_lat) * PX_PER_DEG)))
    lon = min_lon
    while lon < max_lon:
        east = min(lon + TILE_DEG, max_lon)
        lat = max_lat
        while lat > min_lat:
            south = max(lat - TILE_DEG, min_lat)
            out.paste(gibs_tile(lon, south, east, lat),
                      (round((lon - min_lon) * PX_PER_DEG), round((max_lat - lat) * PX_PER_DEG)))
            lat = south
        lon = east
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    globe_path = OUT_DIR / "BlueMarble_2004-07_16384.jpg"
    if globe_path.exists():
        print(f"Globe already at {globe_path.name}; delete it to rebuild from {WORLD}")
    else:
        with Image.open(fetch(WORLD, SOURCE + WORLD)) as im:
            globe = im.resize((GLOBE_WIDTH, GLOBE_WIDTH // 2), Image.LANCZOS)
        globe.save(globe_path, quality=90, optimize=True)
        print(f"Globe {globe.size}")

    patch = patch_image()
    patch.save(OUT_DIR / "BlueMarble_SoCal.jpg", quality=92, optimize=True)
    print(f"SoCal patch {patch.size} over {PATCH_BBOX}")


if __name__ == "__main__":
    main()

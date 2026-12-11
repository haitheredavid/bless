"""Site context for viewshed models: public GIS layers fetched and projected to a local frame.

`[site]` in model.toml names an origin (lon/lat) and a square side. Everything is
projected to a local transverse Mercator at that origin (metres, +Y true north, scale 1
at the origin) and written to models/<m>/data/: terrain.json (DEM grid), ortho.jpg
(north-up image of the square), buildings.json (closed prisms per roof part), trees.json,
targets.json (landmarks from [[site.target]]), sources.json (attribution) and
points/<name>.json (custom CSV point sets). z is NAVD88 metres minus site.json datum_m,
so the model sits just above z=0. Builders in models/<m>/builders/ turn these into objects.
"""

import csv
import io
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from pyproj import CRS, Transformer
from shapely.geometry import MultiPolygon, Point, Polygon, shape
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

FT_US = 1200 / 3937  # NAVD88 US survey foot -> m
SINK_M = 1.0  # building bases sink below ground
DATUM_MARGIN_M = 2.0
OSM_LEVEL_M, OSM_DEFAULT_HEIGHT_M = 3.2, 10.0
DEFAULT_DBH_IN = 6.0
LAYERS = ("terrain", "ortho", "buildings", "trees")
UA = "bless-blend/0.1 (viewshed context fetch)"

SOURCES = ("boston", "osm")
CONTEXTS = ("data", "hand", "both")
TARGET_KINDS = ("sign", "building")

DEM_URL = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
ORTHO_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export"
BOSTON_BLD_URL = "https://gis.bostonplans.org/hosting/rest/services/Boston_Building_Roofprints/FeatureServer/15/query"
BOSTON_TREES_URL = "https://services.arcgis.com/sFnw0xNflSi8J0uh/arcgis/rest/services/BPRD_Trees/FeatureServer/0/query"
ESRI_OSM_URL = "https://services6.arcgis.com/Do88DoK2xjTUCXd1/arcgis/rest/services/OSM_NA_Buildings/FeatureServer/0/query"
OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
PUBLIC_DOMAIN = "Public domain (USGS)"
PDDL = "ODC PDDL (City of Boston / Analyze Boston)"
ODBL = "ODbL, © OpenStreetMap contributors"


# --- config -------------------------------------------------------------------


@dataclass
class Site:
    lon: float
    lat: float
    size: float = 1200.0
    grid: float = 5.0
    source: str = "boston"
    context: str = "data"
    targets: list[dict] = field(default_factory=list)


def _num(
    table: dict, key: str, label: str, lo: float, hi: float, default=None
) -> float:
    value = table.get(key, default)
    if value is None:
        raise ValueError(f"{label} is required")
    ok = isinstance(value, int | float) and not isinstance(value, bool)
    if not ok or not lo <= value <= hi:
        raise ValueError(f"{label} must be a number within {lo}..{hi}")
    return float(value)


def _choice(table: dict, key: str, label: str, options: tuple, default: str) -> str:
    value = table.get(key, default)
    if value not in options:
        raise ValueError(f"{label} must be one of {', '.join(options)}")
    return value


def _target(t: dict, n: int) -> dict:
    label = f"[[site.target]] #{n}"
    if not isinstance(t.get("name"), str) or not re.fullmatch(
        r"[A-Za-z0-9]+", t["name"]
    ):
        raise ValueError(f"{label} name must match [A-Za-z0-9]+")
    if t.get("kind") not in TARGET_KINDS:
        raise ValueError(f"{label} kind must be one of {', '.join(TARGET_KINDS)}")
    if "bld_id" not in t and not ("lon" in t and "lat" in t):
        raise ValueError(f"{label} needs bld_id, or lon and lat")
    out = dict(t)
    if t["kind"] == "sign":
        for key in ("width", "height"):
            out[key] = _num(t, key, f"{label} {key}", 0.01, 1000)
        out["depth"] = _num(t, "depth", f"{label} depth", 0.01, 1000, 1.0)
    return out


def site_from_config(cfg: dict) -> Site:
    s = cfg.get("site", {})
    return Site(
        lon=_num(s, "lon", "[site] lon", -180, 180),
        lat=_num(s, "lat", "[site] lat", -85, 85),
        size=_num(s, "size", "[site] size", 100, 5000, 1200),
        grid=_num(s, "grid", "[site] grid", 1, 50, 5),
        source=_choice(s, "source", "[site] source", SOURCES, "boston"),
        context=_choice(s, "context", "[site] context", CONTEXTS, "data"),
        targets=[_target(t, i) for i, t in enumerate(s.get("target", []), 1)],
    )


# --- frames -------------------------------------------------------------------


def local_proj(site: Site) -> str:
    return (
        f"+proj=tmerc +lat_0={site.lat} +lon_0={site.lon} +k=1 +x_0=0 +y_0=0 "
        "+ellps=WGS84 +units=m +no_defs"
    )


def local_crs(site: Site) -> CRS:
    return CRS.from_proj4(local_proj(site))


def utm_epsg(lon: float, lat: float) -> int:
    zone = int((lon + 180) // 6) + 1
    return (32600 if lat >= 0 else 32700) + zone


def _tf(src, dst) -> Transformer:
    return Transformer.from_crs(src, dst, always_xy=True)


def wgs_to_local(site: Site) -> Transformer:
    return _tf("EPSG:4326", local_crs(site))


def square_bounds(site: Site, pad: float = 0.0) -> tuple[float, float, float, float]:
    h = site.size / 2 + pad
    return (-h, -h, h, h)


def _corners(site: Site, pad: float) -> tuple[list[float], list[float]]:
    x0, y0, x1, y1 = square_bounds(site, pad)
    return [x0, x1, x1, x0], [y0, y0, y1, y1]


def _bbox(xs, ys) -> tuple[float, float, float, float]:
    return (min(xs), min(ys), max(xs), max(ys))


def wgs_bbox(site: Site) -> tuple[float, float, float, float]:
    return _bbox(*_tf(local_crs(site), "EPSG:4326").transform(*_corners(site, 0.0)))


def utm_bbox(site: Site, pad: float = 50) -> tuple[float, float, float, float]:
    tf = _tf(local_crs(site), f"EPSG:{utm_epsg(site.lon, site.lat)}")
    return _bbox(*tf.transform(*_corners(site, pad)))


def inside(site: Site, x: float, y: float) -> bool:
    x0, y0, x1, y1 = square_bounds(site)
    return x0 <= x <= x1 and y0 <= y <= y1


# --- http ---------------------------------------------------------------------


def http_get(
    url: str,
    params: dict | None = None,
    *,
    data: bytes | None = None,
    tries: int = 5,
    timeout: float = 90.0,
) -> bytes:
    full = f"{url}?{urllib.parse.urlencode(params)}" if params else url
    reason = ""
    for k in range(tries):
        req = urllib.request.Request(full, data=data, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise RuntimeError(f"{url}: HTTP {e.code}") from e
            reason = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError) as e:
            reason = str(getattr(e, "reason", e))
        if k < tries - 1:
            time.sleep(2 * 2**k)
    raise RuntimeError(f"{url}: {reason}")


def arcgis_json(url: str, params: dict) -> dict:
    body = json.loads(http_get(url, params))
    if "error" in body:
        raise RuntimeError(f"{url}: {body['error'].get('message', body['error'])}")
    return body


def arcgis_features(site: Site, url: str, out_fields: str, page: int) -> list[dict]:
    """GeoJSON features (WGS84) in the site's envelope, paged with resultOffset."""
    params = {
        "where": "1=1",
        "geometry": ",".join(str(v) for v in wgs_bbox(site)),
        "geometryType": "esriGeometryEnvelope",
        "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outSR": 4326,
        "outFields": out_fields,
        "f": "geojson",
        "resultRecordCount": page,
    }
    features: list[dict] = []
    while True:
        body = arcgis_json(url, {**params, "resultOffset": len(features)})
        batch = body.get("features", [])
        features += batch
        more = body.get("properties", {}).get("exceededTransferLimit")
        if not batch or (not more and len(batch) < page):
            return features


def overpass(query: str) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    errors = []
    for url in OVERPASS_URLS:
        try:
            return json.loads(http_get(url, data=data, tries=3, timeout=180))
        except RuntimeError as e:
            errors.append(str(e))
    raise RuntimeError("; ".join(errors))


def _overpass_bbox(site: Site) -> str:
    w, s, e, n = wgs_bbox(site)
    return f"{s},{w},{n},{e}"


# --- terrain ------------------------------------------------------------------


@dataclass
class Terrain:
    x0: float
    y0: float
    step: float
    nx: int
    ny: int
    z: np.ndarray  # (ny, nx) absolute NAVD88 m, row 0 at y0

    def sample(self, x: float, y: float) -> float:
        fx = min(max((x - self.x0) / self.step, 0.0), self.nx - 1)
        fy = min(max((y - self.y0) / self.step, 0.0), self.ny - 1)
        i, j = min(int(fx), self.nx - 2), min(int(fy), self.ny - 2)
        tx, ty = fx - i, fy - j
        z = self.z
        return float(
            z[j, i] * (1 - tx) * (1 - ty)
            + z[j, i + 1] * tx * (1 - ty)
            + z[j + 1, i] * (1 - tx) * ty
            + z[j + 1, i + 1] * tx * ty
        )


def _bilinear(img: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """Sample img at fractional pixel-centre coordinates (clamped)."""
    h, w = img.shape
    px = np.clip(px, 0, w - 1)
    py = np.clip(py, 0, h - 1)
    i = np.minimum(px.astype(int), w - 2)
    j = np.minimum(py.astype(int), h - 2)
    tx, ty = px - i, py - j
    return (
        img[j, i] * (1 - tx) * (1 - ty)
        + img[j, i + 1] * tx * (1 - ty)
        + img[j + 1, i] * (1 - tx) * ty
        + img[j + 1, i + 1] * tx * ty
    )


def _export(url: str, site: Site, size: tuple[int, int], **extra) -> tuple[bytes, dict]:
    epsg = utm_epsg(site.lon, site.lat)
    body = arcgis_json(
        url,
        {
            "bbox": ",".join(str(v) for v in utm_bbox(site, 50)),
            "bboxSR": epsg,
            "imageSR": epsg,
            "size": f"{size[0]},{size[1]}",
            "f": "json",
            **extra,
        },
    )
    return http_get(body["href"]), body["extent"]


def _utm_to_pixel(extent: dict, w: int, h: int, ux, uy):
    dx = (extent["xmax"] - extent["xmin"]) / w
    dy = (extent["ymax"] - extent["ymin"]) / h
    return (ux - extent["xmin"]) / dx - 0.5, (extent["ymax"] - uy) / dy - 0.5


def fetch_terrain(site: Site) -> Terrain:
    x0, y0, x1, y1 = utm_bbox(site, 50)
    size = (
        min(math.ceil((x1 - x0) / site.grid) + 1, 2000),
        min(math.ceil((y1 - y0) / site.grid) + 1, 2000),
    )
    raw, extent = _export(DEM_URL, site, size, format="tiff", pixelType="F32")
    img = np.asarray(Image.open(io.BytesIO(raw)), dtype=np.float64).copy()
    bad = img < -1000
    if bad.all():
        raise RuntimeError("DEM has no valid cells")
    img[bad] = np.median(img[~bad])
    n = round(site.size / site.grid) + 1
    nodes = -site.size / 2 + np.arange(n) * site.grid
    gx, gy = np.meshgrid(nodes, nodes)
    ux, uy = _tf(local_crs(site), f"EPSG:{utm_epsg(site.lon, site.lat)}").transform(
        gx.ravel(), gy.ravel()
    )
    h, w = img.shape
    px, py = _utm_to_pixel(extent, w, h, np.asarray(ux), np.asarray(uy))
    z = _bilinear(img, px, py).reshape(n, n)
    return Terrain(float(nodes[0]), float(nodes[0]), site.grid, n, n, z)


# --- ortho --------------------------------------------------------------------


def fetch_ortho(site: Site, dest: Path, out_px: int = 2048, in_px: int = 2304) -> None:
    raw, extent = _export(ORTHO_URL, site, (in_px, in_px), format="jpg")
    src = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = src.size
    x0, y0, x1, y1 = square_bounds(site)
    # 5x5 lattice: output pixel -> local xy -> UTM -> input pixel; fit an affine
    lattice = np.linspace(0, out_px, 5)
    ox, oy = (a.ravel() for a in np.meshgrid(lattice, lattice))
    lx = x0 + ox / out_px * (x1 - x0)
    ly = y1 - oy / out_px * (y1 - y0)
    ux, uy = _tf(local_crs(site), f"EPSG:{utm_epsg(site.lon, site.lat)}").transform(
        lx, ly
    )
    px, py = _utm_to_pixel(extent, w, h, np.asarray(ux), np.asarray(uy))
    # PIL samples at pixel centres: shift both sides by +0.5 into continuous coordinates
    a = np.column_stack([ox, oy, np.ones_like(ox)])
    cx, *_ = np.linalg.lstsq(a, px + 0.5, rcond=None)
    cy, *_ = np.linalg.lstsq(a, py + 0.5, rcond=None)
    coeffs = (*cx, *cy)
    out = src.transform(
        (out_px, out_px),
        Image.Transform.AFFINE,
        coeffs,
        resample=Image.Resampling.BICUBIC,
    )
    out.save(dest, "JPEG", quality=90)


# --- mesh ---------------------------------------------------------------------


def prism(
    poly: Polygon, base: float, top: float
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    """Closed manifold extrusion of poly (holes included) from base to top. The outline is
    snapped to a 1 cm grid and collinear points dropped first, so no cap triangle is
    degenerate; a snap that splits it yields one closed shell per piece."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    snapped = shapely.set_precision(poly, 0.01).simplify(0.0)
    for piece in _polys(snapped):
        v, f = _prism_one(piece, round(base, 2), round(top, 2))
        faces += [tuple(i + len(verts) for i in face) for face in f]
        verts += v
    return verts, faces


def _prism_one(
    poly: Polygon, base: float, top: float
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    poly = orient(poly, 1.0)
    rings = [list(poly.exterior.coords)[:-1]] + [
        list(r.coords)[:-1] for r in poly.interiors
    ]
    pts: list[tuple[float, float]] = [
        (round(p[0], 2), round(p[1], 2)) for ring in rings for p in ring
    ]
    n = len(pts)
    index = {p: i for i, p in enumerate(pts)}
    faces: list[tuple[int, ...]] = []
    start = 0
    for ring in rings:
        m = len(ring)
        for k in range(m):
            a, b = start + k, start + (k + 1) % m
            faces.append((a, b, b + n, a + n))
        start += m
    for tri in shapely.constrained_delaunay_triangles(poly).geoms:
        c = list(tri.exterior.coords)[:3]
        ids = [index[(round(x, 2), round(y, 2))] for x, y in c]
        (ax, ay), (bx, by), (cx_, cy_) = c
        if (bx - ax) * (cy_ - ay) - (by - ay) * (cx_ - ax) < 0:
            ids.reverse()
        faces.append(tuple(i + n for i in ids))
        faces.append(tuple(reversed(ids)))
    verts = [(x, y, base) for x, y in pts] + [(x, y, top) for x, y in pts]
    return verts, faces


# --- buildings ----------------------------------------------------------------


@dataclass
class Part:
    id: str
    bld: str
    poly: Polygon
    ground: float
    top: float
    props: dict = field(default_factory=dict)


def _polys(geom) -> list[Polygon]:
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return []


def _to_local(site: Site, geom):
    tf = wgs_to_local(site)
    return shapely.transform(
        geom, lambda c: np.column_stack(tf.transform(c[:, 0], c[:, 1]))
    )


def _suffixed(base: str, k: int) -> str:
    return base if k == 0 else f"{base}_{k + 1}"


def boston_parts(
    site: Site, features: list[dict], terrain: Terrain
) -> tuple[list[Part], int]:
    parts, skipped = [], 0
    for f in features:
        p = f.get("properties") or {}
        if not f.get("geometry"):
            continue
        for k, poly in enumerate(_polys(_to_local(site, shape(f["geometry"])))):
            if poly.is_empty or not poly.is_valid:
                poly = poly.buffer(0)
                if poly.is_empty or not isinstance(poly, Polygon):
                    continue
            c = poly.centroid
            if not inside(site, c.x, c.y):
                continue
            gnd = p.get("Gnd_Elev_Ft")
            ground = gnd * FT_US if gnd is not None else terrain.sample(c.x, c.y)
            if p.get("Roof_Elev_Ft") is not None:
                top = p["Roof_Elev_Ft"] * FT_US
            elif p.get("Bld_Height_Ft") is not None:
                top = ground + p["Bld_Height_Ft"] * FT_US
            else:
                skipped += 1
                continue
            pid = str(p.get("BLD_PART_ID") or p.get("BLD_ID"))
            parts.append(
                Part(
                    _suffixed(pid, k),
                    str(p.get("BLD_ID")),
                    poly,
                    ground,
                    top,
                    {
                        "name": p.get("Name"),
                        "address": p.get("Address"),
                        "use": p.get("Bld_Use"),
                    },
                )
            )
    return parts, skipped


def fetch_boston_buildings(site: Site, terrain: Terrain) -> tuple[list[Part], int]:
    fields = (
        "BLD_ID,BLD_PART_ID,Name,Address,Bld_Use,Gnd_Elev_Ft,Roof_Elev_Ft,Bld_Height_Ft"
    )
    return boston_parts(
        site, arcgis_features(site, BOSTON_BLD_URL, fields, 2000), terrain
    )


def osm_height(tags: dict) -> float:
    m = re.match(r"^\s*([0-9.]+)", str(tags.get("height", "")))
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            pass
    m = re.match(r"^\s*([0-9.]+)", str(tags.get("building:levels", "")))
    if m:
        try:
            return float(m.group(1)) * OSM_LEVEL_M
        except ValueError:
            pass
    return OSM_DEFAULT_HEIGHT_M


def fetch_esri_osm(site: Site) -> list[dict]:
    return arcgis_features(
        site, ESRI_OSM_URL, "osm_id2,name,building,height,building_levels", 1000
    )


def osm_from_esri(features: list[dict]) -> list[tuple[str, Polygon, dict]]:
    out = []
    for f in features:
        p = f.get("properties") or {}
        if not f.get("geometry"):
            continue
        tags = {"name": p.get("name"), "building": p.get("building")}
        if p.get("height") is not None:
            tags["height"] = str(p["height"])
        if p.get("building_levels") is not None:
            tags["building:levels"] = p["building_levels"]
        for k, poly in enumerate(_polys(shape(f["geometry"]))):
            out.append((_suffixed(f"o{p.get('osm_id2')}", k), poly, tags))
    return out


def _line(geometry: list[dict]):
    return shapely.LineString([(g["lon"], g["lat"]) for g in geometry])


def osm_polygons(elements: list[dict]) -> list[tuple[str, Polygon, dict]]:
    out = []
    for e in elements:
        tags = e.get("tags", {})
        if e["type"] == "way":
            g = e.get("geometry") or []
            if len(g) >= 4 and (g[0]["lon"], g[0]["lat"]) == (
                g[-1]["lon"],
                g[-1]["lat"],
            ):
                out.append(
                    (f"w{e['id']}", Polygon([(p["lon"], p["lat"]) for p in g]), tags)
                )
        elif e["type"] == "relation":
            members = [
                m
                for m in e.get("members", [])
                if m.get("type") == "way" and m.get("geometry")
            ]
            outers = list(
                polygonize(
                    [_line(m["geometry"]) for m in members if m.get("role") == "outer"]
                )
            )
            inners = list(
                polygonize(
                    [_line(m["geometry"]) for m in members if m.get("role") == "inner"]
                )
            )
            holes = unary_union(inners) if inners else None
            for k, poly in enumerate(outers):
                if holes is not None:
                    poly = poly.difference(holes)
                for j, piece in enumerate(_polys(poly)):
                    out.append((_suffixed(f"r{e['id']}", k + j), piece, tags))
    return out


def fetch_overpass_buildings(site: Site) -> list[dict]:
    b = _overpass_bbox(site)
    q = (
        f'[out:json][timeout:120];(way["building"]({b});'
        f'relation["building"]["type"="multipolygon"]({b}););out geom;'
    )
    return overpass(q).get("elements", [])


def osm_parts(
    site: Site, polys: list[tuple[str, Polygon, dict]], terrain: Terrain
) -> list[Part]:
    parts = []
    for pid, poly, tags in polys:
        poly = _to_local(site, poly)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or not isinstance(poly, Polygon):
            continue
        c = poly.centroid
        if not inside(site, c.x, c.y):
            continue
        ground = terrain.sample(c.x, c.y)
        props = {"name": tags.get("name"), "address": None, "use": tags.get("building")}
        parts.append(Part(pid, pid, poly, ground, ground + osm_height(tags), props))
    return parts


def fetch_osm_buildings(site: Site, terrain: Terrain) -> tuple[list[Part], str]:
    try:
        features = fetch_esri_osm(site)
    except RuntimeError as e:
        print(f"esri-osm failed ({e}); trying overpass")
        features = []
    if features:
        return osm_parts(site, osm_from_esri(features), terrain), "esri-osm"
    return osm_parts(
        site, osm_polygons(fetch_overpass_buildings(site)), terrain
    ), "overpass"


# --- trees --------------------------------------------------------------------


@dataclass
class Tree:
    x: float
    y: float
    ground: float
    dbh_in: float | None
    props: dict = field(default_factory=dict)


def _float(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fetch_boston_trees(site: Site, terrain: Terrain) -> list[Tree]:
    features = arcgis_features(site, BOSTON_TREES_URL, "dbh,spp_com", 2000)
    tf = wgs_to_local(site)
    trees = []
    for f in features:
        g = f.get("geometry")
        if not g or g.get("type") != "Point":
            continue
        x, y = tf.transform(*g["coordinates"][:2])
        if inside(site, x, y):
            p = f.get("properties") or {}
            trees.append(
                Tree(
                    x,
                    y,
                    terrain.sample(x, y),
                    _float(p.get("dbh")),
                    {"species": p.get("spp_com")},
                )
            )
    return trees


def fetch_osm_trees(site: Site, terrain: Terrain) -> list[Tree]:
    q = f'[out:json][timeout:120];node["natural"="tree"]({_overpass_bbox(site)});out;'
    tf = wgs_to_local(site)
    trees = []
    for e in overpass(q).get("elements", []):
        x, y = tf.transform(e["lon"], e["lat"])
        if inside(site, x, y):
            tags = e.get("tags", {})
            circ = _float(tags.get("circumference"))
            dbh = circ / math.pi / 0.0254 if circ else None
            trees.append(
                Tree(x, y, terrain.sample(x, y), dbh, {"species": tags.get("species")})
            )
    return trees


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(max(v, lo), hi)


def tree_size(dbh_in: float | None) -> tuple[float, float]:
    """(height, crown radius) in m from trunk diameter at breast height (inches)."""
    d = dbh_in if dbh_in and dbh_in > 0 else DEFAULT_DBH_IN
    return _clamp(4 + 0.6 * d, 4, 25), _clamp(1 + 0.21 * d, 1.5, 9)


# --- targets ------------------------------------------------------------------


def resolve_targets(site: Site, parts: list[Part]) -> tuple[list[dict], list[str]]:
    targets, exclude = [], []
    tf = wgs_to_local(site)
    for t in site.targets:
        if "bld_id" in t:
            matched = [p for p in parts if p.bld == t["bld_id"]]
        else:
            pt = Point(*tf.transform(t["lon"], t["lat"]))
            hit = next((p for p in parts if p.poly.contains(pt)), None)
            matched = [p for p in parts if hit and p.bld == hit.bld]
        if not matched:
            print(f"warning: target {t['name']} matched no building; skipped")
            continue
        largest = max(matched, key=lambda p: p.poly.area)
        bld = largest.bld
        if t["kind"] == "sign":
            c = largest.poly.centroid
            targets.append(
                {
                    "name": t["name"],
                    "kind": "sign",
                    "bld": bld,
                    "anchor": [round(c.x, 2), round(c.y, 2), round(largest.top, 2)],
                    "width": t["width"],
                    "height": t["height"],
                    "depth": t["depth"],
                }
            )
        else:
            # close slivers between parts first: a pinched ring makes a non-manifold massing
            union = unary_union([p.poly for p in matched])
            closed = union.buffer(0.25, join_style="mitre").buffer(
                -0.25, join_style="mitre"
            )
            merged = _polys(closed.simplify(0.5))
            ring = orient(max(merged, key=lambda p: p.area), 1.0).exterior.coords[:-1]
            targets.append(
                {
                    "name": t["name"],
                    "kind": "building",
                    "bld": bld,
                    "ring": [[round(x, 2), round(y, 2)] for x, y in ring],
                    "height": round(
                        max(p.top for p in matched) - min(p.ground for p in matched), 2
                    ),
                }
            )
            exclude.append(bld)
    return targets, exclude


# --- writers ------------------------------------------------------------------


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":")) + "\n")


def _load_terrain(d: Path) -> tuple[Terrain, float] | None:
    if not (d / "terrain.json").exists() or not (d / "site.json").exists():
        return None
    t = json.loads((d / "terrain.json").read_text())
    datum = json.loads((d / "site.json").read_text())["datum_m"]
    z = np.asarray(t["z"], dtype=np.float64).reshape(t["ny"], t["nx"]) + datum
    return Terrain(t["x0"], t["y0"], t["step"], t["nx"], t["ny"], z), datum


def _record_source(d: Path, layer: str, source: str, url: str, license: str) -> None:
    path = d / "sources.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    rows = [r for r in rows if r["layer"] != layer]
    rows.append(
        {
            "layer": layer,
            "source": source,
            "url": url,
            "license": license,
            "fetched": date.today().isoformat(),
        }
    )
    rows.sort(key=lambda r: LAYERS.index(r["layer"]) if r["layer"] in LAYERS else 99)
    path.write_text(json.dumps(rows, indent=2) + "\n")


def _site_json(site: Site, terrain: Terrain, datum: float) -> dict:
    return {
        "lon": site.lon,
        "lat": site.lat,
        "size": site.size,
        "grid": site.grid,
        "crs": local_proj(site),
        "utm_epsg": utm_epsg(site.lon, site.lat),
        "datum_m": datum,
        "bbox_wgs84": [round(v, 7) for v in wgs_bbox(site)],
        "ground_origin_z": round(terrain.sample(0, 0) - datum, 3),
    }


def _write_buildings(d: Path, site: Site, parts: list[Part], datum: float) -> None:
    rows = []
    for p in parts:
        v, f = prism(p.poly, p.ground - SINK_M - datum, p.top - datum)
        rows.append(
            {
                "id": p.id,
                "bld": p.bld,
                **p.props,
                "ground": round(p.ground - datum, 3),
                "top": round(p.top - datum, 3),
                "v": v,
                "f": f,
            }
        )
    _write_json(d / "buildings.json", {"parts": rows})
    targets, exclude = resolve_targets(site, parts)
    for t in targets:
        if "anchor" in t:
            t["anchor"][2] = round(t["anchor"][2] - datum, 3)
    (d / "targets.json").write_text(
        json.dumps({"targets": targets, "exclude": exclude}, indent=2) + "\n"
    )


def _fetch_layer(
    layer: str, site: Site, d: Path, terrain: Terrain, datum: float
) -> str:
    if layer == "ortho":
        fetch_ortho(site, d / "ortho.jpg")
        _record_source(d, "ortho", "USGS Imagery Only", ORTHO_URL, PUBLIC_DOMAIN)
        return "2048x2048"
    if layer == "buildings":
        if site.source == "boston":
            parts, skipped = fetch_boston_buildings(site, terrain)
            label, url, lic = "boston", BOSTON_BLD_URL, PDDL
            summary = f"{len(parts)} parts, {skipped} skipped"
        else:
            parts, label = fetch_osm_buildings(site, terrain)
            url = ESRI_OSM_URL if label == "esri-osm" else OVERPASS_URLS[0]
            lic = ODBL
            summary = f"{len(parts)} parts ({label})"
        if not parts:
            raise RuntimeError("no buildings in the square")
        _write_buildings(d, site, parts, datum)
        _record_source(d, "buildings", label, url, lic)
        return summary
    if layer == "trees":
        if site.source == "boston":
            trees = fetch_boston_trees(site, terrain)
            url, lic = BOSTON_TREES_URL, PDDL
        else:
            trees = fetch_osm_trees(site, terrain)
            url, lic = OVERPASS_URLS[0], ODBL
        sizes = [tree_size(t.dbh_in) for t in trees]
        _write_json(
            d / "trees.json",
            {
                "xyz": [
                    [round(t.x, 2), round(t.y, 2), round(t.ground - datum, 3)]
                    for t in trees
                ],
                "tree_h": [round(h, 2) for h, _ in sizes],
                "crown_r": [round(r, 2) for _, r in sizes],
            },
        )
        _record_source(d, "trees", site.source, url, lic)
        return f"{len(trees)} trees"
    raise ValueError(f"unknown layer {layer!r}")


def fetch(model, only: set[str]) -> dict[str, str]:
    """Fetch the layers in `only` into model.path/data; {layer: summary}. A failed layer's
    summary starts with 'failed:' and its existing file is left as it was."""
    site = site_from_config(model.config)
    d = model.path / "data"
    d.mkdir(exist_ok=True)
    results: dict[str, str] = {}
    loaded = None
    if "terrain" in only:
        try:
            terrain = fetch_terrain(site)
            datum = math.floor(float(terrain.z.min())) - DATUM_MARGIN_M
            _write_json(
                d / "terrain.json",
                {
                    "x0": terrain.x0,
                    "y0": terrain.y0,
                    "step": terrain.step,
                    "nx": terrain.nx,
                    "ny": terrain.ny,
                    "z": [round(float(v), 3) for v in (terrain.z - datum).ravel()],
                },
            )
            (d / "site.json").write_text(
                json.dumps(_site_json(site, terrain, datum), indent=2) + "\n"
            )
            _record_source(d, "terrain", "USGS 3DEP", DEM_URL, PUBLIC_DOMAIN)
            results["terrain"] = (
                f"{terrain.nx}x{terrain.ny}, z {terrain.z.min():.1f}..{terrain.z.max():.1f} m NAVD88"
            )
            loaded = (terrain, datum)
        except RuntimeError as e:
            results["terrain"] = f"failed: {e}"
    if loaded is None:
        loaded = _load_terrain(d)
    for layer in LAYERS[1:]:
        if layer not in only:
            continue
        if loaded is None:
            results[layer] = (
                f"failed: needs terrain: run blend context fetch {model.name} --only terrain"
            )
            continue
        try:
            results[layer] = _fetch_layer(layer, site, d, *loaded)
        except RuntimeError as e:
            results[layer] = f"failed: {e}"
    return results


# --- custom points ------------------------------------------------------------


def read_points_csv(path: Path, site: Site, terrain: Terrain, datum_m: float) -> dict:
    """CSV -> {"xyz", "attrs", "skipped", "outside"}; lon,lat (WGS84, z NAVD88 m) or
    x,y (local m, model z). Missing z puts the point on the ground."""
    with path.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"{path.name}: no rows")
    cols = {k.strip().lower(): k for k in rows[0]}
    if "lon" in cols and "lat" in cols:
        tf = wgs_to_local(site)
        xy = [tf.transform(float(r[cols["lon"]]), float(r[cols["lat"]])) for r in rows]
        geo, used = True, {"lon", "lat", "z"}
    elif "x" in cols and "y" in cols:
        xy = [(float(r[cols["x"]]), float(r[cols["y"]])) for r in rows]
        geo, used = False, {"x", "y", "z"}
    else:
        raise ValueError("CSV needs lon,lat or x,y columns")
    xyz = []
    for r, (x, y) in zip(rows, xy):
        zv = _float(r[cols["z"]]) if "z" in cols else None
        if zv is None:
            z = terrain.sample(x, y) - datum_m
        else:
            z = zv - datum_m if geo else zv
        xyz.append([round(x, 3), round(y, 3), round(z, 3)])
    attrs, skipped = {}, []
    for low, col in cols.items():
        if low in used:
            continue
        values = [_float(r[col]) for r in rows]
        if any(v is None for v in values):
            skipped.append(col)
        else:
            attrs[col] = values
    outside = sum(not inside(site, x, y) for x, y, _ in xyz)
    return {"xyz": xyz, "attrs": attrs, "skipped": skipped, "outside": outside}


def write_points(model, csv_path: Path, name: str) -> dict:
    site = site_from_config(model.config)
    d = model.path / "data"
    loaded = _load_terrain(d)
    if loaded is None:
        raise ValueError(
            f"needs terrain: run blend context fetch {model.name} --only terrain"
        )
    pts = read_points_csv(csv_path, site, *loaded)
    _write_json(
        d / "points" / f"{name}.json",
        {"name": name, "xyz": pts["xyz"], "attrs": pts["attrs"]},
    )
    return pts

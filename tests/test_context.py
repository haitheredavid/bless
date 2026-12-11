import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Polygon, box

from blend import context as ctx

FIX = Path(__file__).parent / "fixtures" / "context"
SITE = {"lon": -71.0985, "lat": 42.3469}


def _site(**kw) -> ctx.Site:
    return ctx.site_from_config({"site": {**SITE, **kw}})


def _flat(z: float = 5.0, size: float = 1200.0) -> ctx.Terrain:
    return ctx.Terrain(-size / 2, -size / 2, size, 2, 2, np.full((2, 2), z))


def test_site_defaults_and_errors():
    s = _site()
    assert (s.size, s.grid, s.source, s.context, s.targets) == (
        1200,
        5,
        "boston",
        "data",
        [],
    )
    with pytest.raises(ValueError, match=r"\[site\] lon"):
        ctx.site_from_config({"site": {"lat": 42.0}})
    with pytest.raises(ValueError, match=r"\[site\] source"):
        _site(source="bing")
    with pytest.raises(ValueError, match=r"\[\[site.target\]\] #1"):
        _site(target=[{"name": "X", "kind": "building"}])
    sign = _site(
        target=[{"name": "S", "kind": "sign", "bld_id": "B1", "width": 2, "height": 3}]
    )
    assert sign.targets[0]["depth"] == 1.0


def test_local_crs():
    s = _site()
    tf = ctx.wgs_to_local(s)
    x, y = tf.transform(s.lon, s.lat)
    assert abs(x) < 1e-6 and abs(y) < 1e-6
    _, y = tf.transform(s.lon, s.lat + 0.009)
    assert abs(y - 1000) < 2
    assert ctx.utm_epsg(s.lon, s.lat) == 32619
    assert ctx.utm_epsg(151.2, -33.9) == 32756


def test_prism_with_hole_is_closed():
    poly = box(0, 0, 10, 10).difference(box(3, 3, 6, 6))
    verts, faces = ctx.prism(poly, 0, 10)
    v = np.asarray(verts, dtype=float)
    edges = Counter()
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            edges[frozenset((a, b))] += 1
    assert set(edges.values()) == {2}
    vol = 0.0
    for f in faces:
        for k in range(1, len(f) - 1):
            vol += np.dot(v[f[0]], np.cross(v[f[k]], v[f[k + 1]])) / 6
    assert abs(vol - 910) < 1e-6
    tops = [f for f in faces if len(f) == 3 and all(v[i, 2] == 10 for i in f)]
    assert tops
    for f in tops:
        n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        assert n[2] > 0


def test_osm_height():
    assert ctx.osm_height({"height": "12 m"}) == 12
    assert ctx.osm_height({"building:levels": "4"}) == pytest.approx(12.8)
    assert ctx.osm_height({}) == 10


def test_osm_polygons_fixture():
    elements = json.loads((FIX / "overpass.json").read_text())["elements"]
    polys = ctx.osm_polygons(elements)
    assert len(polys) == 2
    rel = next(p for pid, p, _ in polys if pid.startswith("r"))
    assert len(rel.interiors) == 1


def test_osm_from_esri_fixture():
    features = json.loads((FIX / "esri_osm.geojson").read_text())["features"]
    rows = ctx.osm_from_esri(features)
    assert [r[0] for r in rows] == ["o123456", "o789012"]
    assert [ctx.osm_height(r[2]) for r in rows] == pytest.approx([30.5, 12.8])


def test_osm_falls_back_to_overpass(monkeypatch):
    def boom(_site):
        raise RuntimeError("down")

    elements = json.loads((FIX / "overpass.json").read_text())["elements"]
    monkeypatch.setattr(ctx, "fetch_esri_osm", boom)
    monkeypatch.setattr(ctx, "fetch_overpass_buildings", lambda _site: elements)
    parts, endpoint = ctx.fetch_osm_buildings(_site(), _flat())
    assert endpoint == "overpass"
    assert len(parts) == 2
    assert sorted(p.top - p.ground for p in parts) == pytest.approx([12.8, 20.0])


def test_tree_size():
    assert ctx.tree_size(None) == ctx.tree_size(6.0)
    assert ctx.tree_size(100) == (25, 9)


def test_terrain_sample():
    t = ctx.Terrain(0, 0, 1, 2, 2, np.array([[0.0, 1.0], [2.0, 3.0]]))
    assert t.sample(0.5, 0.5) == pytest.approx(1.5)
    assert t.sample(-5, -5) == 0
    assert t.sample(9, 9) == 3


def test_read_points_csv():
    s, t = _site(), _flat(5.0)
    geo = ctx.read_points_csv(FIX / "points_wgs84.csv", s, t, -10.0)
    assert geo["xyz"][0] == pytest.approx([0, 0, 30])
    assert abs(geo["xyz"][2][1] - 1000) < 2
    assert geo["xyz"][2][2] == pytest.approx(15)  # ground 5 - datum -10
    assert geo["attrs"] == {"score": [1.5, 2.0, 3.0]}
    assert geo["skipped"] == ["label"]
    local = ctx.read_points_csv(FIX / "points_local.csv", s, t, -10.0)
    assert [p[2] for p in local["xyz"]] == pytest.approx([15, 15, 15])
    assert local["xyz"][1][:2] == [10, 5]


def test_read_points_csv_needs_columns(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError, match="lon,lat or x,y"):
        ctx.read_points_csv(bad, _site(), _flat(), 0.0)


def test_resolve_targets():
    s = _site(
        target=[
            {"name": "Sign", "kind": "sign", "bld_id": "B2", "width": 4, "height": 4},
            {
                "name": "Park",
                "kind": "building",
                "lon": SITE["lon"],
                "lat": SITE["lat"],
            },
            {"name": "Nope", "kind": "building", "bld_id": "B9"},
        ]
    )
    parts = [
        ctx.Part("p1", "B1", box(-10, -10, 10, 10), 5, 20),
        ctx.Part("p1b", "B1", box(10, -10, 15, 10), 6, 30),
        ctx.Part("p2", "B2", Polygon([(100, 100), (110, 100), (110, 110)]), 5, 40),
    ]
    targets, exclude = ctx.resolve_targets(s, parts)
    assert [t["name"] for t in targets] == ["Sign", "Park"]
    assert targets[0]["anchor"][2] == 40
    assert targets[1]["height"] == 25
    assert exclude == ["B1"]


def test_prism_no_degenerate_caps():
    # (5, 0.001) snaps onto the bottom edge: it must be dropped, not triangulated
    poly = Polygon([(0, 0), (5, 0.001), (10, 0), (10, 10), (0, 10)])
    verts, faces = ctx.prism(poly, 0, 3)
    v = np.asarray(verts, dtype=float)
    for f in faces:
        if len(f) == 3:
            assert np.linalg.norm(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])) > 1e-6
    assert len(verts) == 8

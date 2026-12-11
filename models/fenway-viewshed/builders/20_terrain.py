# Ground: CTX_Terrain from data/terrain.json (data), CTX_Ground_Hand quad for tracing (hand).
import vs

site = vs.data("site.json") or {}
size = float(vs.site().get("size", 1200))
if vs.wants_data() and (t := vs.data("terrain.json")):
    nx, ny, step, x0, y0, z = t["nx"], t["ny"], t["step"], t["x0"], t["y0"], t["z"]
    verts = [
        (x0 + i * step, y0 + j * step, z[j * nx + i])
        for j in range(ny)
        for i in range(nx)
    ]
    faces = [
        (j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
        for j in range(ny - 1)
        for i in range(nx - 1)
    ]
    obj = vs.mesh_object("CTX_Terrain", verts, faces, vs.layer("BLK_Terrain_Data"))
    span = (nx - 1) * step
    uv = obj.data.uv_layers.new(name="UVMap")
    co = [verts[li.vertex_index] for li in obj.data.loops]
    uv.data.foreach_set(
        "uv", [c for x, y, _ in co for c in ((x - x0) / span, (y - y0) / span)]
    )
    obj.data.materials.append(vs.mat("VS_Terrain"))
if vs.wants_hand():
    h, z = size / 2, site.get("ground_origin_z", 0.0)
    obj = vs.mesh_object(
        "CTX_Ground_Hand",
        [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)],
        [(0, 1, 2, 3)],
        vs.layer("BLK_Terrain_Hand"),
    )
    uv = obj.data.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    obj.data.materials.append(vs.mat("VS_Terrain"))

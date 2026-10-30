# MCP modeling loop

The base loop for building a model in a live Blender through blender-mcp: small logged steps, look once per step, promote the result into builders/. The operating rules (connect, step size, co-editing, recovery) live in `.context/blender-mcp-guide.md`; this doc is the technique.

## When to use
- Every session. Other workflows plug into step 3.

## Steps
1. `just open <model>` (or `just new`): the add-on bridge starts on port 9876. Only one Blender may own the port; close others first or you'll model into the wrong file.
2. `get_addon_status`, then `get_scene_info`: confirm the right file is open (`bpy.data.filepath`) and the Model / Control / Work / Notes / Ref collections exist.
3. Build in small `execute_blender_code` steps (one part, node group or modifier change at a time). User-shapeable inputs go in **Control**; procedural results in **Model**; cutters, helpers and blockouts in **Work**; references in **Ref**.
4. `look` after every meaningful step. Use a small `max_size` (~512) for routine checks and go bigger only for detail review.
5. Log each model-changing step: `uv run blend step <m> <slug> --intent "..." --code-file <f>`. The log keeps every layer of iteration.
6. At `/wrap`, promote the steps that define the model into `builders/NN_<part>.py`, so `build_all.py` can rebuild it from scratch. Explorations stay in the log only.
7. `bpy.ops.wm.save_mainfile()` before any `just` command, since the headless scripts read the file from disk.
8. `just check <m>` → fix → `just render <m>`.

## bpy
```python
# rebuild everything from builders/ (model.blend open)
exec(
    open(bpy.path.abspath("//builders/build_all.py")).read(), {"__name__": "build_all"}
)

# shader nodes: find by type, never by name (names are localized)
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

# enums: read valid identifiers instead of hardcoding
[i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
```

## Gotchas
- Material colours go on shader node inputs. `material.diffuse_color` only affects the solid viewport.
- `scene.render.engine` under-reports its options. Assign inside `try/except TypeError`; the error message lists the valid engines.
- Imported or generated assets (`import_asset`, `generate_3d`) arrive at arbitrary scale. Size them from the reported `world_bounding_box` and put them on the ground.
- Python state persists between `execute_blender_code` calls. `kit` modules are reloaded by `build_all.py`, but ad-hoc imports are not, so reload them yourself.
- **Session-local modules** (e.g. `builders/frame_geo.py`, shared by the NN builders and `explore.py`): add `Path(__file__).parent` to sys.path and `importlib.reload` the module in each builder.
- **mm models.** 1 BU = 1 mm, so anything sized in BU for metres breaks:
  - Viewport clip end (fixed in `setup_scene.py` for new models; set it yourself in older files).
  - Camera `clip_end`.
  - Studio light scaling (fixed in `render_studio.py`).
- **Builders that touch Ref (or other collections)** must clear their own objects. `build_all` only clears Model and Work.
- **Dark print-colour materials read as black blobs** in `look` and studio renders. Use a mid-tone display colour and record the real filament colour in notes.
- **Put constraints in the builder as asserts** (min wall, envelope, skin over holes). Bad params then fail loudly on rebuild. For requirements from the brief, use `builders/checks.py`, which runs after params in `build_all`.
- **MCP calls time out at 30 s; the call keeps running in Blender.** Re-query the state, don't re-run the call. Anything heavy goes through `just build <m>` (headless, no timeout), then File > Revert in the open Blender. Promote steps into builders as soon as they work, so a rebuild never depends on scratch scripts.
- **`look` in mm files:** `distance` is in model units, so 1 = 1 mm, not metres. A head ~250 mm across frames at `distance` 420-520; values under 1 put the eye inside the model. `target=[...]` also frames close-ups.
- **Speed up a slow viewport loop by splitting the GN tree per part** (a rig group feeding part groups that each carry only their own inputs), so an edit re-evaluates only what uses it. See `sdf-organic-blend.md`.
- **Profile before optimising.** Point the group output at each stage's node (by label), `update_tag()` the object, and time `view_layer.update()`, one stage per MCP call. On cerberus-snarl the 0.3 mm min-wall trim was 5.9 of 9.2 s.
- **Preview vs final params:** gate expensive finishing stages behind a BOOL input and a GEOMETRY Switch node. GN evaluates lazily, so the off branch costs nothing.
  - Put the cheap values in `[variants.preview]` and use `params.apply("preview")` while sculpting. Base stays final for checks, views and build.
  - On cerberus-snarl a mask step went from 10.4 s to 3.0 s.
- **Cache static inputs on their own object.** Offsets of a fixed proxy recomputed inside the part's tree cost 1.3 s per step. Moved into a Work object read through Object Info, Blender evaluates them once and keeps them until their own inputs change (3.0 → 1.15 s). The params keys are shared, so one value drives both objects.
- **Display modes instead of fighting the depsgraph:** `show("head" | "mask" | "print")` toggles `hide_viewport` and the modifier's `show_viewport`. A hidden object with its modifier off isn't evaluated, so shaping curves on the head alone is a 1.1 s loop.
- **Bake for headless renders.** A heavy live modifier gets the headless studio render killed for memory (exit −9). Freeze it into `Print` (`bpy.data.meshes.new_from_object`), save with the live modifier off, and set `[render] collection = "Print"`. Render, views and turntable then use the bake: 5 shots in 17 s. `blend variants` always renders Model, because variants set live params.
- **Adding an input to an existing group leaves the modifier's value at 0/False,** not the socket default (Jaw Line, Vision angles and Min Wall Pass all came up 0). Run `params.apply` after every group rebuild that adds inputs.
- **Eval cells time out at 30 s too, and the kernel's globals can be lost.** Keep helper definitions in a small cell you can re-run.
- **Agent and Blender on different machines** (agent in a container, Blender on the Mac): the repo is shared, the rest isn't.
  - `look` with an add-on behind protocol 15 writes its screenshot to the Mac's `/tmp`, which the agent can't read. Render instead: a temporary ortho camera + Workbench into `models/<m>/out/*.png`, then read the file; remove the camera after.
  - Files outside the repo (a Desktop screenshot): copy them into `out/` with Blender's Python (`shutil.copy`).
  - Headless `just` recipes need the Mac's Blender: launch them from Blender's Python with `subprocess.Popen([... 'just', r, m], cwd=repo, stdin=subprocess.DEVNULL, start_new_session=True)`, a PATH including `/opt/homebrew/bin` and `~/.local/bin`, and stdout to a log in `out/`; poll the log. Save first. Without `stdin=DEVNULL` every child Python dies at startup (`init_sys_streams: Bad file descriptor`).
- **Rendering a live heavy GN object times out** (it re-evaluates in the render depsgraph). Bake first (`bake_print()` reuses the evaluated mesh) and render the bake.

## Models
- witch-frame (2026-10-10): first session; added the mm-unit, session-module and builder-assert notes.
- cerberus-mask (2026-10-26): MCP timeouts led to `blend build` (headless, `--allow-fail`), `checks.py`, and the mm `look` framing note.
- cerberus-snarl (2026-10-30): profiling, preview variant + lazy Switch, a cached static-input object, display modes, and baked headless renders (`[render] collection`, `blend views --collection`). The `look` distance note corrected.
- cerberus-snarl (2026-10-30, strap-print): agent in a container with Blender on the Mac: Workbench renders into `out/` for `look`, `just` launched through Blender's Python.

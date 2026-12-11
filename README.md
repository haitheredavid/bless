# bless

![bless: vibe shitty models, a hatched, badly triangulated cube in bauhaus poster style](docs/hero.svg)

Spin the models in 3D: **[haitheredavid.github.io/bless](https://haitheredavid.github.io/bless/)**

## what

I originally learned to model in rhino, but I never upgraded from rhino 7, and apparently they stopped supporting it on newer macOS with non-intel chips. So I moved over to Blender, because it works and it's free. But I really don't want to learn another modeling tool and all the stupid fucking buttons I'd need to dance around. In comes claudia and [blender-mcp](https://github.com/ahujasid/blender-mcp).

So, here's what this fucking thing does right now:

- **Vibe modeling, but parametric.** Models are built with Geometry Nodes driven by `Control` curves. You can grab those and drag them around by hand without the whole thing exploding. Usually.
- **Short sessions, long models.** Each model lives in `models/<name>/` and gets worked on over a bunch of short sittings. Every step is logged, so future me can figure out what the fuck past me was thinking.
- **Checkpoints.** Versions get published to [Speckle](https://speckle.systems), so there's a history that isn't just `model_final_FINAL_v3.blend`.
- **Lessons learned.** When a technique works, it gets written up in [`workflows/`](workflows/) so neither of us has to rediscover it next week.
- **Hand it to someone else.** A model can boil down to one panel of plain settings (size, box depth, letter weight) and a lit stage with cameras built into the `.blend`, so someone who's never opened Blender can drag sliders and hit F12. The printable parts quietly follow along. [`art-dealers-logo`](models/art-dealers-logo/brief.md) did this for my in-laws' gallery logo.

Agent context lives in [`AGENTS.md`](AGENTS.md) and [`.context/`](.context/). When something needs to exist in real life, its sibling [bambi](https://github.com/haitheredavid/bambi) takes over and prints it.

## how

### setup

macOS again. You'll need Blender, [mise](https://mise.jdx.dev) (pins uv, node and pnpm, and runs the tasks) and ffmpeg (for turntables):

```sh
brew install --cask blender
brew install mise ffmpeg git-lfs
git lfs install
mise install
mise run setup
```

`mise run addon` installs or updates the MCP for Blender add-on (`uvx mcp-for-blender install-addon`). Restart Blender afterwards, because of course. The MCP server itself is wired up in `.mcp.json`.

### the agentic spice

In Claude Code (omp: `/new-model`, `/work`, `/checkpoint`, `/wrap`, symlinked from `.omp/commands/`):

- `/model <idea>`: plan a new model and create `models/<slug>/`
- `/session <model> [goal]`: one short sitting. It loads the brief, params and recent steps, models live in Blender, and logs each step
- `/checkpoint [msg]`: publish a Speckle version of whatever state it's in
- `/wrap`: promote steps into builders, then check, export and render. It also distills `workflows/`, checkpoints and offers a commit. Basically cleaning up after the party

bambi is enabled here as a Claude Code plugin; omp loads its skills from the sibling `../bambi` checkout via `.omp/config.yml` and needs `uv tool install --editable ../bambi` for the CLI. `mise run print-pack <model>` writes a print pack and `/bambi:print models/<model>` (omp: `/skill:print models/<model>`) takes it from there. See [`workflows/print-handoff.md`](workflows/print-handoff.md).

### tasks

`mise.toml` wraps the common commands; `mise run <task> [args]` runs one:

```sh
mise tasks                     # list tasks
mise run new teapot            # new model + model.blend (metres; --unit mm for small parts), opened in Blender
mise run session teapot spout  # start a session note
mise run history teapot        # step timeline across sessions
mise run check teapot          # mesh health: loose geo, degenerate faces, flipped normals, transforms
mise run export teapot         # Model collection -> exports/*.glb (fbx/obj via [export] or --formats)
mise run render teapot         # studio render -> render.png + gallery below
mise run views teapot          # [[views]] shots -> out/views/
mise run turntable teapot      # 360° mp4 + gif in out/
mise run workflows             # workflow docs and the models that use them
```

## models

Every `mise run render` drops a fresh tile here. Click one for its brief; hover for what the hell it's supposed to be.

<!-- gallery:start -->
<p align="center">
<a href="models/fenway-viewshed/brief.md"><img src="docs/gallery/fenway-viewshed.png" width="24%" alt="fenway-viewshed" title="Fenway (Boston) viewshed base: layered blockers (terrain, buildings, foliage), landmark targets, a design massing on a user-placed site, and observer/target/custom point sets; built from public GIS data or by hand."></a>
<a href="models/joinery-sampler/brief.md"><img src="docs/gallery/joinery-sampler.png" width="24%" alt="joinery-sampler" title="PETG reference set of common FDM joints (interlocking, pins &amp; tenons, snap &amp; twist): each joint is a matched pair of labelled 18 mm bars, one nominal A against three B&#x27;s swept over clearance, generated by a reusable joint library (lib/patterns/joints) that later models reuse."></a>
<a href="models/art-dealers-logo/brief.md"><img src="docs/gallery/art-dealers-logo.png" width="24%" alt="art-dealers-logo" title="150 mm two-colour desk block of the Art Dealers Galeria logo, printed as one part on the P1S: an open black tray (3 mm floor, 4 mm rim, 15 mm tall) with the white logo standing inside up to the rim top; the &#x27;Dealers&#x27; letters are knocked out through the white box to the black floor."></a>
<a href="models/witch-frame/brief.md"><img src="docs/gallery/witch-frame.png" width="24%" alt="witch-frame" title="3D-printable shadow-box frame for a 9x12in witch illustration: concave bat-wing sides with flared corner tips, a face sloping from a thin outer edge into a deep sightwell, and a rabbet with snap-in flex prongs for the art stack."></a>
</p>
<!-- gallery:end -->

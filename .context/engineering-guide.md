# Engineering Guide

## Commands

`mise.toml` pins tools (uv, node, pnpm) and wraps the common commands as tasks; `mise tasks` lists them, `mise run <task> [args]` runs one (extra args go to the end of the command). The CLI is `uv run blend ...`.

- `mise run ci` - ruff check + format check + pytest.
- `mise run fmt` - auto-fix lint and format.
- `mise run open <m>` - open a model's `.blend` (MCP bridge auto-starts).
- `mise run check|export|render|views|turntable <m>` - headless runs against the saved file.
- `mise run wrap <m>` - check, export, render.
- `mise run site-export <m>`, `mise run site-dev`, `mise run site-build` - the Pages gallery (see `workflows/web-demo.md`).

## Code areas

- **`src/blend/`**: host-side Python 3.13, typer CLI. It never imports bpy. It shells out to Blender through `blend.blender`.
- **`blender_scripts/`**: runs inside Blender as `blender -b file.blend -P script.py -- --result out.json ...`.
  - bpy/bmesh only; never import `blend`. They may import `lib/kit` and `lib/patterns` (bpy-only) by putting `lib/` on `sys.path`.
  - Each script takes `--result` and writes JSON there. `_common.py` holds the shared arg and collection helpers.
- **`lib/kit/`, `lib/patterns/`**: bpy helpers imported by builders and by live MCP code once `lib/` is on `sys.path`. Keep functions small, named by what they build, and idempotent where possible.
- **`lib/cmdline/`**: Blender side of `blend repl` (`src/blend/repl.py`, `src/blend/bridge.py`): command functions and the persistent-namespace runner, called through the blender-mcp socket. Host-side parsing is tested in `tests/test_repl.py`.
- **`site/`**: the Pages gallery (Vite + React + TypeScript + React-Three-Fiber, pnpm). It reads `public/models.json` and the model files that `blend site` (`src/blend/site.py`) copies in; both are gitignored. `.github/workflows/pages.yml` builds and deploys it with base `/<repo name>/`.
- **Builders** (`models/<m>/builders/`): model-specific; promote generic helpers into `lib/`.

## Python style

- ruff for lint and format. Type hints on public functions.
- ty for type checking (`uv run ty check`, not part of `mise run ci`). Dev group carries `fake-bpy-module-5.2` stubs, and `[tool.ty.environment] extra-paths` puts `lib/` and `blender_scripts/` on the import path.
- omp language servers: ty + ruff (from `.venv`), marksman, and the built-in `typescript-native` for `site/`. `.omp/lsp.json` disables pyright, basedpyright and pylsp so ty is the only Python type server, and runs `typescript-native` from `site/node_modules/.bin/tsc` (TypeScript 7, `pnpm install` in `site/` first), rooted on `site/tsconfig.json`.
- `@dataclass` for internal structures; `pydantic-settings` for config (`blend.config`).
- Validate config early and raise a `ValueError` naming the toml key (see `Model.views()`).
- Edit toml in place with `set_field` so comments survive; parse the result before writing.

## Tests

- pytest in `tests/`. Cover config parsing, path logic, the step log, and anything host-side.
- Tests never launch Blender. Blender-side behavior is verified live through MCP or by running the headless command by hand.

## Binaries and LFS

- Images, `*.glb|fbx|obj|3mf`, video and gif live in Git LFS (`.gitattributes`). Fresh clones need `git lfs install`.
- `*.blend` and `*.stl` are gitignored and live only on the working machine: `model.blend` (with its user-owned Control) and print-pack STLs are not versioned, so a fresh clone has builders, toml and docs but no `.blend`. Back them up yourself.
- `models/*/out/` and `*.blend1` are gitignored.

## Search scope

Exclude `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `models/*/out/`, and binaries when grepping.

## Safety

- Never read or print `.env` values or Speckle credentials.
- Commit only when the user asks. Branch first if on `main`.
- Preserve unrelated dirty work; never revert files you did not change.

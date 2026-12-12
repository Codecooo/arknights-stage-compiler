# Arknights Stage Data Compiler

An offline UV-managed compiler that reads a local
[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)
checkout and emits a versioned JSON dataset for DrDoctor.

The compiler describes stage metadata and battle environments. It does not
create or simulate deployment plans.

## Prerequisites

- Python 3.14
- `uv`
- A local, unmodified ArknightsGameData checkout

The expected source layout is:

```text
<game-data-root>/
  zh_CN/gamedata/excel/stage_table.json
  zh_CN/gamedata/levels/
  zh_CN/gamedata/levels/enemydata/enemy_database.json
```

The repository also accepts a root directly containing `gamedata/` for fixture
and alternate-layout use.

## Install

```bash
uv sync
```

## Compile stages

Compile every eligible stage:

```bash
uv run arknights-stage-compiler compile \
  --source /path/to/ArknightsGameData \
  --output output
```

Compile one stage for quick iteration:

```bash
uv run arknights-stage-compiler compile \
  --source /path/to/ArknightsGameData \
  --output output \
  --stage main_00-01
```

The source and output paths can also be configured with environment variables:

```bash
export ARKNIGHTS_GAME_DATA=/path/to/ArknightsGameData
export ARKNIGHTS_STAGE_OUTPUT=output
uv run arknights-stage-compiler compile
```

## Output

```text
output/
  manifest.json
  stages/
    <stage-id>.json
```

Each stage JSON contains a `schema_version`, normalized metadata, battle rules,
map data, routes, waves, enemy references, restrictions, and explicitly marked
unsupported raw mechanic data.

The manifest contains:

- normalized schema version;
- compiler version;
- local source Git revision when available;
- every considered stage;
- status, relative output path, SHA-256, and diagnostics.

## Status meanings

- `complete`: parsed and normalized without recorded semantic diagnostics;
- `partial`: exported with raw or partially understood mechanics/diagnostics;
- `unsupported`: a mechanic is not safely supported (reserved for future use);
- `skipped`: story-only or metadata-only stage, or a missing battle level;
- `failed`: invalid metadata, missing source structure, or parse failure.

Compilation continues across per-stage issues. The CLI exits non-zero when a
stage is `failed` or `unsupported`.

## Tests

```bash
uv run pytest
uv run ruff check src tests
uv run ruff format --check src tests
```

Tests use small temporary fixtures and do not require the complete game-data
checkout.

## Data provenance and limitations

The compiler is designed for an external
`Kengxxiao/ArknightsGameData` checkout. Do not copy, commit, or redistribute
the upstream checkout into this repository. Existing upstream license and
attribution notices must remain with the source.

The external checkout is intentionally ignored by Git. Generated `output/`
content is also ignored.

Some battle mechanics remain only partially interpreted. 
Global buffs, branches, predefines, and some presentation/client fields
are preserved as raw data or diagnostics instead of silently discarded or
inventing game semantics.
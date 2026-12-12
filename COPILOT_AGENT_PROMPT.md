# GitHub Copilot Agent Task — Finish the Arknights Stage Data Compiler

You are working inside my existing UV-managed Python project. Your task is to **implement the compiler**, not just review it or propose an architecture.

First read the repository-root `AGENTS.md` completely and follow it. Then inspect the actual project and current working tree before editing anything.

## Goal

Finish an offline Python CLI that consumes a local checkout of `Kengxxiao/ArknightsGameData` and compiles its stage metadata, individual level definitions, and relevant enemy information into a small, stable, versioned JSON dataset for **Arknights Tactical Hub**.

Tactical Hub is intended to be a community stage viewer and deployment-plan planner. The compiled dataset describes the stage environment (metadata, map, routes, waves, enemy references, rules, and relevant restrictions). Users' deployment plans will be created and stored separately by the future application/backend. Do not implement plan creation, a backend, Flutter UI, game simulation, or pathfinding in this compiler.

## Important repository context

The supplied code currently has:

- `source/repository.py` with `SourceRepository` loading `stage_table.json`, `enemy_database.json`, and individual level files;
- `models/source/source_stage_metadata.py` with `SourceStageMetadata` and supporting source models;
- `models/source/source_level.py` with `SourceLevel`, map/tile, route/checkpoint, wave/action, rune, enemy-reference, and predefined-data models;
- `models/source/source_enemy.py` with a currently minimal `SourceEnemy` model;
- incomplete `models/normalized/stage_metadata.py`, `models/normalized/level.py`, and `models/normalized/enemy.py`.

The current normalized models are not yet a clean application schema. In particular, `models/normalized/level.py` currently duplicates several source structures and even retains names like `SourceMapTile` and `SourceLevelRoute`. Correct this rather than extending the duplication. The current normalized metadata has `extra_condition` and `extra_info` typed as strings; confirm their real intended use and either model them meaningfully or exclude them from the first schema.

The code snapshot I supplied intentionally excludes the actual game-data checkout and may exclude the UV project root files. In the real workspace, inspect the existing `pyproject.toml`, `uv.lock`, README, CLI entry point, and tests. Do not replace the package layout or dependency configuration without a concrete reason.

The current repository implementation expects these source locations relative to the game-data repository root:

- `zh_CN/gamedata/excel/stage_table.json`
- `zh_CN/gamedata/levels/`
- `zh_CN/gamedata/levels/enemydata/enemy_database.json`

Verify that they match the actual local checkout. The game data is external: do not download/clone/vendor it and do not commit it.

## Work autonomously in this order

### 1. Inspect before changing

- Inspect all project files and the current Git diff/status. Preserve existing user work.
- Check the current `uv` scripts, dependencies, Python version, lint/test conventions, and package layout.
- Locate the local game-data checkout through existing configuration or conventions. If it exists, inspect actual examples: at least one ordinary main stage, one different activity/special stage, the stage-table entries that point to them, and the actual enemy database structure.
- Verify field presence, nullability, type variation, identifiers, and relationships from data. Do not infer undocumented meanings from field names alone.
- If the data checkout is unavailable, do not invent its schema or download it. Build a fixture-based vertical slice and make the source path configurable; clearly report the unverified parts.

### 2. Design only what is needed

Keep four boundaries clear:

1. source loading;
2. source-model parsing;
3. normalization/reference resolution;
4. validation and export.

Use the existing source models as the starting point. Fix inaccurate or overly rigid fields based on the real data. Avoid blanket defaults that hide missing fields. Preserve unknown source information or report it; never silently imply that unknown mechanics were understood.

Create normalized application models only where there is a meaningful transformation. They must not import classes from `models.source`. Do not create a field-for-field copy of the source JSON. Use a consistent output naming convention and document it.

A sensible first normalized stage shape is:

```text
Stage
├── schema_version
├── metadata
└── level
    ├── rules
    ├── map
    ├── routes
    ├── waves
    ├── enemy references / stage enemy data
    ├── modifiers (only when understood)
    └── restrictions (only when understood)
```

Keep the actual hierarchy as small as possible. The initial stage metadata should identify the stage and link it to its level. The level model should retain the information Tactical Hub needs to inspect the environment and author plans against it.

Prioritize:

- metadata: ID, type, difficulty, zone, code, name/description, level reference, useful stage relationships, and danger fields where available;
- level rules: operator limit, life points, initial/max DP and regeneration, plus other clearly relevant battle constraints;
- map: grid, tile definitions, buildability/passability/height/side masks, map/tile effects and restrictions;
- routes: full route/checkpoint instructions and ordering, not just coordinates;
- waves: wave → fragment → action hierarchy, delays, intervals, route references, spawn/randomization fields and branch relationships;
- enemies: real database references, levels, stage-specific overrides, and enough information for display.

Keep rewards, audio, camera, game-client presentation, and unrelated economy/progression details out of the first normalized contract unless you find a concrete requirement in the existing app design. Preserve or diagnose special mechanics such as branches, runes, global buffs, random groups, and predefines when they affect correctness. Do not write a simulator or pathfinder.

### 3. Implement the complete vertical slice

Implement a usable CLI using the project's existing conventions. At minimum support:

- `compile` for all eligible stages;
- a way to compile one stage by ID for quick iteration;
- configurable source and output directories (CLI arguments, with sensible existing config/env support if present);
- clear progress/summary and per-stage diagnostics;
- a versioned output manifest.

Prefer the standard library and dependencies already present. Do not add async/concurrency, a database, API service, or elaborate plugin architecture. Load shared stage metadata and enemy data once; process individual level files one at a time.

Write output similar to:

```text
output/
├── manifest.json
└── stages/
    ├── <stage-id>.json
    └── ...
```

The manifest should contain schema/compiler version, source revision if locally detectable, and per-stage output path/status/diagnostics. Use deterministic ordering/formatting where practical and write files safely. Never write into the source checkout.

Give each stage an explicit status such as complete, partial, unsupported, skipped, or failed (choose a smaller set if it is clearer, but define the meanings). A missing level for a metadata-only/story entry should be handled deliberately, not reported as a mysterious crash. Expected per-stage failures should not prevent all other stages from compiling; unexpected programming errors must remain visible rather than being swallowed by `except Exception`.

### 4. Validate real relationships

Implement validation only for relationships verified from the source. Likely candidates include:

- stage-table key vs embedded stage ID;
- safe `levelId` resolution beneath the configured levels directory;
- map matrix/tile indexing consistency once indexing semantics are confirmed;
- wave route indexes and action/enemy references once their semantics are confirmed;
- normalized IDs and manifest paths.

Unknown enum values should generally be preserved and reported, not rejected just because they are unfamiliar. Distinguish “JSON parsed” from “mechanic understood and safely represented.” Include stage ID and source filename in errors.

### 5. Add tests and docs

Add focused unit and end-to-end tests using small temporary fixture repositories. Tests must not require the complete Kengxxiao checkout. Cover repository loading/path traversal, source parsing, normalization, unresolved references/unsupported mechanics, manifest output, deterministic output, and one successful fixture compile.

Update the README with prerequisites, how to point at the external game-data checkout, compile-all and compile-one examples, output structure, status meanings, and source/data provenance notes.

Run actual project checks using `uv` (the existing commands, for example `uv run pytest` and configured Ruff commands). Do not claim tests passed unless you ran them.

## Scope and quality guardrails

- Do not stop after writing a plan; implement the compiler.
- Do not rewrite the entire project or move the package into a new layout.
- Do not replace existing dependencies or scripts without reason.
- Do not create many tiny modules just for architectural appearance.
- Do not flatten route/wave semantics or silently discard unknown mechanics.
- Do not assume all stage types share exactly the same data shape.
- Do not hard-code a sample stage ID.
- Do not bundle or commit upstream game data.
- Do not put user-authored deployment plans in the compiled stage dataset.
- Do not claim full stage support if some required battle structures remain uninterpreted.

## Final response required

When done, summarize:

1. what you implemented and the key files changed;
2. exact CLI commands to compile all stages and one stage;
3. output structure and manifest/status behavior;
4. tests and checks actually executed, with pass/fail results;
5. known limitations and anything you could not verify because the game-data checkout was unavailable or some mechanics remain unsupported.

Make sensible implementation decisions without waiting for approval, but be transparent about unresolved assumptions. The target is a reliable minimum viable compiler that can be extended—not a speculative full recreation of the game engine.

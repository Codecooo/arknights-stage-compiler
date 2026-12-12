# Agent Instructions — Arknights Stage Data Compiler

## 1. Product goal

This repository contains the **offline data compiler** for Arknights Tactical Hub. The compiler reads a local checkout of `Kengxxiao/ArknightsGameData`, interprets the relevant stage data, and emits a versioned, application-owned JSON dataset for the Tactical Hub API and Flutter client.

The downstream product is a community stage-planning application. It should help users:

- browse and identify stages;
- inspect stage maps, tiles, restrictions, enemy routes, waves, and relevant battle rules;
- create, share, and reuse community-authored deployment plans.

The compiler supplies the **stage environment and battle context**. It does not create, store, or simulate user plans.

### Explicit non-goals

Do not turn this into:

- a game simulator, pathfinder, or battle engine;
- a full recreation of Arknights' internal database;
- a game asset downloader or game-data mirror;
- an API server or Flutter application;
- a system that interprets every game mechanic before it can export useful stage data.

Prioritize a reliable, explainable end-to-end compiler over exhaustive support for every unusual stage mechanic.

## 2. Repository and current implementation context

The project uses a conventional **uv-managed Python project**. Preserve the repository's existing layout, package name, `pyproject.toml`, lockfile, Python version, scripts, and dependency choices. The Python import paths in the current code indicate the package name `arknights_stage_compiler`; inspect the actual repository before moving files or changing its layout.

The code supplied for the initial implementation currently contains these areas (the surrounding UV project files and local game-data checkout may not be included in a code snapshot):

```text
arknights_stage_compiler/
├── models/
│   ├── source/
│   │   ├── source_enemy.py
│   │   ├── source_level.py
│   │   └── source_stage_metadata.py
│   └── normalized/
│       ├── enemy.py
│       ├── level.py
│       └── stage_metadata.py
└── source/
    └── repository.py
```

Existing responsibilities:

- `source/repository.py` locates and loads JSON from the local game-data checkout.
- `models/source/` contains Pydantic representations of upstream JSON structures.
- `models/normalized/` is intended to contain the compiler's application-owned output schema, but it is currently incomplete and has some copied source structures.

Existing `SourceRepository` paths are:

- `zh_CN/gamedata/excel/stage_table.json`
- `zh_CN/gamedata/levels/`
- `zh_CN/gamedata/levels/enemydata/enemy_database.json`

Treat the current code as a starting point, not as proof that every source field or assumption is correct. Verify paths and structures against the actual local checkout when it is available.

## 3. Required first actions

Before substantial edits:

1. Inspect the complete repository, including `pyproject.toml`, `uv.lock`, README, source package, scripts/entry points, tests, and current Git changes.
2. Do not overwrite or discard pre-existing user changes. Do not reset the working tree.
3. Locate the local `ArknightsGameData` checkout using existing configuration, environment variables, CLI options, or repository conventions. Do not assume it is in a particular absolute directory.
4. Do **not** download, clone, copy into the repository, or commit the game-data checkout. The data is intentionally external and excluded from source control.
5. Inspect real examples from the local source before finalizing source-model requirements. At minimum, inspect one ordinary main-stage level and one structurally different activity/event or special stage, plus the relevant stage-table entries and enemy database shape.
6. If game data is not available, continue with the compiler architecture, tests using small local fixtures, and clear configuration/error messages. Do not invent source structures. State which integrations could not be verified.

Do not spend the task only writing a plan. After a short inspection, implement a working vertical slice and test it.

## 4. Data pipeline and boundaries

Keep a clear pipeline:

```text
Raw upstream JSON
    ↓
SourceRepository
    ↓
Source Pydantic models
    ↓
Parsing / reference resolution
    ↓
Application-owned normalized models
    ↓
Validation + diagnostics
    ↓
Versioned JSON files + manifest
```

### Source models

Source models describe the structure and meaning of upstream Kengxxiao JSON. They may use aliases matching upstream names (for example, `levelId`) and should not become the downstream public data contract.

Rules:

- Verify whether a source key is required, optional, or nullable from actual files. In Pydantic, `field: T | None` without a default is still a required key whose value may be null; use `= None` only when the key itself may be absent.
- Do not add fake defaults such as `0`, `False`, or `[]` merely to make validation pass. Only use defaults justified by observed source behavior or documented source semantics.
- Avoid typing important structures as `Any` indefinitely. Inspect `branches`, `enemies`, `blackboard`, `effects`, `globalBuffs`, predefines, and other relevant structures before modeling them.
- Unknown upstream fields must not be silently lost. Choose and document a deliberate policy: preserve them as extras/raw extension data, or report them through diagnostics. Do not let permissive parsing imply that the compiler fully understands a field.
- Keep source-specific names and values recognizable. Do not reinterpret undocumented enum values or bitmasks by guessing.
- Prefer shared source base classes/configuration over repeating identical Pydantic configuration on every model, where it improves maintainability without obscuring the source schema.

### Normalized models

Normalized models are the stable, application-owned contract consumed by the API and Flutter client.

Rules:

- Normalize only when it creates real value: combining data from multiple source files, converting identifiers or structures into an application-owned representation, resolving references, simplifying a source structure without losing required semantics, or removing irrelevant game-client data.
- Do not create a second model that is just a field-for-field copy of a source model with renamed attributes.
- Do not reuse source-model classes inside normalized models. The normalized package must not depend on `models.source` types.
- Use a consistent output naming convention. Prefer clear snake_case Python fields and a documented JSON convention. Do not carry source aliases into normalized models just because the source uses camelCase.
- Keep the exported schema language-neutral and versioned. Pydantic is an implementation detail; the JSON contract is for future API and Flutter consumers.
- Keep stage metadata, level definition, enemy definitions/references, and user-authored plans conceptually separate.
- Do not add user deployment plans to compiled stage files. Plans have a separate lifecycle and belong to the application/backend domain.
- Do not remove meaningful route, wave, tile, or spawn instructions merely to make the normalized schema smaller.

A reasonable initial conceptual shape is:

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
    ├── modifiers (optional / when understood)
    └── restrictions (optional)
```

This is a direction, not a mandate to create a large class hierarchy immediately. Choose the smallest model structure that supports the compiler's actual output.

## 5. Product-relevant data priorities

### Stage metadata (`stage_table.json`)

Prioritize data that identifies, categorizes, and links stages:

- stage ID, stage type, difficulty, zone ID;
- display code, name, and description when present;
- `levelId` reference;
- relationships such as hard-stage/main-stage IDs when present and useful;
- danger/risk fields when present;
- progression/unlock information only if it can be represented correctly and is useful to the client.

Rewards, progression, presentation, and game economy fields are optional future extensions. Do not normalize every field in `SourceStageMetadata` simply because it exists.

### Level definition (individual level JSON)

Prioritize data necessary to inspect a stage and understand what a community plan is being authored against:

- battle rules: operator/character limit, life points, initial/max deployment points, deployment-point regeneration, and other clearly relevant constraints;
- map matrix and tile definitions, including tile types, buildability, passability, side masks, tile/map effects, and relevant map metadata;
- routes and checkpoints, retaining route order and source instructions;
- waves, fragments, actions, delays, spawn intervals, route references, randomization fields, and branch relationships;
- enemy references, enemy levels, stage-specific overrides, and enough enemy display data for the stage viewer;
- operator/tile restrictions and relevant stage modifiers when they are understood.

Do not reduce routes to coordinate-only paths. Do not flatten the wave/fragment/action hierarchy if that loses scheduling or branch semantics. Do not implement pathfinding or battle simulation as part of parsing.

### Enemy data

Inspect the real `enemy_database.json` structure before mapping it. Determine how level data's `enemies` and `enemyDbRefs` relate to the database and to wave-action keys. Do not assume these collections are interchangeable.

Resolve references only where the relationship is verified. Preserve stage-specific overrides. Avoid exporting the entire upstream enemy database if the stage only needs a subset; prefer exporting the enemy definitions referenced by that stage, unless a documented product requirement justifies a shared database export.

### Unusual or unsupported mechanics

Branches, runes, global buffs, random spawn groups, special map effects, and predefined squads may differ by stage type. Preserve the raw information or represent it explicitly when understood. If a mechanic affects correctness and is not interpreted, mark the stage as partial/unsupported and explain why. Never silently drop it and claim the stage is complete.

## 6. Compiler behavior and output

Build a small offline CLI. Reuse existing dependencies and project conventions. Prefer the standard library (`argparse`, `json`, `pathlib`, `logging`, `hashlib`) unless the project already has a suitable CLI dependency such as Typer or Click.

The initial usable workflow should support:

- configuring the source checkout directory;
- configuring the output directory;
- compiling all eligible stages;
- compiling one selected stage for fast iteration;
- producing a manifest and a useful summary;
- validating output or inspecting a stage if this fits the existing project cleanly.

Do not add a web server, database, async processing, multiprocessing, or elaborate plugin architecture. Use ordinary sequential processing first: load shared metadata/database once, then process one level at a time.

Expected output shape (adapt names only when there is a clear reason):

```text
output/
├── manifest.json
└── stages/
    ├── <stage-id>.json
    └── ...
```

Each stage file should contain the normalized stage contract, not a copy of the upstream JSON.

The manifest should record at least:

- normalized schema version;
- compiler version when available;
- source repository identity and commit/revision when it can be determined locally;
- stage ID, output path, compilation status, and concise diagnostics for each considered stage;
- optionally file hashes for integrity/cache validation.

Keep output deterministic where practical: stable ordering, consistent JSON formatting/encoding, and no unnecessary volatile fields. Write files safely (prefer temporary file plus atomic replacement). Never write generated output into the source checkout.

Treat stages with no battle level (for example, a story-only or metadata-only entry) deliberately: skip them with a recorded reason when appropriate rather than treating every one as a compiler crash. Do not hard-code a particular stage ID or assume all stage types have identical structures.

Use explicit statuses such as `complete`, `partial`, `unsupported`, `skipped`, and `failed` if they clarify what the compiler guarantees. Define their meaning in code/docs. Compilation should continue past an expected per-stage validation/unsupported-data issue, while still reporting a non-successful overall result when appropriate. Do not broadly swallow unexpected exceptions; programming errors should remain visible with tracebacks.

The program must report:

- number of stages considered, compiled, partial, skipped, and failed;
- which stages failed/partially compiled and why;
- where output was written.

Log diagnostics to stderr; stdout should remain suitable for concise command output or future piping.

## 7. Validation and diagnostics

Validation must check facts that can be established from source data. Examples include:

- required source files exist and contain the expected top-level structures;
- stage-table keys agree with embedded stage IDs where applicable;
- a level reference resolves safely beneath the configured levels directory;
- map dimensions/indices and tile references are internally consistent, once the source's indexing semantics are confirmed;
- wave route indices and enemy/action references resolve, once their semantics are confirmed;
- normalized IDs and output paths are valid;
- required normalized fields are present.

Do not invent validation rules for undocumented values. Unknown enum values should generally be preserved and warned about rather than rejected solely for being unfamiliar.

Use typed, actionable exceptions for expected problems (missing file, malformed JSON, invalid source structure, unresolved reference, unsupported mechanic). Include the stage ID and source file in diagnostics.

A file parsing successfully is not proof that the stage is fully understood. Keep parse/normalization success distinct from semantic support/completeness.

## 8. Tests and quality

Use the existing test and lint configuration. If none exists, add a modest setup compatible with the current UV project rather than introducing many tools.

At minimum, add tests for:

- `SourceRepository` file loading and missing-file errors;
- safe `levelId` path resolution, including traversal attempts and (where practical) symlink escapes;
- source-model parsing with small fixtures based on real observed source shapes;
- normalization of metadata and one representative level;
- preservation/reporting of unknown or unsupported fields/mechanics;
- enemy-reference resolution when the relationship is verified;
- manifest contents and deterministic output;
- an end-to-end compile using a tiny temporary fixture repository (no full game-data checkout required).

Do not add the full upstream game data to test fixtures. Keep fixtures small and synthetic only where the source schema is known. Include provenance notes for any copied sample structure.

Run the project's checks using `uv`, for example `uv run pytest` and the configured lint/format/type-check commands. Do not claim a check passed unless you actually ran it.

## 9. Dependencies, performance, and scope control

- Use `json.load()` first. Load the stage table once; process one level at a time; load shared enemy data once and index it if useful.
- Do not introduce streaming JSON parsers or concurrency before profiling shows a real problem.
- Do not add dependencies that duplicate the standard library or existing packages.
- Avoid premature abstraction. A few clear modules are better than many one-class files without meaningful boundaries.
- Keep parsing, normalization, validation, exporting, and CLI orchestration distinct, but do not over-engineer them.
- Prefer readable functions, type hints, useful docstrings for non-obvious source semantics, and focused tests.

## 10. Data provenance and repository hygiene

- The game-data checkout is external input. Never commit it, vendor it, or copy it into `src/`, tests, fixtures, or output by default.
- Do not remove or alter license/attribution notices from the upstream repository.
- Document the upstream source, expected local directory layout, and any redistribution/licensing caveat. Public availability of game data does not automatically grant permission to redistribute all extracted game assets.
- Ignore generated output, local source checkouts, caches, virtual environments, and `__pycache__` as appropriate.
- Do not commit `.env` files, credentials, or machine-specific absolute paths.

## 11. Definition of done

The task is complete when:

1. The existing UV project still installs/runs with its intended commands.
2. A user can point the CLI at a local Kengxxiao checkout and compile all eligible stage definitions, or compile one stage for debugging.
3. The compiler emits normalized stage JSON plus a manifest with useful statuses/diagnostics.
4. The normalized models are genuinely application-owned and do not import source-model classes.
5. Core map, route, wave, and enemy-reference information is not silently discarded.
6. Unsupported/unknown mechanics are visible in diagnostics and reflected in compilation status.
7. A fixture-based end-to-end test works without requiring the real game-data checkout.
8. Tests and configured quality checks have been run and their actual results reported.
9. README usage and configuration are documented.
10. The final report lists implementation, command examples, tests run, known limitations, and any assumptions that still need a real game-data checkout.

When in doubt, prefer a correct partial compiler with transparent limitations over an apparently complete compiler that silently produces incorrect stage data.

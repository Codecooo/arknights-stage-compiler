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
  zh_CN/gamedata/excel/character_table.json
  zh_CN/gamedata/excel/skill_table.json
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

HellaAssets lookup is enabled for operator compilation. To compile locally
without GitHub network access:

```bash
uv run arknights-stage-compiler compile \
  --source /path/to/ArknightsGameData \
  --output output \
  --skip-remote-assets
```

An explicit HellaAssets branch, tag, or commit ref can be selected with:

```bash
uv run arknights-stage-compiler compile \
  --source /path/to/ArknightsGameData \
  --output output \
  --hella-assets-ref main
```

The optional `GITHUB_TOKEN` environment variable increases public API limits.
It is sent as a bearer token to GitHub API requests and is never written to
output or logs.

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
  operators/
    <operator-id>.json
```

Each stage JSON contains a `schema_version`, normalized metadata, battle rules,
map data, routes, waves, enemy profiles, restrictions, and explicitly marked
unsupported raw mechanic data. Enemy profiles keep base and effective
definitions separately, including source property presence and `m_defined`
state for every enemy attribute. Matching `level.enemies` entries are retained
as stage-inline profiles and their explicitly supplied non-null fields form
part of the effective profile; null or absent inline values do not erase
database values. A defined zero or false remains distinct from an undefined
value. Nullable/empty skill, tag, checkpoint, and route arrays are preserved
where the source exposes the distinction. Wave `route_index` values
index positional slots in `routes`; null route slots are retained, and
`extra_routes` remains a separate collection.
For `useDb: false` references, `overwrittenData` is treated as a full stage-inline
profile rather than as a database lookup.
If both stage-inline and reference override data exist for one enemy, both are
preserved and a diagnostic marks their precedence as unverified.

The manifest contains:

- normalized schema version (`3`);
- compiler version;
- local source Git revision when available;
- every considered stage;
- status, relative output path, SHA-256, and diagnostics.

## Operator catalog

The operator catalog is schema version `1`. It comes from the keyed
`character_table.json` roster and resolves skill references by exact ID in
`skill_table.json`. Limited, collaboration, welfare, and currently
not-obtainable playable operators remain included. The positive inclusion rule
requires a known playable profession, deployable position (`MELEE`, `RANGED`,
or `ALL`), and at least one promotion phase. Records with `TRAP`/`TOKEN`
profession or non-deployable positions are reported as skipped non-operator
records.

Each operator document contains:

- canonical `operator_id`, name, appellation, rarity, profession,
  sub-profession, position, and tags;
- zero-based promotion phases with `max_level`;
- one-based skill slots (`skill_index`);
- exact skill IDs, unlock phase/level, normal ranks, and mastery ranks;
- direct avatar URL and optional direct skill icon URLs.

Normal ranks and mastery ranks are derived from ordered skill levels and the
character skill reference's `levelUpCostCond`. The source skill-level array
is not assumed to contain exactly seven normal ranks and three masteries.
Unavailable artwork is represented by JSON `null` in `assets.avatar_url` or
`icon_url`; this does not change operator or skill validity. Flutter displays
its built-in generic operator/skill placeholder for those null values. The
compiler never bundles or fabricates placeholder images.

## Remote HellaAssets metadata

HellaAssets images remain remote. The compiler uses GitHub REST API JSON
metadata only: repository metadata, the selected ref's commit and root tree,
then Git Trees traversal from the root to `operator/avatars/` and
`operator/skills/`. Each target subtree is fetched recursively and accepted
only when GitHub reports `truncated: false`. A truncated or failed directory
is reported as unverified, never as a complete index. The compiler does not
clone HellaAssets, use Contents API pagination, request raw image bodies,
create an `assets/` directory, or save image files.

The repository default branch is discovered at compile time. A full commit
full commit SHA is resolved and used to construct immutable URLs in this form:

```text
https://raw.githubusercontent.com/HellaOrg/HellaAssets/<commit-sha>/<path>
```

Avatars are emitted only for the exact
`operator/avatars/<operator_id>.png` filename. Suffixes such as `_2`, skin,
test, or epoque variants are never fallback avatars.

Skill icon URLs are emitted only when the exact blob
`operator/skills/skill_icon_<skill_id>.png` exists in a complete tree listing.
The compiler makes no per-operator or per-skill requests and never fabricates
an image URL.

Missing or unverified images do not invalidate otherwise valid operators or
skills. The JSON URL fields are explicitly `null` when the exact blob is
missing, lookup is skipped, or metadata cannot be verified. Flutter should
render its built-in generic operator placeholder for a null
`assets.avatar_url`, and its built-in generic skill placeholder for a null
`icon_url`; placeholder rendering belongs to the UI, not this compiler.

The manifest records HellaAssets repository identity, default branch, full
immutable commit SHA, directory listing statuses and diagnostics. Per asset
type it distinguishes `resolved_count` (exact blob found),
`verified_missing_count` (complete listing confirms absence), and
`unresolved_count` (lookup skipped, failed, or incomplete/truncated). A failure
in one directory does not discard verified results from the other.

HTTP errors include status and, when available, GitHub's API message,
`X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After`. A 403 is
identified as rate limiting only when response evidence supports that
classification; other 403 responses are reported as request denied. An
optional `GITHUB_TOKEN` may increase API limits.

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

HellaAssets is a separate external artwork source and no top-level license
declaration was detected for that repository. Direct image URL references do
not grant a redistribution license or transfer ownership. Public or commercial
deployment requires separate review of Arknights/IP rights and HellaAssets
terms. This compiler does not distribute or proxy HellaAssets image binaries.

Some battle mechanics remain only partially interpreted. 
Global buffs, branches, predefines, and some presentation/client fields
are preserved as raw data or diagnostics instead of silently discarded or
inventing game semantics.

### Source-field preservation

The compiler maps battle rules, map grid/tile properties, routes, waves,
enemy definitions, restrictions, and known level mechanics into the normalized
contract. Unknown level and option properties are retained in
`unsupported_mechanics.additional_source_data` and `rules.additional_data`.
Unknown map and tile properties are retained in each object's `additional_data`.
Unknown route coordinate/vector properties are retained as well.
Known level properties not otherwise normalized (such as `bgmEvent`,
`environmentSe`, and `randomSeed`) are retained as source data rather than
discarded. This raw data is not interpreted by the compiler.

Stage-table metadata is intentionally a product-focused projection; fields
outside the normalized identity, category, difficulty, unlock, relationship,
and danger properties (including reward/economy, presentation, and progression
details) are excluded. The enemy database envelope is also excluded; only
referenced enemy profiles and selected levels are emitted.

Nullable and empty map grids, tile arrays, waves, routes, restrictions, and
rune collections remain distinct in schema version 3. Null route entries are
preserved as positional slots: the configured checkout contains many in-range
actions referencing such slots, so they are not treated as out-of-range errors.
`routeIndex` is checked against `routes`, not `extraRoutes`. Enemy resolution is
checked only for enemy-bearing actions (`SPAWN`, `DISPLAY_ENEMY_INFO`, and
observed legacy numeric action types 0, 1, and 5); other action types may use
their key for stories, sound, predefined entities, or other non-enemy data.
An empty spawn key paired with `randomSpawnGroupKey` is a group reference and
does not identify one specific enemy to resolve.
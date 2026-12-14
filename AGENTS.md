# Agent Instructions — Arknights Tactical Hub Data Compiler

## 1. Product goal

This repository contains the data compiler for **Arknights Tactical Hub**, a community visual deployment-planning application. The compiler reads a local checkout of `Kengxxiao/ArknightsGameData` for structured game data and emits versioned, application-owned JSON for the Tactical Hub API and Flutter client.

The compiler also resolves **remote image URLs** from the public `HellaOrg/HellaAssets` GitHub repository. It must not clone HellaAssets, download image binaries, or maintain a local HellaAssets checkout. Only lightweight GitHub API metadata (repository revision and directory file listings) may be requested to discover which assets exist and construct immutable raw-file URLs.

The compiler supplies:

- stage metadata and stage definitions for the visual stage planner;
- a normalized operator catalog;
- each operator's skill definitions and available rank/mastery information;
- direct URLs for operator avatars and, when the source mapping is verified, skill icons.

It does not create, store, or simulate user-authored deployment plans.

### Current compiler responsibilities

1. Preserve the existing stage compiler and its output contract (currently stage schema v3).
2. Compile a normalized operator catalog from Kengxxiao `character_table.json`.
3. Resolve operator skill slots against Kengxxiao `skill_table.json`.
4. Resolve operator avatar and skill-icon URLs against the HellaAssets GitHub repository without downloading image bytes.
5. Emit a manifest with schema versions, source revisions, remote asset revision, counts, statuses, and diagnostics.

### Explicit non-goals

Do not turn this project into:

- a game simulator, pathfinder, or battle engine;
- a full recreation or mirror of Arknights' internal database;
- a game asset downloader, local asset mirror, or asset CDN;
- an API server or Flutter application;
- an operator build optimizer or recommendation engine;
- a skin/alternate-costume browser in this change;
- a full-art, Spine, voice, animation, or module asset extraction system;
- a compiler for stage screenshots/backgrounds or terrain textures in this change;
- a system that interprets every game mechanic before it can export useful stage data.

Prioritize a reliable, explainable end-to-end compiler over exhaustive support for every unusual source record.

## 2. Repository and source context

The project uses a conventional **uv-managed Python project**. Preserve the existing repository layout, package name, `pyproject.toml`, lockfile, Python version, scripts/entry points, and dependency choices. The current package import path is `arknights_stage_compiler`; inspect the actual repository before moving files or changing its layout.

The project has existing stage source paths:

- `zh_CN/gamedata/excel/stage_table.json`
- `zh_CN/gamedata/levels/`
- `zh_CN/gamedata/levels/enemydata/enemy_database.json`

Add/use these Kengxxiao files:

- `zh_CN/gamedata/excel/character_table.json` — **primary source of the operator roster and operator records**;
- `zh_CN/gamedata/excel/skill_table.json` — skill definitions referenced by operator records.

`character_table.json` is a dictionary keyed by character/operator ID. Each value contains operator metadata and a `skills` collection with skill references. The dictionary key is the canonical operator ID. Do not treat `skill_table.json` as the operator roster source.

### HellaAssets is remote-only

Use the public repository:

- Repository: <https://github.com/HellaOrg/HellaAssets>
- Current default branch observed during preparation: `main` (do not hard-code this as a permanent assumption; discover `default_branch` through the GitHub repository API).
- Avatar directory: `operator/avatars/`
- Skill icon directory: `operator/skills/`

The current repository structure exposes examples such as:

- `operator/avatars/char_002_amiya.png`
- alternate avatar variants such as `operator/avatars/char_002_amiya_2.png` and skin/test-suffixed variants;
- skill icons such as `operator/skills/skill_icon_skchr_absin_1.png`.

These examples establish useful naming patterns, not a guarantee that every operator or skill has an asset. Inspect current API directory listings and actual source fields before finalizing filename mapping. Do not assume all filenames follow one pattern without validating representative records.

Useful upstream references:

- [Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)
- [Kengxxiao character table](https://github.com/Kengxxiao/ArknightsGameData/blob/master/zh_CN/gamedata/excel/character_table.json)
- [Kengxxiao skill table](https://github.com/Kengxxiao/ArknightsGameData/blob/master/zh_CN/gamedata/excel/skill_table.json)
- [HellaAssets repository](https://github.com/HellaOrg/HellaAssets)
- [HellaAssets avatars](https://github.com/HellaOrg/HellaAssets/tree/main/operator/avatars)
- [HellaAssets skill icons](https://github.com/HellaOrg/HellaAssets/tree/main/operator/skills)

Do not use HellaAssets `stages/`, `operator/arts/`, `skingroups/`, Spine, or other asset directories in this change. Stage map geometry remains the normalized logical stage data produced from Kengxxiao.

## 3. Required first actions

Before substantial edits:

1. Inspect the complete compiler repository: `pyproject.toml`, `uv.lock`, README, package source, CLI entry points, tests, fixtures, generated-output conventions, and Git working tree.
2. Do not overwrite, reset, or discard pre-existing user changes. Never reset the working tree.
3. Locate the local Kengxxiao checkout using existing configuration, environment variables, CLI options, or repository conventions. Do not assume an absolute directory.
4. Confirm the real `character_table.json` and `skill_table.json` shapes. Inspect at least one ordinary operator, one operator with multiple skills, one mastery-capable skill, one skill without mastery if present, and one unusual/special playable operator.
5. Inspect HellaAssets **remotely through GitHub API metadata only**. Confirm the repository default branch and exact entries in `operator/avatars/` and `operator/skills/`. Do not clone the repo, use a local HellaAssets directory, download PNGs, or fetch raw image bytes.
6. Verify avatar mapping for several operator IDs, including one with alternate/skin variants. Verify the default selection is the exact `<operator_id>.png` file and not a suffixed variant.
7. Verify the skill icon mapping by comparing real Kengxxiao skill records and real filenames under HellaAssets `operator/skills/`. Do not guess the source property or filename formula.
8. If network access or the GitHub API is unavailable, continue with fixture-based implementation and clear diagnostics. Do not fabricate asset URLs without confirming that the target file exists in the repository listing. State what could not be verified.
9. After a short inspection, implement a working vertical slice and tests. Do not spend the task only writing a plan or scaffolding.

## 4. Data pipeline and boundaries

Keep the pipeline explicit:

```text
Kengxxiao local JSON
    ↓
SourceRepository
    ↓
Source Pydantic models
    ↓
Parsing / reference resolution
    ↓
Application-owned normalized stage + operator models
    ↓
Remote HellaAssets metadata resolver (GitHub API; filenames only)
    ↓
Attach immutable direct image URLs to normalized records
    ↓
Validation + diagnostics
    ↓
Versioned JSON + manifest
```

The remote resolver must fetch **metadata only**. It must never fetch the PNG/JPEG response body. It should build in-memory indexes of available filenames, then resolve assets locally in memory for the duration of one compilation process.

### Source models

Source models describe upstream Kengxxiao JSON, not the downstream public contract.

Rules:

- Model `character_table.json` as a keyed mapping of source character ID to source character record. The top-level mapping key is the canonical `operator_id`.
- Model the `skills` array embedded in each character record. Resolve each non-empty skill reference by exact ID against the keyed `skill_table.json` mapping.
- Model only relevant source fields. Inspect the actual files before making fields required.
- Relevant skill-table fields may include skill name/description, ordered `levels`, and an icon identifier. Confirm the actual names, nullability, and semantics from the source; do not assume a property name from memory.
- Verify whether source keys are required, optional, or nullable. In Pydantic, `field: T | None` without a default still means the key is required but nullable; use `= None` only if the key itself may be absent.
- Do not add fake defaults (`0`, `False`, `[]`) just to make validation pass.
- Unknown upstream fields must not be silently lost. Follow and document the existing compiler's deliberate extra-field/diagnostic policy.
- Do not type important structures as `Any` indefinitely when their source shape can be inspected and modeled.

### Normalized models

Normalized models are stable, application-owned contracts consumed by the API and Flutter client.

Rules:

- Normalized models must not import source-model classes.
- Normalize when joining character and skill tables, resolving references, simplifying source structures, or excluding irrelevant game-client data.
- Keep stage schema version independent and unchanged (currently v3). Add an independent operator schema version (initially v1).
- Use clear snake_case Python fields and a documented JSON naming convention. The JSON contract must be language-neutral.
- Preserve the current `zh_CN` source text as supplied. Do not silently translate or mix locales.
- Keep stage documents, operator documents, remote asset URLs, and user-authored deployment plans conceptually separate.
- Never put user deployment plans in compiled output.

### Recommended normalized operator contract

Adapt class names to the real project, but the exported operator record should express at least:

```json
{
  "schema_version": 1,
  "operator_id": "char_285_medic2",
  "name": "Lancet-2",
  "appellation": "Lancet-2",
  "rarity": 1,
  "profession": "MEDIC",
  "sub_profession_id": "physician",
  "position": "RANGED",
  "tags": ["支援机械", "治疗"],
  "phases": [
    {
      "phase_index": 0,
      "max_level": 30
    }
  ],
  "skills": [],
  "assets": {
    "avatar_url": "https://raw.githubusercontent.com/HellaOrg/HellaAssets/<immutable-commit>/operator/avatars/char_285_medic2.png"
  }
}
```

Every normalized skill should contain its exact skill ID, stable slot index, display name/description, unlock information, and explicit normal-rank/mastery availability. Include `icon_url` when (and only when) the skill icon mapping is confirmed and the file exists in the remote directory listing. Otherwise it must be null/omitted with an appropriate diagnostic; do not guess an URL.

Operator fields to consider:

- stable ID from the `character_table.json` dictionary key;
- `name` and `appellation` where useful;
- numeric rarity normalized from observed `TIER_n` values; preserve unknown/unmapped source values diagnostically rather than guessing;
- profession, sub-profession ID, and deployment position;
- tags if present;
- promotion phases in source order, with zero-based `phase_index` and `max_level`;
- operator-specific skill slots and unlock conditions;
- `assets.avatar_url`, nullable when no verified default avatar exists.

Do not export combat attribute keyframes, favor/trust keyframes, full talent blackboards, potential effects, recruitment text, or entire raw character records unless a concrete MVP requirement justifies them. The planner needs catalog identity, classification, progression options, skill selection, and visual identity—not a simulator database.

## 5. Operator inclusion policy

Include **all playable operators represented by the source**, including limited, collaboration, welfare, and operators that are not currently obtainable.

Important:

- Do not exclude a playable operator solely because `isNotObtainable` is true. Availability is not equivalent to “not a playable operator.”
- Do not use rarity or recruitment availability alone as the operator test.
- `character_table.json` may contain tokens, summons, NPC-like records, and other non-operator entries. Inspect actual source examples and define a documented, evidence-based inclusion predicate using verified fields such as profession, position, phases, and related indicators.
- Do not silently discard borderline records. Report IDs and reasons for inclusion, exclusion, or unresolved classification.
- Preserve special playable operators and robots when the source indicates they are selectable operators. Do not hard-code exclusions based on names.
- Add fixtures for an unavailable/limited playable operator and a non-operator entity once verified.

## 6. Promotion and skill data

### Promotion data

- Derive available promotions from the ordered `phases` collection in `character_table.json`.
- Export each phase's maximum level from `maxLevel` after verifying its presence and semantics.
- Use zero-based `phase_index`: 0 = E0, 1 = E1, 2 = E2 when those phases exist.
- Do not invent missing phases.
- Do not add stat keyframes solely to support level recommendation controls.

### Skill data and skill-slot semantics

Operator-to-skill relationships come from each operator's `skills` array in `character_table.json`; skill definitions come from the corresponding entry in `skill_table.json`.

Requirements:

- Preserve the operator's source skill-array order.
- Export a **one-based `skill_index`** (first selectable slot = 1) to align with the current plan JSONB's human-facing `skillIndex`, but inspect the current project contract before implementing. Preserve an already-established different convention if one exists and explicitly document conversion.
- Export exact `skill_id` values; never synthesize IDs.
- Resolve skill definitions by exact key from `skill_table.json`.
- Export useful name/description display data. Skill descriptions can vary by rank/mastery; do not pretend one description represents every rank if source data differs.
- Preserve unlock phase/level when available.
- Inspect `skill_table.json` ordered `levels` and character skill reference fields such as `levelUpCostCond` (or the actual observed equivalent). Derive normal skill rank and mastery structure from evidence. Do not blindly assume every skill has seven normal levels and three masteries.
- Represent normal ranks and mastery ranks unambiguously, with documented source-array-to-UI-level mapping.
- If a referenced skill cannot be resolved, retain its slot and ID with a partial diagnostic instead of silently omitting it.
- Preserve hidden/disabled source flags as metadata if useful; do not expose hidden skills as selectable without verifying their semantics.
- Do not export full blackboards, SP runtime data, or combat mechanics unless explicitly required by the MVP.

## 7. HellaAssets remote URL resolution

### Core requirement

HellaAssets image binaries must remain remote. The compiler must not create an `assets/` directory, copy PNGs, save base64, or download raw image content. Its job is to discover valid asset paths and write direct, immutable image URLs into normalized JSON.

### GitHub API discovery strategy

Use GitHub's public REST API, not HTML scraping and not per-operator network requests.

Recommended sequence:

1. Fetch repository metadata:
   `GET https://api.github.com/repos/HellaOrg/HellaAssets`
2. Read `default_branch` from that response. Do not hard-code `main` as the permanent default.
3. Resolve the selected branch/ref to a commit SHA:
   `GET https://api.github.com/repos/HellaOrg/HellaAssets/commits/{ref}`
   Use the returned full commit SHA as the immutable asset revision.
4. List the two relevant directories at that resolved commit:
   - `GET https://api.github.com/repos/HellaOrg/HellaAssets/contents/operator/avatars?ref={sha}&per_page=100&page={n}`
   - `GET https://api.github.com/repos/HellaOrg/HellaAssets/contents/operator/skills?ref={sha}&per_page=100&page={n}`
5. Follow GitHub pagination (`Link` headers) until all pages for each directory have been read. Do not assume one page contains every filename.
6. Build in-memory maps of exact filenames/paths. Resolve all operators and skills using those maps. Do not make an API call for every operator or every skill.

The implementation may use an equivalent Git Trees API approach if it is simpler and demonstrably handles pagination/truncation correctly. Do not recursively enumerate the entire HellaAssets repository: it is large, and only the two relevant subdirectories are required.

Use a stable repository identity (`HellaOrg/HellaAssets`) and an immutable commit SHA in output URLs. Construct URLs in this form:

```text
https://raw.githubusercontent.com/HellaOrg/HellaAssets/<commit-sha>/<repository-relative-path>
```

For example, after discovering a matching file, an avatar URL has this shape:

```text
https://raw.githubusercontent.com/HellaOrg/HellaAssets/<commit-sha>/operator/avatars/char_002_amiya.png
```

Use the real SHA discovered through the API. Do not emit placeholder SHA values in actual output. Do not use a mutable `main` URL as the only reference. URL-encode path segments safely (including special characters) while preserving `/` separators. Prefer `urllib.parse.quote` or an equivalent safe utility.

### Avatar mapping

- The default avatar candidate for operator ID `char_xxx_name` is the exact filename `operator/avatars/<operator_id>.png`.
- Match the full filename exactly. Never use display-name matching, prefix matching, fuzzy matching, or arbitrary first-match logic.
- HellaAssets contains suffixed alternate/E2/skin/test variants. Never select one of those as the default avatar. No fallback to a suffixed file is allowed in this MVP.
- If the exact file is not present in the fetched directory index, set `avatar_url` to null, emit an operator-specific warning, and mark that operator partial if the avatar is required by the catalog UX. Keep the operator metadata.
- Do not download the avatar to validate it. The metadata resolver can establish only that the file path exists in the repository listing. Do not claim binary-level PNG validation unless the project performs an explicit non-default check without persisting the image; that is not necessary for this task.

### Skill icon mapping

- Skill display data (ID, name, description, rank/mastery options) comes from Kengxxiao, not HellaAssets.
- Use HellaAssets `operator/skills/` only for the skill icon image URL.
- Inspect real Kengxxiao skill records to establish the correct icon identifier field and compare it against actual HellaAssets filenames. A likely filename pattern visible in HellaAssets is `skill_icon_<icon-id>.png`, but confirm the exact relationship before implementing it.
- Resolve skill icon URLs by exact filename in the remote directory index. Never infer a URL merely because a plausible filename can be constructed.
- If a skill has no icon identifier or the exact icon file is absent, retain the skill metadata and leave `icon_url` null with an optional warning. Missing skill icons must not make the entire operator record fail.

### Network behavior, resilience, and safety

- Remote metadata resolution is required by default when compiling operators, because there is no local HellaAssets checkout.
- Provide a documented offline/skip-assets mode (for example `--skip-remote-assets`) that emits operator/skill metadata with null image URLs and explicit diagnostics. Preserve stage compilation in this mode.
- If GitHub metadata lookup fails (network outage, rate limit, API error, unexpected response), do not crash or discard the Kengxxiao operator/stage data. Continue with null remote URLs and a catalog-level diagnostic; mark affected asset resolution incomplete. Follow the compiler's established partial/failure exit-code convention.
- Use a finite HTTP timeout, a small retry policy for transient network/5xx errors, and actionable handling for 403/429 rate limits. Do not retry indefinitely.
- Send a sensible `User-Agent` and `Accept: application/vnd.github+json` header. Public unauthenticated access should work; optionally support `GITHUB_TOKEN` from the environment to increase API rate limits. Never print or persist the token.
- Reuse the repository metadata, commit resolution, and two directory indexes for the entire compile. Do not perform N+1 HTTP requests.
- Do not persist a local HellaAssets file index/cache as part of this task unless the project already has a generic, tested HTTP cache. An in-memory cache for one process is sufficient.
- The compiler must not request `raw.githubusercontent.com` URLs or any image binary body. Only API JSON metadata is requested.
- Validate remote paths against the expected fixed subdirectories and known IDs/filenames; do not let untrusted source values construct arbitrary GitHub paths.

### Output and provenance

For each operator:

- `assets.avatar_url` is a direct raw GitHub URL or null;
- each skill's `icon_url` is a direct raw GitHub URL or null, only if the mapping is verified.

The manifest must record:

- HellaAssets repository identity;
- discovered default branch;
- resolved immutable commit SHA;
- relevant directory paths;
- whether remote resolution was enabled/successful;
- number of avatar URLs resolved/missing;
- number of skill icon URLs resolved/missing;
- concise API/network diagnostics where applicable.

Do not record a SHA-256 of image bytes because no image bytes are downloaded. If GitHub's directory metadata provides a Git blob SHA, it may be recorded as `git_blob_sha` (not mislabeled as SHA-256).

No image files should appear in the compiler output. Expected output shape:

```text
output/
├── manifest.json
├── stages/
│   └── <stage-id>.json
└── operators/
    └── <operator-id>.json
```

## 8. Stage compiler requirements — preserve existing behavior

The operator expansion must not regress the established stage compiler.

Continue preserving product-relevant stage metadata:

- stage ID, type, difficulty, zone ID;
- display code, name, description when present;
- `levelId` reference;
- useful relationships such as hard-stage/main-stage IDs;
- danger/risk fields when present and meaningful.

Continue preserving level information needed to inspect a stage and understand a plan authored against it:

- battle rules and deployment constraints;
- map matrix and tile definitions, including tile types, buildability, passability, side masks, tile/map effects, and relevant map metadata;
- routes and checkpoints, retaining order and source instructions;
- waves, fragments, actions, delays, spawn intervals, route references, randomization fields, and branch relationships;
- enemy references, enemy levels, stage-specific overrides, and sufficient enemy display data;
- operator/tile restrictions and relevant stage modifiers when understood.

Do not flatten meaningful route/wave/action structure or silently drop unsupported mechanics. Preserve raw/extension information or mark the stage partial/unsupported with diagnostics. Do not implement simulation or pathfinding.

Keep existing source path safety, stage status meanings, CLI behavior, stage output structure, and stage schema version unless a demonstrable compatibility issue requires a separately documented migration.

## 9. Compiler behavior, manifest, and validation

Preserve the existing offline CLI workflow for Kengxxiao and stage compilation. Extend it for operator compilation and remote metadata lookup without breaking existing commands.

The compiler should support the existing operations where present:

- configuring the local Kengxxiao checkout;
- configuring the output directory;
- compiling all eligible stages;
- compiling one selected stage for debugging;
- compiling operators/catalog in the same run or via an existing subcommand pattern;
- explicitly skipping remote asset URL resolution for offline development.

Load `stage_table.json`, `character_table.json`, `skill_table.json`, and shared enemy data once per run as appropriate. Process individual stages/operators sequentially unless profiling justifies a more complex strategy.

Extend the manifest additively. It should include at least:

- stage and operator schema versions;
- compiler version;
- Kengxxiao repository identity, locale, and local commit/revision when available;
- stage/operator counts and per-record statuses/diagnostics;
- HellaAssets repository, default branch, resolved commit SHA, directory paths, resolution status, and asset match counts;
- stable output paths and concise error summaries.

Do not introduce image file paths or image hashes into the manifest. Do not break the backend's existing stage importer contract. If a source checkout is not a Git repository, report revision unknown rather than inventing one.

Suggested operator statuses:

- `complete`: valid normalized operator and required skill references resolved; default avatar URL resolved;
- `partial`: usable operator data but one or more skill references or required image URLs are unresolved, or remote resolution was unavailable;
- `skipped`: a documented non-operator source entry;
- `failed`: malformed source data prevents a safe normalized operator record.

Use the existing compiler status/exit-code convention where possible. Missing remote images should not abort stage compilation or valid operator metadata processing. Unexpected programming errors must remain visible; do not broadly swallow exceptions.

Validation must check verifiable facts:

- required source files exist and have expected top-level structures;
- character IDs agree with record IDs where an embedded ID is available;
- skill IDs resolve exactly or remain explicitly represented as unresolved;
- rarity and phase mappings are known or diagnostically preserved;
- skill slot order and rank/mastery mapping are stable;
- HellaAssets directory listing contains exact avatar/icon filenames before URLs are emitted;
- remote URL host and path use the expected repository, immutable SHA, and expected subdirectory;
- no image bytes are requested or written to output;
- output IDs and paths are safe;
- existing stage validation remains intact.

Use typed, actionable exceptions for expected issues (missing source file, malformed JSON, invalid structure, unresolved reference, unsupported mechanic, API error/rate limit). Include operator/stage IDs and relevant source/API path in diagnostics.

## 10. Tests and quality

Use the existing test/lint configuration. If none exists, add a modest setup compatible with the current UV project.

Keep fixtures small and based on observed source shapes. Tests must not depend on the live network or a full game-data checkout.

### Existing stage pipeline

- source file loading and missing-file errors;
- safe `levelId` path resolution, including traversal attempts and symlink escapes where practical;
- source model parsing and representative stage normalization;
- preservation/reporting of unknown or unsupported mechanics;
- enemy-reference resolution where verified;
- manifest contents and deterministic output;
- end-to-end stage compilation with a tiny temporary source fixture.

### Operator and skill pipeline

- `character_table.json` is treated as an ID-keyed dictionary;
- operator normalization and rarity mapping;
- limited/unobtainable playable operator inclusion;
- known non-operator exclusion with reason;
- exact skill ID resolution and source slot order;
- one-based skill slot semantics or the confirmed existing plan-contract convention;
- normal-rank/mastery mapping from real observed examples;
- unresolved skills remain represented with diagnostics.

### Remote asset resolver

Mock GitHub API responses; do not call GitHub during unit tests. Cover:

- repository metadata resolves the default branch dynamically;
- explicit ref overrides are supported if implemented;
- a branch/ref is resolved to a full immutable commit SHA;
- avatar and skill directory listings are requested once per directory (plus pagination where needed), not once per operator;
- pagination follows `Link` headers until complete;
- exact `<operator_id>.png` avatar matching;
- alternate/suffixed avatar variants are not used as fallback;
- skill icon mapping only follows a verified source field and exact filename;
- missing avatar/icon produces null URL and a diagnostic;
- URLs use `raw.githubusercontent.com`, the discovered immutable SHA, and correctly encoded repository-relative paths;
- metadata API failure/rate limit yields a controlled partial result rather than crashing the stage compiler;
- skip/offline mode makes no network requests and emits null URLs with explicit diagnostics;
- tests assert that no raw image URL is requested and no image binary or `assets/` folder is written;
- manifest contains HellaAssets branch, commit, directories, counts, and resolution status;
- stage pipeline regression tests still pass.

Run `uv run pytest` plus the existing lint/format/type-check commands. Report only commands actually executed and their real results.

## 11. Dependencies, performance, and scope control

- Use `json.load()` first. Load shared Kengxxiao JSON once per run; process individual levels/operators sequentially.
- Reuse the HTTP library already present in the project. If none exists, prefer a small standard-library HTTP implementation (`urllib`) rather than adding a large dependency solely for a few GitHub API calls.
- Use a finite timeout and bounded retry behavior. Do not add async/concurrency or a general HTTP framework for this feature.
- Make only a few metadata calls per compile: repository metadata, commit resolution, and paginated listings for the two required directories. Do not request assets individually.
- Do not persist image files, clone HellaAssets, or cache the full remote repository.
- Avoid premature abstraction. Keep source parsing, normalization, remote filename resolution, exporting, validation, and CLI orchestration separate but simple.

## 12. Provenance, attribution, and rights

- Kengxxiao is an external local input. Never vendor or commit its full checkout or generated source data.
- HellaAssets is an external remote metadata/image source. Preserve attribution and record its exact immutable commit SHA in generated data/manifest.
- A public GitHub repository is not automatically licensed for unrestricted use. The HellaAssets repository currently has no detected top-level license declaration; do not claim its artwork is freely redistributable.
- Directly referencing an upstream raw image URL does not grant additional rights. Document the upstream source and require separate review of Arknights/IP rights and HellaAssets terms before public/commercial deployment.
- Do not copy, proxy, resize, or cache HellaAssets image binaries in this task.
- Do not log or persist `GITHUB_TOKEN`. Do not commit secrets, `.env` files, or machine-specific paths.

## 13. README and final report requirements

Update README usage and configuration to explain:

- local Kengxxiao checkout requirements and paths for stage, character, and skill data;
- remote-only HellaAssets integration (no clone, no local asset directory, no image downloads);
- GitHub API discovery sequence and immutable commit-pinned raw image URL format;
- avatar and skill icon filename mapping and how missing files are handled;
- network requirements, rate-limit handling, optional `GITHUB_TOKEN`, and offline/skip-assets mode;
- operator inclusion policy and treatment of limited/unobtainable playable operators;
- skill slot and mastery semantics;
- manifest provenance and asset counts;
- output structure with no local image files;
- asset attribution and copyright/redistribution caveats;
- stage screenshot/background/terrain rendering is outside this change.

Do not document behavior that has not been implemented and tested.

The final agent report must list:

1. implementation changes and files touched;
2. final normalized stage/operator/skill JSON shape;
3. exact CLI commands and options;
4. HellaAssets remote resolution behavior and resolved/missing avatar/icon counts;
5. source revisions and HellaAssets commit SHA;
6. tests and quality checks actually executed, with results;
7. known limitations, network assumptions, and any source semantics still unverified.

## 14. Definition of done

The task is complete when:

1. The existing UV project still installs/runs with its intended commands.
2. Existing stage compilation works and stage schema v3 behavior is not unintentionally changed.
3. The compiler reads operator records from `zh_CN/gamedata/excel/character_table.json` and resolves their skill references from `skill_table.json`.
4. The inclusion policy includes playable limited, collaboration, welfare, and otherwise unobtainable operators while excluding non-operator records with documented evidence.
5. The compiler discovers HellaAssets' default branch and immutable commit through GitHub API metadata.
6. The compiler lists `operator/avatars/` and `operator/skills/` remotely, handles pagination, and does not clone/download image files.
7. Operator avatar URLs are emitted only for exact `<operator_id>.png` matches; no suffixed skin/variant fallback is used.
8. Skill icon URLs are emitted only when the Kengxxiao-to-HellaAssets mapping is verified and the exact file is listed.
9. Output contains separate versioned stage/operator JSON and a manifest with local/remote provenance and asset resolution diagnostics; no image binaries are emitted.
10. Offline/skip-assets mode works without network requests and is transparent about missing URLs.
11. Fixture-based tests cover the API resolver without live network access; existing stage tests pass.
12. Tests and configured quality checks have been run and actual results are reported.
13. README explains the remote-only asset approach, network behavior, output contract, provenance, and rights caveat.

When in doubt, prefer a correct partial catalog with transparent diagnostics over a fabricated image URL or an apparently complete compiler that silently misidentifies an asset.

# Coding Agent Task — Extend Arknights Compiler with Operators, Skills, and Remote HellaAssets URLs

Read the repository's `AGENTS.md` completely and follow it. Implement the requested changes in the existing UV-managed Python compiler. Do not stop after proposing a plan, creating scaffolding, or writing documentation only.

## Product goal

DrDoctor is a community visual deployment planner. Its Flutter client needs to:

- search and select playable operators;
- display operator avatars;
- view each operator's skills and skill icons where available;
- configure promotion/level and skill-level/mastery recommendations;
- place operators on a normalized stage map.

The compiler already handles stage data. Extend it with an operator catalog while preserving stage schema v3 and current stage behavior.

## Source of truth

### Kengxxiao/ArknightsGameData — local checkout

Use the existing local checkout and project configuration:

- Operator roster and records: `zh_CN/gamedata/excel/character_table.json`.
- Skill definitions: `zh_CN/gamedata/excel/skill_table.json`.
- Existing stage inputs, including stage table, level JSON, and enemy database, remain unchanged.

**Important:** `character_table.json` is the source of the operator roster. It is a dictionary keyed by operator/character ID. Each operator's `skills` array references skills. Resolve those IDs against `skill_table.json`; do not derive the roster from the skill table.

### HellaOrg/HellaAssets — remote only

Use <https://github.com/HellaOrg/HellaAssets> directly. The compiler must not require a local HellaAssets checkout, `--assets-root`, sparse checkout, `git clone`, or downloaded image files.

Relevant remote directories:

- `operator/avatars/` — operator avatars;
- `operator/skills/` — skill icon images.

Observed examples include `operator/avatars/char_002_amiya.png`, alternate avatar variants like `char_002_amiya_2.png`, and skill icon files like `operator/skills/skill_icon_skchr_absin_1.png`. Confirm all mappings against current GitHub directory listings and actual Kengxxiao records. These examples are not a license to guess missing file paths.

## Required implementation

### 1. Inspect before editing

- Inspect the complete repository, Git working tree, `pyproject.toml`, `uv.lock`, CLI, source/normalized models, exporters, manifest, tests, and README.
- Preserve existing user changes; do not reset the working tree.
- Inspect real Kengxxiao records: ordinary operator, multi-skill operator, a mastery-capable skill, a non-mastery skill if present, and a special/robot or otherwise unusual playable operator.
- Confirm actual field names and semantics for operator skill references, skill-table levels, unlock conditions, and skill icon identifiers.
- Inspect HellaAssets through GitHub API metadata only. Confirm `default_branch`, avatar filenames for several IDs (including one with variants), and skill icon filenames. Do not clone HellaAssets or request/download any image bytes.
- Implement a working vertical slice after a short inspection. Do not spend the task only on a plan.

### 2. Extend Kengxxiao source loading

- Load `character_table.json` and `skill_table.json` once per compile.
- Parse `character_table.json` as a dictionary keyed by source operator ID.
- Add narrow, typed source models for relevant operator records, phases, skill references, skill-table entries, and skill levels.
- Handle absent versus nullable fields correctly; do not add fake defaults to hide malformed source data.
- Preserve or diagnose unknown source data according to the current compiler policy.

### 3. Normalize the operator catalog

Create an application-owned operator schema version 1. Include at least:

- canonical `operator_id` from the character-table dictionary key;
- `name`, `appellation` where useful;
- numeric rarity derived from verified `TIER_n` values;
- `profession`, `sub_profession_id`, `position`, and tags where present;
- ordered promotion phases with zero-based phase index and `max_level`;
- ordered skills with exact IDs, stable slot index, name/description, unlock condition, normal rank and mastery availability;
- `assets.avatar_url` (nullable);
- each skill's `icon_url` (nullable and only when mapping is verified).

Do not export large attribute keyframes, trust/favor frames, full talent blackboards, potential effects, or unrelated character data without a concrete MVP use case.

### 4. Include playable operators correctly

Include all playable operators present in the source, including limited, collaboration, welfare, and not-currently-obtainable operators. Do not filter solely by `isNotObtainable`. Inspect and document a positive inclusion rule that distinguishes playable operators from tokens, summons, NPC-like entries, and other non-operator records. Preserve special playable robots/operators where evidence supports inclusion. Report unresolved/excluded IDs and reasons.

### 5. Resolve skills correctly

- Use the operator's `skills` array for skill slot order and exact skill IDs.
- Resolve against `skill_table.json` by exact ID.
- Preserve source slot order. Export one-based `skill_index` to match the existing plan's `skillIndex` convention, but verify the actual contract first and preserve any established alternative convention.
- Inspect skill `levels` and the operator skill reference's `levelUpCostCond` or actual equivalent. Derive normal rank and mastery options from real records; do not assume seven ranks plus three masteries for every skill.
- Preserve descriptions at the appropriate ranks where they vary.
- Retain unresolved skill slots with diagnostics; do not silently delete them.
- Inspect the actual skill icon identifier field (if any) and verify how it maps to HellaAssets filenames. Do not assume `iconId` without evidence.

### 6. Implement remote HellaAssets metadata resolution — no image downloads

Build one small resolver/service that uses GitHub REST API to discover asset filenames and construct direct raw URLs. The resolver must not download PNG files.

Recommended API sequence:

1. `GET https://api.github.com/repos/HellaOrg/HellaAssets` and read `default_branch` dynamically.
2. Resolve that branch (or an explicitly configured optional `--hella-assets-ref`) to a full commit SHA using `GET https://api.github.com/repos/HellaOrg/HellaAssets/commits/{ref}`.
3. List `operator/avatars/` at that exact commit using the GitHub Contents API:
   `GET https://api.github.com/repos/HellaOrg/HellaAssets/contents/operator/avatars?ref={sha}&per_page=100&page={n}`
4. List `operator/skills/` the same way.
5. Follow `Link` pagination until every page is read.
6. Build in-memory exact filename indexes and resolve all records in memory. Do not make a request per operator/skill.

You may use an equivalent Git Trees API implementation if it reliably handles subtree listing and truncation. Do not recursively enumerate the whole huge repository.

Construct URLs using the immutable SHA:

```text
https://raw.githubusercontent.com/HellaOrg/HellaAssets/<commit-sha>/<repository-relative-path>
```

Use a safe URL encoder for repository path segments, retaining slash separators. Never use a mutable `main` URL as the only reference. Never output placeholder SHAs.

#### Avatar rules

- Candidate is exactly `operator/avatars/<operator_id>.png`.
- Match the full exact filename in the directory index.
- Do not fall back to `_2`, E2, alternate-form, skin, test, or other suffixed variants.
- If absent, set `avatar_url` to null, emit an operator-specific diagnostic, and mark the record partial according to the project's status convention.
- Do not request the raw URL to validate the image. The compiler only verifies metadata listing and path existence.

#### Skill icon rules

- Skill metadata and descriptions come from Kengxxiao, not HellaAssets.
- HellaAssets supplies only the icon URL.
- Verify the exact Kengxxiao icon ID field and the filename relationship using real skill records and HellaAssets filenames. A visible pattern is `skill_icon_<icon-id>.png`, but it must be confirmed before use.
- Only emit an `icon_url` when the exact filename is present in the remote index.
- Missing icon identifiers/files produce null URL and diagnostics; they must not invalidate the skill metadata or operator.

#### HTTP/network behavior

- Remote metadata lookup is enabled by default for operator catalog compilation.
- Add an explicit skip/offline option, such as `--skip-remote-assets`, that makes no HTTP requests and emits null image URLs with diagnostics.
- If GitHub API lookup fails or is rate-limited, do not lose stage/operator metadata. Produce a clear catalog-level diagnostic and partial asset-resolution status; follow existing exit-code policy.
- Set finite timeouts, bounded retries for transient failures, and clear handling for 403/429.
- Send `User-Agent` and `Accept: application/vnd.github+json` headers.
- Public unauthenticated access should work. Optionally support `GITHUB_TOKEN` from the environment. Never print or persist credentials.
- Cache repository metadata and both directory indexes in memory for one compile. No per-record API requests.
- Do not clone HellaAssets, do not use a local `--assets-root`, do not download raw image bodies, do not copy assets into output, and do not persist a remote file index/cache as part of this task.

### 7. Output and manifest

Preserve stage schema v3. Add operator schema v1. Output should contain only JSON and the manifest—no `assets/` directory:

```text
output/
├── manifest.json
├── stages/
│   └── <stage-id>.json
└── operators/
    └── <operator-id>.json
```

Operator JSON should contain direct `assets.avatar_url` and skill `icon_url` values. Use null when the image path is missing or remote lookup was skipped/failed.

Manifest should include:

- stage and operator schema versions and compiler version;
- Kengxxiao repository identity, locale, and local revision when available;
- HellaAssets repository identity, discovered default branch, immutable commit SHA, relevant paths, resolution status, and counts of resolved/missing avatars and skill icons;
- separate stage/operator counts, per-record statuses, and diagnostics.

Do not claim image SHA-256 hashes because the compiler does not download image bytes. If GitHub Contents metadata provides a Git blob SHA, it may be recorded with the correct name `git_blob_sha`.

Suggested statuses: `complete`, `partial`, `skipped`, and `failed`, consistent with existing semantics. Missing images or unresolved skills should not abort stage compilation or discard otherwise valid operator data.

### 8. Preserve stage behavior

Do not regress stage metadata, logical map geometry, routes, waves, fragments, actions, enemy references, restrictions, or diagnostics. Do not add HellaAssets stage screenshots or terrain assets in this task. Keep the existing stage schema version and backend importer contract stable.

### 9. Tests

Use fixture-based tests and mock HTTP responses. Ordinary test runs must not rely on GitHub or upstream checkouts.

Test at minimum:

- character table parsing as ID-keyed dictionary;
- operator normalization, rarity, phases, and inclusion policy;
- exact skill resolution and preserved slot order;
- normal ranks/mastery mapping from verified source structures;
- unresolved skills remain represented with diagnostics;
- GitHub default branch resolution and immutable commit resolution;
- avatar/skill directory listing, pagination, and bounded request count;
- exact `<operator_id>.png` mapping, with no suffixed variant fallback;
- skill icon URLs only when the source-to-filename mapping is proven;
- missing assets produce null URLs and diagnostics;
- GitHub outage/rate limit degrades cleanly without breaking stage compilation;
- skip-assets mode performs zero network calls;
- URLs contain the pinned SHA and correct encoded path;
- no tests or compiler path request raw image bytes or write image files;
- manifest contains remote source metadata and asset resolution counts;
- all existing stage pipeline regression tests still pass.

Run `uv run pytest` and existing lint/format/type checks. Report exact commands and actual results; do not claim a check passed unless executed.

### 10. Documentation and final report

Update README to describe local Kengxxiao data, remote-only HellaAssets lookup, GitHub API behavior, immutable URL format, filename matching, offline/skip mode, rate limits, optional `GITHUB_TOKEN`, source provenance, output JSON, and image rights limitations.

HellaAssets is publicly accessible but a public repository is not automatically a redistribution license. The current repository does not show a top-level license declaration. Do not claim its assets are freely redistributable. Direct URL references do not transfer ownership or grant rights; retain attribution and document that public/commercial usage requires separate rights review.

Final report must state:

1. what changed and where;
2. final operator/skill JSON contract;
3. CLI examples;
4. HellaAssets branch and commit used;
5. resolved/missing avatar and skill-icon counts;
6. tests/checks actually run and results;
7. network assumptions, limitations, and any source mappings not verified.

Do not expand into stage images, skins, full operator illustrations, or battle simulation. Implement the remote URL approach while keeping the existing stage compiler stable.

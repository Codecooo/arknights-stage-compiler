import json

from arknights_stage_compiler.compiler import Compiler
from arknights_stage_compiler.parser.normalizer import normalize_operators
from arknights_stage_compiler.remote_assets import HellaAssetsResolution

FULL_SHA = "fd2bfa4e5dd6f70112994631f5ef1f6a909ef981"


def playable_character(**overrides):
    value = {
        "name": "Test",
        "appellation": "Test",
        "rarity": "TIER_5",
        "profession": "CASTER",
        "subProfessionId": "corecaster",
        "position": "RANGED",
        "tagList": ["测试"],
        "isNotObtainable": True,
        "isSpChar": False,
        "phases": [{"maxLevel": 50}, {"maxLevel": 80}],
        "skills": [
            {
                "skillId": "skchr_test_1",
                "unlockCond": {"phase": "PHASE_1", "level": 1},
                "levelUpCostCond": [
                    {"unlockCond": {"phase": "PHASE_2", "level": 1}},
                    {"unlockCond": {"phase": "PHASE_2", "level": 1}},
                    {"unlockCond": {"phase": "PHASE_2", "level": 1}},
                ],
            }
        ],
    }
    value.update(overrides)
    return value


def test_operator_normalization_preserves_skill_ranks_and_order() -> None:
    characters = {"char_test": playable_character()}
    skill = {
        "skchr_test_1": {
            "levels": [
                {
                    "name": f"Rank {rank}",
                    "description": f"Description {rank}",
                }
                for rank in range(1, 11)
            ]
        }
    }

    operators, operator_ids, skipped, diagnostics = normalize_operators(
        characters,
        skill,
        avatar_names={"char_test.png"},
        skill_names={"skill_icon_skchr_test_1.png"},
        asset_commit=FULL_SHA,
    )

    assert operator_ids == ["char_test"]
    assert skipped == []
    assert diagnostics == []
    operator = operators[0]
    assert operator.rarity == 5
    assert [phase.phase_index for phase in operator.phases] == [0, 1]
    assert operator.assets.avatar_url.endswith(
        f"/{FULL_SHA}/operator/avatars/char_test.png"
    )
    assert len(operator.skills) == 1
    assert operator.skills[0].skill_index == 1
    assert [rank.rank_index for rank in operator.skills[0].normal_ranks] == [
        1,
        2,
        3,
        4,
        5,
        6,
        7,
    ]
    assert [rank.mastery_index for rank in operator.skills[0].mastery_ranks] == [
        1,
        2,
        3,
    ]
    assert operator.skills[0].icon_url.endswith(
        f"/{FULL_SHA}/operator/skills/skill_icon_skchr_test_1.png"
    )


def test_unobtainable_playable_operator_is_included() -> None:
    operators, _, skipped, _ = normalize_operators(
        {"char_limited": playable_character(isNotObtainable=True)},
        {},
    )
    assert len(operators) == 1
    assert skipped == []


def test_non_operator_records_are_skipped_with_reason() -> None:
    operators, _, skipped, diagnostics = normalize_operators(
        {
            "token_test": playable_character(
                profession="TOKEN",
                position="NONE",
                phases=[{"maxLevel": 10}],
            )
        },
        {},
    )
    assert operators == []
    assert skipped == ["token_test"]
    assert "skipped non-operator record" in diagnostics[0]


def test_unresolved_skill_remains_as_partial_slot() -> None:
    operators, _, _, diagnostics = normalize_operators(
        {"char_test": playable_character()},
        {},
    )
    assert len(operators) == 1
    assert operators[0].skills[0].skill_id == "skchr_test_1"
    assert operators[0].skills[0].normal_ranks == []
    assert any("unresolved or invalid in skill_table" in item for item in diagnostics)


def test_exact_avatar_and_no_suffixed_fallback() -> None:
    operators, _, _, diagnostics = normalize_operators(
        {"char_test": playable_character()},
        {"skchr_test_1": {"levels": [{"name": "Skill", "description": "Description"}]}},
        avatar_names={"char_test_2.png", "char_test_epoque#1.png"},
        skill_names=set(),
        asset_commit=FULL_SHA,
    )
    assert operators[0].assets.avatar_url is None
    assert diagnostics == []


def _write_operator_tables(root, characters, skills) -> None:
    excel = root / "zh_CN" / "gamedata" / "excel"
    excel.mkdir(parents=True)
    (excel / "character_table.json").write_text(json.dumps(characters))
    (excel / "skill_table.json").write_text(json.dumps(skills))


def _asset_resolution(
    *,
    avatar_status="complete",
    skill_status="complete",
    avatar_names=None,
    skill_names=None,
    resolution_status="complete",
):
    return HellaAssetsResolution(
        repository="HellaOrg/HellaAssets",
        default_branch="main",
        commit_sha=FULL_SHA,
        avatar_path="operator/avatars",
        skill_path="operator/skills",
        avatar_names=avatar_names or set(),
        skill_names=skill_names or set(),
        avatar_status=avatar_status,
        skill_status=skill_status,
        status=resolution_status,
        diagnostics=[],
    )


def test_manifest_accounts_for_valid_skipped_and_malformed_character_entries(
    tmp_path, monkeypatch
) -> None:
    from arknights_stage_compiler import compiler as compiler_module

    source = tmp_path / "source"
    playable = playable_character()
    _write_operator_tables(
        source,
        {
            "char_valid": playable,
            "token_entity": playable_character(
                profession="TOKEN",
                position="NONE",
            ),
            "char_malformed": {},
        },
        {"skchr_test_1": {"levels": [{"name": "Skill", "description": "Description"}]}},
    )
    monkeypatch.setattr(
        compiler_module.HellaAssetsResolver,
        "resolve",
        lambda self: _asset_resolution(),
    )

    results, assets = Compiler(source, tmp_path / "out").compile_operators()

    assert [result.operator_id for result in results] == [
        "char_valid",
        "token_entity",
        "char_malformed",
    ]
    assert [result.status for result in results] == ["complete", "skipped", "failed"]
    assert "invalid character record" in results[2].diagnostics[0]
    assert assets["considered_operator_count"] == 3
    assert assets["operator_status_counts"] == {
        "complete": 1,
        "partial": 0,
        "skipped": 1,
        "failed": 1,
    }


def test_missing_artwork_is_verified_missing_but_operator_stays_complete(
    tmp_path, monkeypatch
) -> None:
    from arknights_stage_compiler import compiler as compiler_module

    source = tmp_path / "source"
    _write_operator_tables(
        source,
        {"char_test": playable_character()},
        {"skchr_test_1": {"levels": [{"name": "Skill", "description": "Description"}]}},
    )
    monkeypatch.setattr(
        compiler_module.HellaAssetsResolver,
        "resolve",
        lambda self: _asset_resolution(
            avatar_names={"char_test_2.png"},
            skill_names=set(),
        ),
    )

    results, assets = Compiler(source, tmp_path / "out").compile_operators()
    output_path = tmp_path / "out" / results[0].output
    operator_json = json.loads(output_path.read_text())

    assert results[0].status == "complete"
    assert operator_json["assets"]["avatar_url"] is None
    assert operator_json["skills"][0]["icon_url"] is None
    assert assets["avatars"] == {
        "resolved_count": 0,
        "verified_missing_count": 1,
        "unresolved_count": 0,
    }
    assert assets["skill_icons"] == {
        "resolved_count": 0,
        "verified_missing_count": 1,
        "unresolved_count": 0,
    }


def test_skipped_and_incomplete_listings_count_candidates_as_unresolved(
    tmp_path, monkeypatch
) -> None:
    from arknights_stage_compiler import compiler as compiler_module

    source = tmp_path / "source"
    _write_operator_tables(
        source,
        {"char_test": playable_character()},
        {"skchr_test_1": {"levels": [{"name": "Skill", "description": "Description"}]}},
    )
    monkeypatch.setattr(
        compiler_module.HellaAssetsResolver,
        "resolve",
        lambda self: _asset_resolution(
            avatar_status="skipped",
            skill_status="incomplete",
            resolution_status="partial",
        ),
    )

    results, assets = Compiler(source, tmp_path / "out").compile_operators()

    assert results[0].status == "complete"
    assert assets["avatars"]["unresolved_count"] == 1
    assert assets["avatars"]["verified_missing_count"] == 0
    assert assets["skill_icons"]["unresolved_count"] == 1


def test_skip_assets_does_not_instantiate_resolver_and_counts_unresolved(
    tmp_path, monkeypatch
) -> None:
    from arknights_stage_compiler import compiler as compiler_module

    source = tmp_path / "source"
    _write_operator_tables(
        source,
        {"char_test": playable_character()},
        {"skchr_test_1": {"levels": [{"name": "Skill", "description": "Description"}]}},
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("remote resolver should not be constructed")

    monkeypatch.setattr(compiler_module, "HellaAssetsResolver", fail_if_called)
    results, assets = Compiler(
        source,
        tmp_path / "out",
        skip_remote_assets=True,
    ).compile_operators()

    assert results[0].status == "complete"
    assert assets["resolution_status"] == "skipped"
    assert assets["avatars"]["unresolved_count"] == 1
    assert assets["skill_icons"]["unresolved_count"] == 1

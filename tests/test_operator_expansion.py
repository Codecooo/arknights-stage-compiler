from arknights_stage_compiler.parser.normalizer import normalize_operators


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
        asset_commit="fd2bfa4e",
    )

    assert operator_ids == ["char_test"]
    assert skipped == []
    assert diagnostics == []
    operator = operators[0]
    assert operator.rarity == 5
    assert [phase.phase_index for phase in operator.phases] == [0, 1]
    assert operator.assets.avatar_url.endswith(
        "/fd2bfa4e/operator/avatars/char_test.png"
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
        "/fd2bfa4e/operator/skills/skill_icon_skchr_test_1.png"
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
    assert any("unresolved in skill_table" in item for item in diagnostics)


def test_exact_avatar_and_no_suffixed_fallback() -> None:
    operators, _, _, diagnostics = normalize_operators(
        {"char_test": playable_character()},
        {},
        avatar_names={"char_test_2.png", "char_test_epoque#1.png"},
        skill_names=set(),
        asset_commit="abcdef",
    )
    assert operators[0].assets.avatar_url is None
    assert any("exact HellaAssets avatar missing" in item for item in diagnostics)

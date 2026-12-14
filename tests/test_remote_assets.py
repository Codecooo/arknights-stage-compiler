import json
from io import BytesIO
from urllib.error import HTTPError

from arknights_stage_compiler.remote_assets import HellaAssetsResolver

COMMIT_SHA = "fd2bfa4e5dd6f70112994631f5ef1f6a909ef981"
ROOT_SHA = "1" * 40
OPERATOR_SHA = "2" * 40
AVATARS_SHA = "3" * 40
SKILLS_SHA = "4" * 40


class FakeResponse:
    def __init__(self, payload, headers=None) -> None:
        self.payload = payload
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def tree(entries, *, truncated=False):
    return {"tree": entries, "truncated": truncated}


def git_tree_opener(calls, *, avatar_truncated=False, skill_failure=None):
    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if url.endswith("/repos/HellaOrg/HellaAssets"):
            return FakeResponse({"default_branch": "assets-default"})
        if "/commits/" in url:
            return FakeResponse(
                {
                    "sha": COMMIT_SHA,
                    "commit": {"tree": {"sha": ROOT_SHA}},
                }
            )
        if url.endswith(f"/git/trees/{ROOT_SHA}"):
            return FakeResponse(
                tree([{"path": "operator", "type": "tree", "sha": OPERATOR_SHA}])
            )
        if url.endswith(f"/git/trees/{OPERATOR_SHA}"):
            return FakeResponse(
                tree(
                    [
                        {"path": "avatars", "type": "tree", "sha": AVATARS_SHA},
                        {"path": "skills", "type": "tree", "sha": SKILLS_SHA},
                    ]
                )
            )
        if url.endswith(f"/git/trees/{AVATARS_SHA}?recursive=1"):
            return FakeResponse(
                tree(
                    [
                        {"path": "char_test.png", "type": "blob"},
                        {"path": "char_test_2.png", "type": "blob"},
                        {"path": "nested/nested.png", "type": "blob"},
                        {"path": "directory", "type": "tree"},
                    ],
                    truncated=avatar_truncated,
                )
            )
        if url.endswith(f"/git/trees/{SKILLS_SHA}?recursive=1"):
            if skill_failure is not None:
                raise skill_failure
            return FakeResponse(
                tree(
                    [
                        {"path": "skill_icon_skchr_test_1.png", "type": "blob"},
                        {"path": "unrelated", "type": "commit"},
                    ]
                )
            )
        raise AssertionError(f"Unexpected API request: {url}")

    return opener


def test_resolver_walks_trees_from_default_branch_to_complete_directories() -> None:
    calls = []
    resolution = HellaAssetsResolver(opener=git_tree_opener(calls)).resolve()

    assert resolution.status == "complete"
    assert resolution.default_branch == "assets-default"
    assert resolution.commit_sha == COMMIT_SHA
    assert resolution.avatar_status == "complete"
    assert resolution.skill_status == "complete"
    assert resolution.avatar_names == {"char_test.png", "char_test_2.png"}
    assert resolution.skill_names == {"skill_icon_skchr_test_1.png"}
    assert len(calls) == 6
    assert all("/contents/" not in url for url in calls)
    assert all("raw.githubusercontent.com" not in url for url in calls)
    assert all(
        "/git/trees/" in url
        or "/commits/" in url
        or url.endswith("/repos/HellaOrg/HellaAssets")
        for url in calls
    )


def test_resolver_uses_explicit_ref_and_full_commit_sha() -> None:
    calls = []
    resolver = HellaAssetsResolver(
        ref="release branch",
        opener=git_tree_opener(calls),
    )
    result = resolver.resolve()

    assert result.commit_sha == COMMIT_SHA
    assert any("/commits/release%20branch" in url for url in calls)


def test_truncated_subtree_is_not_accepted_as_complete() -> None:
    calls = []
    result = HellaAssetsResolver(
        opener=git_tree_opener(calls, avatar_truncated=True)
    ).resolve()

    assert result.avatar_status == "incomplete"
    assert result.avatar_names == set()
    assert result.skill_status == "complete"
    assert result.skill_names == {"skill_icon_skchr_test_1.png"}
    assert "truncated" in result.diagnostics[0]


def test_directory_failure_preserves_other_complete_index_and_diagnostics() -> None:
    calls = []
    error = HTTPError(
        f"https://api.github.com/git/trees/{SKILLS_SHA}?recursive=1",
        403,
        "Forbidden",
        {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1234"},
        BytesIO(json.dumps({"message": "API rate limit exceeded"}).encode()),
    )
    result = HellaAssetsResolver(
        opener=git_tree_opener(calls, skill_failure=error)
    ).resolve()

    assert result.avatar_status == "complete"
    assert result.avatar_names == {"char_test.png", "char_test_2.png"}
    assert result.skill_status == "unresolved"
    assert any("HTTP 403 (rate limited)" in item for item in result.diagnostics)
    assert any("X-RateLimit-Remaining=0" in item for item in result.diagnostics)


def test_non_rate_limit_403_is_distinguished() -> None:
    def opener(request, timeout):
        raise HTTPError(
            request.full_url,
            403,
            "Forbidden",
            {"X-RateLimit-Remaining": "45"},
            BytesIO(b'{"message":"Resource not accessible"}'),
        )

    result = HellaAssetsResolver(opener=opener).resolve()
    assert result.status == "partial"
    assert any("HTTP 403 (request denied)" in item for item in result.diagnostics)
    assert any("message=Resource not accessible" in item for item in result.diagnostics)

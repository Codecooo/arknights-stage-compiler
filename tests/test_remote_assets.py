import json
from urllib.error import HTTPError

from arknights_stage_compiler.remote_assets import HellaAssetsResolver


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


def test_resolver_discovers_commit_and_paginated_directories() -> None:
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if url.endswith("/repos/HellaOrg/HellaAssets"):
            return FakeResponse({"default_branch": "main"})
        if "/commits/main" in url:
            return FakeResponse({"sha": "fd2bfa4e5dd6f70112994631f5ef1f6a909ef981"})
        if "/contents/operator/avatars?" in url:
            if url.endswith("&page=1"):
                return FakeResponse(
                    [{"name": "char_test.png", "type": "file"}],
                    {"link": '<https://api.github.com/page=2>; rel="next"'},
                )
            return FakeResponse(
                [{"name": "char_test_2.png", "type": "file"}],
            )
        if "/contents/operator/skills?" in url:
            return FakeResponse(
                [{"name": "skill_icon_skchr_test_1.png", "type": "file"}]
            )
        raise AssertionError(url)

    resolution = HellaAssetsResolver(opener=opener).resolve()

    assert resolution.status == "complete"
    assert resolution.default_branch == "main"
    assert resolution.commit_sha == "fd2bfa4e5dd6f70112994631f5ef1f6a909ef981"
    assert "char_test.png" in resolution.avatar_names
    assert "char_test_2.png" in resolution.avatar_names
    assert "skill_icon_skchr_test_1.png" in resolution.skill_names
    assert len([url for url in calls if "/contents/operator/" in url]) == 3


def test_resolver_accepts_explicit_ref() -> None:
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if url.endswith("/repos/HellaOrg/HellaAssets"):
            return FakeResponse({"default_branch": "main"})
        if "/commits/release" in url:
            return FakeResponse({"sha": "a" * 40})
        if "/contents/operator/avatars?" in url:
            return FakeResponse([])
        if "/contents/operator/skills?" in url:
            return FakeResponse([])
        raise AssertionError(url)

    resolution = HellaAssetsResolver(ref="release", opener=opener).resolve()

    assert resolution.commit_sha == "a" * 40
    assert any("/commits/release" in url for url in calls)


def test_resolver_rate_limit_returns_partial_resolution() -> None:
    def opener(request, timeout):
        raise HTTPError(request.full_url, 403, "rate limit", {}, None)

    resolution = HellaAssetsResolver(opener=opener).resolve()

    assert resolution.status == "partial"
    assert resolution.commit_sha is None
    assert "HTTP 403" in resolution.diagnostics[0]

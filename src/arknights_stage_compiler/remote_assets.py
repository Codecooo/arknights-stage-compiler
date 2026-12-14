import json
import os
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

GITHUB_API_ROOT = "https://api.github.com"
HELLO_ASSETS_REPOSITORY = "HellaOrg/HellaAssets"


@dataclass
class HellaAssetsResolution:
    repository: str
    default_branch: str | None
    commit_sha: str | None
    avatar_path: str
    skill_path: str
    avatar_names: set[str]
    skill_names: set[str]
    status: str
    diagnostics: list[str]


class HellaAssetsResolver:
    def __init__(
        self,
        ref: str | None = None,
        timeout_seconds: float = 10.0,
        opener=None,
    ) -> None:
        self.ref = ref
        self.timeout_seconds = timeout_seconds
        self.opener = opener or urlopen

    def _request_json(self, url: str) -> tuple[object, dict[str, str]]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "arknights-stage-compiler",
        }
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(url, headers=headers)
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                with self.opener(request, timeout=self.timeout_seconds) as response:
                    response_headers = {
                        key.lower(): value for key, value in response.headers.items()
                    }
                    return json.loads(response.read().decode("utf-8")), response_headers
            except HTTPError as exc:
                last_error = exc
                if exc.code in {403, 429}:
                    raise
                if exc.code < 500:
                    raise
            except (URLError, TimeoutError) as exc:
                last_error = exc
            if attempt < 2:
                time.sleep(0.1 * (attempt + 1))
        raise RuntimeError(f"HellaAssets GitHub API retry exhausted: {last_error}")

    def resolve(self) -> HellaAssetsResolution:
        avatar_path = "operator/avatars"
        skill_path = "operator/skills"
        diagnostics: list[str] = []
        try:
            repo_data, _ = self._request_json(
                f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
            )
            if not isinstance(repo_data, dict):
                raise TypeError("HellaAssets repository metadata is not a JSON object")
            default_branch = repo_data.get("default_branch")
            if not isinstance(default_branch, str) or not default_branch:
                raise ValueError("HellaAssets repository metadata lacks default_branch")

            ref = self.ref or default_branch
            commit_data, _ = self._request_json(
                f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
                f"/commits/{quote(ref, safe='')}"
            )
            if not isinstance(commit_data, dict):
                raise TypeError("HellaAssets commit metadata is not a JSON object")
            commit_sha = commit_data.get("sha")
            if not isinstance(commit_sha, str) or not commit_sha:
                raise ValueError("HellaAssets commit metadata lacks sha")

            avatar_names = self._list_directory(avatar_path, commit_sha)
            skill_names = self._list_directory(skill_path, commit_sha)
            return HellaAssetsResolution(
                repository=HELLO_ASSETS_REPOSITORY,
                default_branch=default_branch,
                commit_sha=commit_sha,
                avatar_path=avatar_path,
                skill_path=skill_path,
                avatar_names=avatar_names,
                skill_names=skill_names,
                status="complete",
                diagnostics=diagnostics,
            )
        except HTTPError as exc:
            reason = f"GitHub API HTTP {exc.code}"
            diagnostics.append(f"HellaAssets remote resolution failed: {reason}")
        except (URLError, TimeoutError, RuntimeError, TypeError, ValueError) as exc:
            diagnostics.append(f"HellaAssets remote resolution failed: {exc}")
        return HellaAssetsResolution(
            repository=HELLO_ASSETS_REPOSITORY,
            default_branch=None,
            commit_sha=None,
            avatar_path=avatar_path,
            skill_path=skill_path,
            avatar_names=set(),
            skill_names=set(),
            status="partial",
            diagnostics=diagnostics,
        )

    def _list_directory(self, directory: str, commit_sha: str) -> set[str]:
        names: set[str] = set()
        page = 1
        seen_urls: set[str] = set()
        while True:
            url = (
                f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
                f"/contents/{quote(directory, safe='/')}?"
                f"ref={quote(commit_sha, safe='')}&per_page=100&page={page}"
            )
            if url in seen_urls or page > 100:
                break
            seen_urls.add(url)
            data, headers = self._request_json(url)
            if not isinstance(data, list):
                raise TypeError(
                    f"HellaAssets directory {directory} is not a JSON array"
                )
            for entry in data:
                if not isinstance(entry, dict):
                    continue
                name = entry.get("name")
                entry_type = entry.get("type")
                if entry_type == "file" and isinstance(name, str):
                    names.add(name)
            link = headers.get("link", "")
            if 'rel="next"' not in link:
                break
            page += 1
        return names

import json
import os
import re
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

GITHUB_API_ROOT = "https://api.github.com"
HELLO_ASSETS_REPOSITORY = "HellaOrg/HellaAssets"
FULL_COMMIT_SHA = re.compile(r"[0-9a-fA-F]{40}\Z")


@dataclass
class HellaAssetsResolution:
    repository: str
    default_branch: str | None
    commit_sha: str | None
    avatar_path: str
    skill_path: str
    avatar_names: set[str]
    skill_names: set[str]
    avatar_status: str
    skill_status: str
    status: str
    diagnostics: list[str]


class GitHubApiError(RuntimeError):
    def __init__(self, status_code: int, diagnostic: str) -> None:
        super().__init__(diagnostic)
        self.status_code = status_code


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
                diagnostic = self._http_diagnostic(exc)
                if exc.code < 500 or attempt == 2:
                    raise GitHubApiError(exc.code, diagnostic) from exc
                last_error = GitHubApiError(exc.code, diagnostic)
            except (URLError, TimeoutError) as exc:
                last_error = exc
                if attempt == 2:
                    break
            if attempt < 2:
                time.sleep(0.1 * (attempt + 1))

        raise RuntimeError(f"GitHub API retry exhausted: {last_error}")

    @staticmethod
    def _http_diagnostic(error: HTTPError) -> str:
        try:
            body = json.loads(error.read().decode("utf-8"))
        except UnicodeDecodeError, json.JSONDecodeError, OSError:
            body = None
        message = body.get("message") if isinstance(body, dict) else None
        headers = {key.lower(): value for key, value in (error.headers or {}).items()}
        remaining = headers.get("x-ratelimit-remaining")
        reset = headers.get("x-ratelimit-reset")
        retry_after = headers.get("retry-after")
        rate_limited = error.code == 429 or (
            error.code == 403
            and (
                remaining == "0"
                or (isinstance(message, str) and "rate limit" in message.lower())
            )
        )
        label = "rate limited" if rate_limited else "request denied"
        details = [f"GitHub API HTTP {error.code} ({label})"]
        if isinstance(message, str) and message:
            details.append(f"message={message}")
        if remaining is not None:
            details.append(f"X-RateLimit-Remaining={remaining}")
        if reset is not None:
            details.append(f"X-RateLimit-Reset={reset}")
        if retry_after is not None:
            details.append(f"Retry-After={retry_after}")
        return "; ".join(details)

    def resolve(self) -> HellaAssetsResolution:
        avatar_path = "operator/avatars"
        skill_path = "operator/skills"
        diagnostics: list[str] = []
        avatar_names: set[str] = set()
        skill_names: set[str] = set()
        avatar_status = "unresolved"
        skill_status = "unresolved"
        default_branch: str | None = None
        commit_sha: str | None = None

        try:
            repo_data, _ = self._request_json(
                f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
            )
            if not isinstance(repo_data, dict):
                raise TypeError("repository metadata is not a JSON object")
            branch_value = repo_data.get("default_branch")
            if not isinstance(branch_value, str) or not branch_value:
                raise ValueError("repository metadata lacks default_branch")
            default_branch = branch_value

            ref = self.ref or default_branch
            commit_data, _ = self._request_json(
                f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
                f"/commits/{quote(ref, safe='')}"
            )
            if not isinstance(commit_data, dict):
                raise TypeError("commit metadata is not a JSON object")
            commit_sha_value = commit_data.get("sha")
            tree_data = commit_data.get("commit")
            root_tree = tree_data.get("tree") if isinstance(tree_data, dict) else None
            root_sha = root_tree.get("sha") if isinstance(root_tree, dict) else None
            if not isinstance(commit_sha_value, str) or not FULL_COMMIT_SHA.fullmatch(
                commit_sha_value
            ):
                raise ValueError("commit metadata lacks a full 40-character SHA")
            if not isinstance(root_sha, str) or not FULL_COMMIT_SHA.fullmatch(root_sha):
                raise ValueError("commit metadata lacks a full root tree SHA")
            commit_sha = commit_sha_value.lower()

            root_entries = self._fetch_tree(root_sha, recursive=False)
            operator_entry = self._find_tree(root_entries, "operator", "root")
            operator_entries = self._fetch_tree(operator_entry, recursive=False)
            directory_shas = {
                name: self._find_tree(operator_entries, name, "operator")
                for name in ("avatars", "skills")
            }
        except (
            GitHubApiError,
            URLError,
            TimeoutError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
            diagnostics.append(f"HellaAssets tree discovery failed: {exc}")
            return self._resolution(
                default_branch=default_branch,
                commit_sha=commit_sha,
                avatar_names=avatar_names,
                skill_names=skill_names,
                avatar_status=avatar_status,
                skill_status=skill_status,
                diagnostics=diagnostics,
            )

        listings = (
            (avatar_path, directory_shas["avatars"]),
            (skill_path, directory_shas["skills"]),
        )
        for directory, tree_sha in listings:
            try:
                names, complete = self._list_subtree(directory, tree_sha)
            except (
                GitHubApiError,
                URLError,
                TimeoutError,
                RuntimeError,
                TypeError,
                ValueError,
            ) as exc:
                diagnostics.append(f"HellaAssets {directory} listing failed: {exc}")
                continue
            if directory == avatar_path:
                avatar_names = names
                avatar_status = "complete" if complete else "incomplete"
            else:
                skill_names = names
                skill_status = "complete" if complete else "incomplete"
            if not complete:
                diagnostics.append(
                    f"HellaAssets {directory} recursive tree was truncated; "
                    "asset listing is incomplete"
                )

        return self._resolution(
            default_branch=default_branch,
            commit_sha=commit_sha,
            avatar_names=avatar_names,
            skill_names=skill_names,
            avatar_status=avatar_status,
            skill_status=skill_status,
            diagnostics=diagnostics,
        )

    def _fetch_tree(self, tree_sha: str, *, recursive: bool) -> list[dict[str, object]]:
        suffix = "?recursive=1" if recursive else ""
        url = (
            f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
            f"/git/trees/{quote(tree_sha, safe='')}{suffix}"
        )
        data, _ = self._request_json(url)
        if not isinstance(data, dict) or not isinstance(data.get("tree"), list):
            raise TypeError(f"Git tree {tree_sha} response is malformed")
        entries = data["tree"]
        if not all(isinstance(entry, dict) for entry in entries):
            raise TypeError(f"Git tree {tree_sha} contains a malformed entry")
        return entries

    @staticmethod
    def _find_tree(entries: list[dict[str, object]], name: str, parent: str) -> str:
        for entry in entries:
            if entry.get("path") == name and entry.get("type") == "tree":
                sha = entry.get("sha")
                if isinstance(sha, str) and FULL_COMMIT_SHA.fullmatch(sha):
                    return sha
        raise ValueError(f"Git tree {parent!r} has no {name!r} subtree")

    def _list_subtree(self, directory: str, tree_sha: str) -> tuple[set[str], bool]:
        data, _ = self._request_json(
            f"{GITHUB_API_ROOT}/repos/{HELLO_ASSETS_REPOSITORY}"
            f"/git/trees/{quote(tree_sha, safe='')}?recursive=1"
        )
        if not isinstance(data, dict):
            raise TypeError(f"HellaAssets {directory} tree is not a JSON object")
        truncated = data.get("truncated")
        entries = data.get("tree")
        if not isinstance(truncated, bool) or not isinstance(entries, list):
            raise TypeError(
                f"HellaAssets {directory} tree response lacks truncated/tree fields"
            )
        if truncated:
            return set(), False

        names: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("type") != "blob":
                continue
            path = entry.get("path")
            if isinstance(path, str) and "/" not in path:
                names.add(path)
        return names, True

    @staticmethod
    def _resolution(
        *,
        default_branch: str | None,
        commit_sha: str | None,
        avatar_names: set[str],
        skill_names: set[str],
        avatar_status: str,
        skill_status: str,
        diagnostics: list[str],
    ) -> HellaAssetsResolution:
        status = (
            "complete"
            if avatar_status == "complete" and skill_status == "complete"
            else "partial"
        )
        return HellaAssetsResolution(
            repository=HELLO_ASSETS_REPOSITORY,
            default_branch=default_branch,
            commit_sha=commit_sha,
            avatar_path="operator/avatars",
            skill_path="operator/skills",
            avatar_names=avatar_names,
            skill_names=skill_names,
            avatar_status=avatar_status,
            skill_status=skill_status,
            status=status,
            diagnostics=diagnostics,
        )

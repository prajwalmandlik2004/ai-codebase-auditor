"""GitHub integration: validate repos, download/clone, create branches, push PRs.

Uses the GitHub REST API via httpx. Repository contents are fetched via the tarball endpoint
(no local ``git`` binary required) and extracted to a temp directory. PR creation uses the
Git data API to create blobs, a tree, a commit, a branch ref, and finally a pull request.
"""
from __future__ import annotations

import asyncio
import io
import logging
import os
import tarfile
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


class GitHubError(Exception):
    """Raised when a GitHub API call fails in a way the caller should handle."""


class GitHubService:
    def __init__(self, access_token: Optional[str] = None) -> None:
        self._token = access_token

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    async def exchange_oauth_code(self, code: str) -> str:
        """Exchange an OAuth ``code`` for a GitHub access token."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://github.com/login/oauth/access_token",
                headers={"Accept": "application/json"},
                data={
                    "client_id": settings.github_client_id,
                    "client_secret": settings.github_client_secret,
                    "code": code,
                },
            )
        if resp.status_code != 200:
            raise GitHubError(f"OAuth exchange failed: {resp.text}")
        payload = resp.json()
        token = payload.get("access_token")
        if not token:
            raise GitHubError(f"OAuth exchange returned no token: {payload}")
        return token

    async def get_authenticated_user(self) -> Dict[str, Any]:
        """Return the authenticated user's profile."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{GITHUB_API}/user", headers=self._headers())
            if resp.status_code != 200:
                raise GitHubError(f"Failed to fetch user: {resp.text}")
            user = resp.json()
            # Email may be private; fetch primary verified email separately.
            if not user.get("email"):
                email_resp = await client.get(
                    f"{GITHUB_API}/user/emails", headers=self._headers()
                )
                if email_resp.status_code == 200:
                    for entry in email_resp.json():
                        if entry.get("primary") and entry.get("verified"):
                            user["email"] = entry.get("email")
                            break
            return user

    @staticmethod
    def parse_repo_identifier(
        github_repo_url: Optional[str], owner: Optional[str], repo: Optional[str]
    ) -> Tuple[str, str]:
        """Normalise inputs to an ``(owner, repo)`` tuple."""
        if owner and repo:
            return owner.strip(), repo.strip().removesuffix(".git")
        if github_repo_url:
            cleaned = github_repo_url.strip().removesuffix(".git")
            cleaned = cleaned.replace("https://github.com/", "").replace(
                "git@github.com:", ""
            )
            parts = [p for p in cleaned.split("/") if p]
            if len(parts) >= 2:
                return parts[-2], parts[-1]
        raise GitHubError("Could not parse repository identifier")

    async def get_repo(self, owner: str, repo: str) -> Dict[str, Any]:
        """Fetch repository metadata, validating that it exists and is accessible."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{GITHUB_API}/repos/{owner}/{repo}", headers=self._headers()
            )
        if resp.status_code == 404:
            raise GitHubError(f"Repository {owner}/{repo} not found or not accessible")
        if resp.status_code != 200:
            raise GitHubError(f"Failed to fetch repo: {resp.text}")
        return resp.json()

    async def get_head_sha(self, owner: str, repo: str, branch: str) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{GITHUB_API}/repos/{owner}/{repo}/git/ref/heads/{branch}",
                headers=self._headers(),
            )
        if resp.status_code != 200:
            raise GitHubError(f"Failed to fetch ref for {branch}: {resp.text}")
        return resp.json()["object"]["sha"]

    async def download_repo_tarball(
        self, owner: str, repo: str, ref: str, dest_dir: str
    ) -> str:
        """Download and extract a repository tarball into ``dest_dir``.

        Returns the path to the extracted repository root.
        """
        os.makedirs(dest_dir, exist_ok=True)
        url = f"{GITHUB_API}/repos/{owner}/{repo}/tarball/{ref}"
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=self._headers())
        if resp.status_code != 200:
            raise GitHubError(f"Failed to download tarball: HTTP {resp.status_code}")
        with tarfile.open(fileobj=io.BytesIO(resp.content), mode="r:gz") as tar:
            members = tar.getmembers()
            root_name = members[0].name.split("/")[0] if members else ""
            self._safe_extract(tar, dest_dir)
        extracted = os.path.join(dest_dir, root_name)
        if not os.path.isdir(extracted):
            raise GitHubError("Extraction failed: repository root not found")
        return extracted

    @staticmethod
    def _safe_extract(tar: tarfile.TarFile, dest: str) -> None:
        """Extract a tar safely, preventing path traversal outside ``dest``."""
        dest_abs = os.path.abspath(dest)
        for member in tar.getmembers():
            member_path = os.path.abspath(os.path.join(dest, member.name))
            if not member_path.startswith(dest_abs + os.sep) and member_path != dest_abs:
                raise GitHubError(f"Unsafe path in tarball: {member.name}")
        tar.extractall(dest)

    # ----- PR creation ---------------------------------------------------------------

    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        base_branch: str,
        new_branch: str,
        title: str,
        body: str,
        file_changes: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Create a branch with ``file_changes`` and open a PR against ``base_branch``.

        ``file_changes`` is a list of ``{"path", "content"}`` dicts (full new file contents).

        If the authenticated user has push access to ``owner/repo`` the branch is created there
        directly. Otherwise the repo is forked to the user's account, the branch is pushed to the
        fork, and the PR is opened cross-repo (``head = "<fork_owner>:<branch>"``). Returns the
        created PR's JSON.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            can_push = await self._has_push_access(client, owner, repo)

            if can_push:
                head_owner, head_repo = owner, repo
            else:
                me = await self._get_login(client)
                await self._ensure_fork(client, owner, repo, me)
                head_owner, head_repo = me, repo

            # Base the new branch on the upstream base branch. Fork networks share git objects,
            # so the upstream base SHA/tree are resolvable from the fork too — this keeps the PR
            # diff limited to our changes even if the fork was previously stale.
            base_sha = await self._get_ref_sha(client, owner, repo, base_branch)
            base_commit = await self._get_commit(client, owner, repo, base_sha)
            base_tree_sha = base_commit["tree"]["sha"]

            tree_items = []
            for change in file_changes:
                blob_sha = await self._create_blob(
                    client, head_owner, head_repo, change["content"]
                )
                tree_items.append(
                    {
                        "path": change["path"],
                        "mode": "100644",
                        "type": "blob",
                        "sha": blob_sha,
                    }
                )

            new_tree_sha = await self._create_tree(
                client, head_owner, head_repo, base_tree_sha, tree_items
            )
            new_commit_sha = await self._create_commit(
                client, head_owner, head_repo, title, new_tree_sha, base_sha
            )
            await self._create_ref(
                client, head_owner, head_repo, new_branch, new_commit_sha
            )

            head_ref = new_branch if can_push else f"{head_owner}:{new_branch}"
            pr_resp = await client.post(
                f"{GITHUB_API}/repos/{owner}/{repo}/pulls",
                headers=self._headers(),
                json={
                    "title": title,
                    "body": body,
                    "head": head_ref,
                    "base": base_branch,
                },
            )
            if pr_resp.status_code not in (200, 201):
                raise GitHubError(f"Failed to open PR: {pr_resp.text}")
            return pr_resp.json()

    async def _has_push_access(
        self, client: httpx.AsyncClient, owner: str, repo: str
    ) -> bool:
        """Return whether the authenticated user can push to ``owner/repo``."""
        resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}", headers=self._headers()
        )
        if resp.status_code != 200:
            return False
        permissions = resp.json().get("permissions") or {}
        return bool(permissions.get("push") or permissions.get("admin"))

    async def _get_login(self, client: httpx.AsyncClient) -> str:
        """Return the authenticated user's login."""
        resp = await client.get(f"{GITHUB_API}/user", headers=self._headers())
        if resp.status_code != 200:
            raise GitHubError("Could not resolve authenticated user for forking")
        return resp.json()["login"]

    async def _ensure_fork(
        self, client: httpx.AsyncClient, owner: str, repo: str, me: str
    ) -> Dict[str, Any]:
        """Ensure a fork of ``owner/repo`` exists under ``me`` and is ready to use.

        Forking is asynchronous on GitHub, so after requesting the fork we poll until the new
        repository responds. If a fork already exists it is reused (the call is idempotent).
        """
        existing = await client.get(
            f"{GITHUB_API}/repos/{me}/{repo}", headers=self._headers()
        )
        if existing.status_code == 200 and existing.json().get("fork"):
            return existing.json()

        fork_resp = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/forks", headers=self._headers()
        )
        if fork_resp.status_code not in (200, 201, 202):
            raise GitHubError(f"Failed to fork repository: {fork_resp.text}")

        for _ in range(20):
            check = await client.get(
                f"{GITHUB_API}/repos/{me}/{repo}", headers=self._headers()
            )
            if check.status_code == 200:
                return check.json()
            await asyncio.sleep(2)
        raise GitHubError("Fork was not ready in time; please retry the push")

    async def _get_ref_sha(
        self, client: httpx.AsyncClient, owner: str, repo: str, branch: str
    ) -> str:
        resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/ref/heads/{branch}",
            headers=self._headers(),
        )
        if resp.status_code != 200:
            raise GitHubError(f"Failed to read base ref: {resp.text}")
        return resp.json()["object"]["sha"]

    async def _get_commit(
        self, client: httpx.AsyncClient, owner: str, repo: str, sha: str
    ) -> Dict[str, Any]:
        resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/commits/{sha}",
            headers=self._headers(),
        )
        if resp.status_code != 200:
            raise GitHubError(f"Failed to read base commit: {resp.text}")
        return resp.json()

    async def _create_blob(
        self, client: httpx.AsyncClient, owner: str, repo: str, content: str
    ) -> str:
        resp = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/blobs",
            headers=self._headers(),
            json={"content": content, "encoding": "utf-8"},
        )
        if resp.status_code not in (200, 201):
            raise GitHubError(f"Failed to create blob: {resp.text}")
        return resp.json()["sha"]

    async def _create_tree(
        self,
        client: httpx.AsyncClient,
        owner: str,
        repo: str,
        base_tree_sha: str,
        tree_items: List[Dict[str, Any]],
    ) -> str:
        resp = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees",
            headers=self._headers(),
            json={"base_tree": base_tree_sha, "tree": tree_items},
        )
        if resp.status_code not in (200, 201):
            raise GitHubError(f"Failed to create tree: {resp.text}")
        return resp.json()["sha"]

    async def _create_commit(
        self,
        client: httpx.AsyncClient,
        owner: str,
        repo: str,
        message: str,
        tree_sha: str,
        parent_sha: str,
    ) -> str:
        resp = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/commits",
            headers=self._headers(),
            json={"message": message, "tree": tree_sha, "parents": [parent_sha]},
        )
        if resp.status_code not in (200, 201):
            raise GitHubError(f"Failed to create commit: {resp.text}")
        return resp.json()["sha"]

    async def _create_ref(
        self,
        client: httpx.AsyncClient,
        owner: str,
        repo: str,
        branch: str,
        commit_sha: str,
    ) -> None:
        resp = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/refs",
            headers=self._headers(),
            json={"ref": f"refs/heads/{branch}", "sha": commit_sha},
        )
        if resp.status_code not in (200, 201):
            raise GitHubError(f"Failed to create branch ref: {resp.text}")

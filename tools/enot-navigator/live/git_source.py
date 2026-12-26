"""Windows-friendly, read-only Git fallback for the navigator."""

import io
import os
from pathlib import Path
import re
import shutil
import subprocess


_REMOTE = "https://github.com/myenotshop/Crypto.git"
_FETCH = ("fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
          "--no-auto-maintenance", "--no-write-fetch-head", "--filter=blob:none")


class GitSource:
    def __init__(self, cache_dir: Path):
        self._git = shutil.which("git.exe" if os.name == "nt" else "git")
        if os.name=="nt" and not self._git:
            candidate=Path(os.getenv("ProgramFiles", r"C:\Program Files"))/"Git"/"cmd"/"git.exe"
            if candidate.is_file(): self._git=str(candidate)
        if not self._git:
            raise RuntimeError("git_missing")
        self._repo = cache_dir / "navigator-v1.git"
        self._main = self._loaded = None
        try:
            self._repo.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker = self._repo / "navigator-cache"
            if not marker.is_file():
                if any(self._repo.iterdir()):
                    raise RuntimeError("git_format")  # Never reinitialize another clone.
                self._run("init", "--bare", "--template=", "--initial-branch=main", ".")
                self._run("config", "--local", "remote.origin.url", _REMOTE)
                self._run("config", "--local", "remote.origin.promisor", "true")
                self._run("config", "--local", "remote.origin.partialclonefilter", "blob:none")
                marker.touch()
        except OSError:
            raise RuntimeError("git_access") from None

    def _run(self, *args, data=b"", capabilities=False):
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("GIT_", "GCM_", "SSH_ASKPASS"))}
        env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", GCM_GUI_PROMPT="0",
                   GIT_ALLOW_PROTOCOL=_REMOTE.split(":", 1)[0], GIT_NO_REPLACE_OBJECTS="1",
                   LC_ALL="C")
        if capabilities:
            env["GIT_TRACE_PACKET"] = "1"
        cmd = [self._git, "--git-dir=.", "--literal-pathspecs",
               "-c", "core.hooksPath=/dev/null", "-c", "core.askPass=",
               "-c", "credential.interactive=false", "-c", "protocol.version=2",
               "-c", "http.followRedirects=false", *args]
        try:
            result = subprocess.run(
                cmd, cwd=self._repo, env=env, input=data, capture_output=True, timeout=45,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired):
            raise RuntimeError("git_access") from None
        if result.returncode:
            raise RuntimeError("git_access")
        # Git silently falls back to a full transfer on some older servers.
        # Check the v2 capability advertisement *before* the first fetch.
        if capabilities and not re.search(rb"packet:\s+\S+< fetch=[^\r\n]*\bfilter\b", result.stderr):
            raise RuntimeError("git_format")
        return result.stdout

    def probe(self) -> tuple[str, list[dict]]:
        self._main = None
        if self._run("ls-remote", "--get-url", "origin").strip() != _REMOTE.encode():
            raise RuntimeError("git_format")
        ref = self._run("ls-remote", "--refs", "--exit-code", "origin",
                        "refs/heads/main", capabilities=True)
        match = re.fullmatch(rb"([0-9a-f]{40})\trefs/heads/main", ref.strip())
        if not match:
            raise RuntimeError("git_format")
        self._main = match[1].decode("ascii")
        # Git has no reliable PR titles, draft flags or review state.
        return self._main, []

    def read(self, sha: str, paths: list[str]) -> dict[str, str]:
        if not self._main or sha != self._main:
            raise RuntimeError("git_format")
        if not paths:
            return {}
        for path in paths:
            if (not isinstance(path, str) or re.search(r"[\x00-\x1f:\\]", path)
                    or any(part in ("", ".", "..") for part in path.split("/"))):
                raise RuntimeError("git_format")
        if self._loaded != sha:
            self._run(*_FETCH, "--depth=1", "origin", sha)
            self._loaded = sha

        return self._selected(sha,paths)

    def _selected(self,sha,paths):
        try:
            # Only exact regular files, never trees, links or submodules.
            entries = self._run("ls-tree", "-z", sha, "--", *paths)
            files = {}
            for entry in entries.split(b"\0"):
                if entry:
                    info, raw_name = entry.split(b"\t", 1)
                    mode, kind, oid = info.split()
                    name = raw_name.decode("utf-8")
                    if name in paths and mode in (b"100644", b"100755") and kind == b"blob":
                        files[name] = oid
            if not files:
                return {}

            # Request all selected blobs together instead of a round trip per file.
            ids = dict.fromkeys(files.values())
            request = b"".join(oid + b"\n" for oid in ids)
            self._run(*_FETCH, "--stdin", "origin", data=request)
            stream = io.BytesIO(self._run("cat-file", "--batch", data=request))
            content = {}
            for oid in ids:
                obj, kind, size = stream.readline().split()
                payload = stream.read(int(size))
                if obj != oid or kind != b"blob" or stream.read(1) != b"\n":
                    raise ValueError
                content[oid] = payload.decode("utf-8-sig")
            return {name: content[oid] for name, oid in files.items()}
        except ValueError:
            raise RuntimeError("git_format") from None

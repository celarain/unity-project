"""Publish the committed game and wiki branches to separate private repositories."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], encoding="utf8").strip()


def github(path, *args):
    return json.loads(subprocess.check_output(
        ["gh", "api", "--hostname", "github.com", path, *args], encoding="utf8"))


def protocol():
    choice = subprocess.check_output(
        ["gh", "config", "get", "git_protocol", "--host", "github.com"], encoding="utf8").strip()
    require(choice in ("ssh", "https"), "Check the GitHub CLI Git protocol.")
    return choice


def workspace(game):
    game = Path(game).absolute()
    wiki = game.with_name(game.name + "-wiki")
    require(game.parent.name != "_worktrees" and re.fullmatch(r"[a-z][a-z0-9-]*", game.name),
            "Use the primary game folder.")
    for repo in (game, wiki):
        require(repo.resolve(strict=True) == repo and (repo / ".git").is_dir()
                and Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo,
                f"Expected an independent checkout at {repo}")
    cfg = json.loads((wiki / "config.json").read_text("utf-8-sig"))
    require(cfg.get("slug") == game.name and (game / "ProjectSettings/ProjectVersion.txt").is_file(),
            "Game and wiki do not match.")
    return game, wiki


def check_private(full_name, metadata):
    require(metadata.get("full_name") == full_name and metadata.get("private") is True
            and metadata.get("visibility") == "private" and not metadata.get("archived"),
            f"Expected an active private repository at github.com/{full_name}")


def prepare(repo, owner):
    name = f"{owner}/{repo.name}"
    branch = git(repo, "symbolic-ref", "--short", "HEAD")
    tip = git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    remotes = git(repo, "remote").splitlines()
    urls = (f"https://github.com/{name}.git", f"git@github.com:{name}.git")
    if not remotes:
        # Creation fails on a name collision. Never adopt an unrelated existing repository.
        transport = protocol()
        created = github("user/repos", "--method", "POST", "-f", f"name={repo.name}", "-F", "private=true")
        check_private(name, created)
        git(repo, "remote", "add", "origin", urls[1 if transport == "ssh" else 0])
    require(not remotes or "origin" in remotes, f"Check existing remotes in {repo}")
    fetch = git(repo, "remote", "get-url", "--all", "origin")
    push = git(repo, "remote", "get-url", "--push", "--all", "origin")
    allowed = {*urls, *(u.removesuffix(".git") for u in urls)}
    require(fetch in allowed and push in allowed, f"Check origin for {name} before publishing.")
    require(git(repo, "config", "--type=bool", "--default=false", "--get", "remote.origin.mirror") == "false",
            f"Mirror push disabled for {name}")
    check_private(name, github("repos/" + name))
    return repo, name, branch, tip


def sync(game):
    roots = workspace(game)
    owner = github("user")["login"]
    require(re.fullmatch(r"[A-Za-z0-9-]+", owner), "Invalid account.")
    targets = [prepare(repo, owner) for repo in roots]
    for repo, name, branch, tip in targets:
        ref = "refs/heads/" + branch
        print(f"Syncing {name} {branch} {tip}", flush=True)
        check_private(name, github("repos/" + name))
        require(git(repo, "rev-parse", ref) == tip, f"Branch changed in {repo}")
        git(repo, "-c", "push.followTags=false", "push", "--recurse-submodules=no", "--set-upstream",
            "origin", f"{ref}:{ref}")
        remote = git(repo, "ls-remote", "--exit-code", "--heads", "origin", ref)
        require(remote == f"{tip}\t{ref}" and git(repo, "rev-parse", ref) == tip,
                f"Unexpected revision for {name} {branch}")
        check_private(name, github("repos/" + name))
        print(f"Verified private https://github.com/{name} {branch} {tip}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    try:
        sync(parser.parse_args().game)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Private sync incomplete. Check remotes and local branches. {exc}")

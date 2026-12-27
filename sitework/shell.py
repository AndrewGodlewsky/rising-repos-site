"""How the workflow's scripts run git and GitHub's CLI.

Every script reaches both through `run`, and through nothing else. A test replaces `run` with a stand-in that
answers from a list, so that no test reaches GitHub, pushes, or merges.

A script that needs a checkout of its own makes it with `worktree`, which is the one place that makes one.
"""

import contextlib
import datetime
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


COMMAND_FAILED = 5
"""What `sitework` exits with when a git, gh, or Orca command it needed failed. It is no command's own result: gh
exits 2 for a command that was cancelled and 4 for one that needs a login, where `loop land` means by 2 a merge whose
follow failed, and `loop start` by 4 a run at work (#476)."""


class Failed(Exception):
    """A command exited with something other than 0. Its message is the command and what it printed, and `code` is
    what it exited with."""

    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code


def run(
    *command: str,
    cwd: Path | None = None,
    check: bool = True,
    stdin: str | Path | None = None,
    env: dict[str, str] | None = None,
    both: bool = False,
) -> str:
    """Run `command` in `cwd`, which is the repository when none is given, and give what it printed, without the
    white space at its ends. A command that fails raises `Failed`, unless `check` is false. `env` adds to the
    environment the command gets. With `both`, what it wrote to its error stream follows what it printed: the
    tests' runner writes its count of tests there.

    What a command prints is read as UTF-8, which is what git and gh write. A Python that is piped writes the
    machine's own encoding on Windows unless it is told otherwise, so each command is told, and a byte that is
    still not UTF-8 is replaced and never stops the script that reads it.

    `stdin` is what the command reads as its standard input. Text is written to it as UTF-8, with each line's end
    as the machine writes one. A file is handed to the command as it is, so that the command reads the file's own
    bytes: that is how what one command wrote reaches another with no byte replaced and no line's end rewritten
    on the way."""
    with contextlib.ExitStack() as opened:
        reads = {"stdin": opened.enter_context(stdin.open("rb"))} if isinstance(stdin, Path) else {"input": stdin}
        done = subprocess.run(
            command,
            cwd=cwd or ROOT,
            **reads,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONUTF8": "1", **(env or {})},
        )
    if check and done.returncode != 0:
        raise Failed(
            f"{' '.join(command)}: exit {done.returncode}\n{done.stdout}{done.stderr}".strip(), done.returncode
        )
    return (done.stdout + done.stderr if both else done.stdout).strip()


def git(*arguments: str, cwd: Path | None = None, check: bool = True) -> str:
    return run("git", *arguments, cwd=cwd, check=check)


SPENT = re.compile(r"rate limit.*\(HTTP (403|429)\)|HTTP (403|429).*rate limit", re.IGNORECASE)
"""How `gh` says that GitHub refused it for the account's rate limit: a 403 or a 429 whose message names the limit.
The limit is the account's, and shared with every tool that uses its login, so a run meets it spent by others
(#326)."""


def gh(*arguments: str, stdin: str | None = None, check: bool = True) -> str:
    """Run GitHub's CLI. A refusal for the spent rate limit raises `Failed` with one line that says so and when the
    limit resets, so that a script that catches `Failed` prints that line and no traceback, and the run waits for
    the reset and runs the command again, as docs/workflow/README.md, "For every stage", says (#326)."""
    try:
        return run("gh", *arguments, stdin=stdin, check=check)
    except Failed as error:
        if not SPENT.search(str(error)):
            raise
        words = " ".join(argument for argument in arguments[:2] if not argument.startswith("-"))
        raise Failed(f"gh {words}: the account's GitHub rate limit is spent{resets()}.", error.code) from None


def resets() -> str:
    """When the spent part of the account's limit is whole again, as `, until HH:MM UTC`, or nothing when that
    cannot be read. `gh api rate_limit` does not count against the limit, and still answers once it is spent."""
    try:
        resources = json.loads(run("gh", "api", "rate_limit"))["resources"].values()
    except Failed, ValueError, KeyError, AttributeError:
        return ""
    spent = [part["reset"] for part in resources if part.get("remaining") == 0 and "reset" in part]
    if not spent:
        return ""
    return f", until {datetime.datetime.fromtimestamp(max(spent), datetime.UTC):%H:%M} UTC"


def gh_json(*arguments: str):
    """What a `gh` command that was asked for JSON printed, read."""
    return json.loads(gh(*arguments))


@contextlib.contextmanager
def worktree(start: str, *options: str) -> Iterator[Path]:
    """A checkout of `start` in a temporary folder, as a worktree of this repository, for the length of a block.

    A script that commits, or that runs the code of another commit, does it there and never in the folder the
    agent works in. That folder may hold a feature's branch and work that is not committed, and a script that
    switched its branch or wrote into it would lose or change what the agent has. So the agent's own tree is left
    as it is, and nothing in it rides along in what the script commits.

    `options` are `git worktree add`'s own. With none the checkout is on no branch, which is all that reading a
    commit needs. The worktree is removed when the block ends, also when the block ends with an error."""
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder) / "tree"
        git("worktree", "add", *(options or ("--detach",)), str(tree), start)
        try:
            yield tree
        finally:
            git("worktree", "remove", "--force", str(tree))

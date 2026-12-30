"""The deploy workflow keeps the build apart from the upload.

The daily data push can change any file in this repository except a workflow.
So nothing it can change may run in the job that holds the Cloudflare
credential. Each test below names one thing the workflow has to guarantee.
"""

import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml
from helpers import FULL_SHA, SECRET, load_workflow, step_named, step_using


def actions(job: dict) -> set[str]:
    return {step["uses"].split("@")[0] for step in job["steps"] if "uses" in step}


def uploads(job: dict) -> dict[str, dict]:
    """Each artifact the job uploads, by its name: the step that uploads it."""
    steps = [step for step in job["steps"] if step.get("uses", "").startswith("actions/upload-artifact@")]
    return {step["with"]["name"]: step for step in steps}


WORKER = "Upload the same files to Workers"


class TheWorkflow(unittest.TestCase):
    def setUp(self):
        self.workflow = load_workflow("deploy.yml")
        self.build = self.workflow["jobs"]["build"]
        self.deploy = self.workflow["jobs"]["deploy"]

    def test_it_has_a_build_job_and_a_deploy_job_and_nothing_else(self):
        self.assertEqual(set(self.workflow["jobs"]), {"build", "deploy"})
        self.assertEqual(self.deploy["needs"], "build")

    def test_no_job_gets_a_permission_it_does_not_ask_for(self):
        self.assertEqual(self.workflow["permissions"], {})

    def test_the_build_job_can_only_read_the_repository(self):
        self.assertEqual(self.build["permissions"], {"contents": "read"})
        self.assertIs(step_using(self.build, "actions/checkout")["with"]["persist-credentials"], False)

    def test_the_build_job_references_no_secret(self):
        self.assertIsNone(SECRET.search(yaml.safe_dump(self.build)))
        self.assertNotIn("environment", self.build)

    def test_the_build_job_hands_its_output_to_the_deploy_job_as_an_artifact(self):
        upload = uploads(self.build)["site"]["with"]
        download = step_using(self.deploy, "actions/download-artifact")["with"]
        self.assertEqual(upload["path"], "dist")
        self.assertEqual(download["name"], upload["name"])

    def test_the_build_job_runs_every_check_before_it_builds_the_pages(self):
        steps = [step.get("name") for step in self.build["steps"]]
        self.assertEqual(
            step_named(self.build, "Run the checks")["run"], "uv run --locked python -m sitework check --suite"
        )
        self.assertLess(steps.index("Run the checks"), steps.index("Build the pages"))

    def test_the_pictures_are_taken_and_kept_on_a_pull_request_alone_and_no_upload_waits_for_them(self):
        pictures = step_named(self.build, "Take the pictures")
        kept = uploads(self.build)["pictures"]
        for step in (pictures, kept):
            self.assertEqual(step["if"], "github.event_name == 'pull_request'")
        self.assertIn("python -m sitework pictures", pictures["run"])
        self.assertEqual(kept["with"]["path"], "pictures")
        steps = self.build["steps"]
        self.assertLess(steps.index(uploads(self.build)["site"]), steps.index(pictures))

    def test_the_deploy_job_does_not_check_out_the_repository(self):
        self.assertEqual(actions(self.deploy), {"actions/download-artifact"})

    def test_the_deploy_job_runs_a_wrangler_whose_version_is_pinned_in_this_file(self):
        command = step_named(self.deploy, "Upload to Cloudflare Pages")["run"]
        self.assertRegex(command, r"--package=wrangler@\d+\.\d+\.\d+ ")
        self.assertRegex(command, r"--before=\d{4}-\d{2}-\d{2} ")
        self.assertIn("--ignore-scripts", command)

    def test_only_the_newest_production_build_can_supply_the_optional_static_worker_without_moving_routes(self):
        steps = [step.get("name") for step in self.deploy["steps"]]
        self.assertIn(WORKER, steps)
        check = step_named(self.deploy, "Check main again before the Workers upload")
        self.assertEqual(
            check["if"],
            "steps.newest.outputs.newest == 'true' && env.PAGES_BRANCH == 'main' && vars.WORKERS_STATIC_ASSETS == 'on'",
        )
        self.assertEqual(check["run"], step_named(self.deploy, "Upload only the newest push")["run"])
        self.assertLess(steps.index("Upload to Cloudflare Pages"), steps.index(check["name"]))
        self.assertEqual(steps.index(check["name"]) + 1, steps.index(WORKER))
        self.assertLess(steps.index(WORKER), steps.index(PING))
        upload = step_named(self.deploy, WORKER)
        self.assertEqual(upload["if"], f"steps.{check['id']}.outputs.newest == 'true'")
        script = upload["run"]
        config = script.split("cat <<'EOF' > wrangler.toml\n")[1].split("\nEOF\n")[0]
        self.assertEqual(
            tomllib.loads(config),
            {
                "name": "risingrepos-static",
                "compatibility_date": "2026-10-28",
                "workers_dev": False,
                "preview_urls": False,
                "assets": {"directory": "./site", "not_found_handling": "404-page"},
            },
        )
        pages = step_named(self.deploy, "Upload to Cloudflare Pages")["run"]
        self.assertEqual(
            script.split("\nEOF\n")[1].strip(),
            pages.split("wrangler pages deploy")[0] + "wrangler deploy --config wrangler.toml",
        )

    def test_the_deploy_job_uploads_only_static_files(self):
        steps = [step.get("name") for step in self.deploy["steps"]]
        check = step_named(self.deploy, "Refuse code that would run on Cloudflare")["run"]
        for forbidden in ("site/_worker.js", "site/_redirects", "site/_routes.json", "site/_headers", "site/functions"):
            self.assertIn(forbidden, check)
        self.assertIn("find site -type l", check)
        self.assertIn("! -name '*.html'", check)
        for name in ("favicon.ico", "favicon.svg", "site.webmanifest"):
            self.assertIn(f"! -path 'site/{name}'", check)
            self.assertNotIn(f"! -name '*.{name.split('.')[-1]}'", check)
        self.assertLess(
            steps.index("Refuse code that would run on Cloudflare"), steps.index("Upload to Cloudflare Pages")
        )

    def test_the_deploy_job_writes_security_headers_itself_after_checking_the_artifact(self):
        steps = [step.get("name") for step in self.deploy["steps"]]
        headers = step_named(self.deploy, "Write security headers")["run"]
        for line in (
            "X-Frame-Options: DENY",
            "X-Content-Type-Options: nosniff",
            "Referrer-Policy: no-referrer",
            "Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()",
        ):
            self.assertIn(line, headers)
        self.assertLess(steps.index("Refuse code that would run on Cloudflare"), steps.index("Write security headers"))
        self.assertLess(steps.index("Write security headers"), steps.index("Upload to Cloudflare Pages"))

    def test_the_header_policy_allows_inline_script_and_style_data_images_and_type_and_the_sites_own_address(self):
        """And nothing else (#353). A browser holds a page to this policy and to the page's own at once, so this one
        is a wall behind the page's own, which the build writes. It lists no hash: a hash beside 'unsafe-inline'
        switches 'unsafe-inline' off, and the page's own policy is what allows the one script, by its hash. No page
        may be framed, which a page's own policy cannot say."""
        headers = step_named(self.deploy, "Write security headers")["run"].splitlines()
        policy, svg = [line.strip() for line in headers if line.strip().startswith("Content-Security-Policy:")]
        self.assertEqual(headers[headers.index("/favicon.svg") + 1].strip(), svg)
        self.assertEqual(svg, "Content-Security-Policy: default-src 'none'; sandbox")
        self.assertEqual(
            headers[headers.index("/site.webmanifest") + 1].strip(), "Content-Type: application/manifest+json"
        )
        self.assertEqual(
            policy.removeprefix("Content-Security-Policy: ").split("; "),
            [
                "default-src 'none'",
                "script-src 'unsafe-inline'",
                "style-src 'unsafe-inline'",
                "img-src data: 'self'",
                "manifest-src 'self'",
                "font-src data:",
                "connect-src 'self'",
                "base-uri 'none'",
                "form-action 'none'",
                "frame-ancestors 'none'",
            ],
        )

    def test_the_cloudflare_credential_comes_from_the_deploy_environment_and_only_the_deploy_job_has_it(self):
        self.assertEqual(self.deploy["environment"], "deploy")
        self.assertEqual(self.deploy["permissions"], {})
        for name, token in (
            ("Upload to Cloudflare Pages", "${{ secrets.CLOUDFLARE_API_TOKEN }}"),
            (WORKER, "${{ secrets.STATIC_WORKER_TOKEN }}"),
        ):
            upload = step_named(self.deploy, name)
            self.assertEqual(
                upload.pop("env"),
                {
                    "CLOUDFLARE_API_TOKEN": token,
                    "CLOUDFLARE_ACCOUNT_ID": "${{ secrets.CLOUDFLARE_ACCOUNT_ID }}",
                    "WRANGLER_SEND_METRICS": "false",
                },
            )
        self.assertIsNone(SECRET.search(yaml.safe_dump(self.deploy)))
        self.assertIsNone(SECRET.search(yaml.safe_dump(self.workflow.get("env", {}))))

    def test_a_push_to_main_deploys_and_a_pull_request_only_builds(self):
        self.assertEqual(self.workflow["on"]["push"]["branches"], ["main"])
        self.assertIn("pull_request", self.workflow["on"])
        self.assertEqual(set(self.workflow["on"]), {"push", "pull_request", "workflow_dispatch"})
        # A run started by hand deploys main alone, for a push whose own run GitHub lost (RisingRepos#354). It takes
        # no input, so it builds only what the branch holds.
        self.assertIsNone(self.workflow["on"]["workflow_dispatch"])
        self.assertEqual(
            self.deploy["if"],
            "(github.event_name == 'push' || github.event_name == 'workflow_dispatch') "
            "&& github.ref == 'refs/heads/main'",
        )
        self.assertNotIn("if", self.build)

    def test_every_push_to_main_starts_a_run_whatever_it_changes(self):
        # A run uploads only while its commit is the head of main. A push that started no run would move the head
        # and leave the run beneath it with nothing to upload, so no path is left out of what starts one.
        self.assertEqual(self.workflow["on"]["push"], {"branches": ["main"]})
        self.assertIsNone(self.workflow["on"]["pull_request"])

    def test_uploads_go_to_the_production_branch_since_go_live(self):
        self.assertEqual(self.workflow["env"]["PAGES_BRANCH"], "main")
        command = step_named(self.deploy, "Upload to Cloudflare Pages")["run"]
        self.assertIn('--project-name=risingrepos --branch="$PAGES_BRANCH"', command)

    def test_of_two_pushes_to_main_the_older_ones_pages_are_never_uploaded_after_the_newer_ones(self):
        # The builds of two pushes run at once, and either can finish first. Their uploads take turns, and
        # each run uploads only while its commit is still the head of main. So the run of an older push that
        # comes to its turn after a newer push leaves the upload to the newer push's run.
        # The group's whole block but its queue, which the next test holds.
        turns = {key: value for key, value in self.deploy["concurrency"].items() if key != "queue"}
        self.assertEqual(turns, {"group": "cloudflare-pages-upload", "cancel-in-progress": False})
        steps = [step.get("name") for step in self.deploy["steps"]]
        self.assertEqual(steps.index("Upload only the newest push") + 1, steps.index("Upload to Cloudflare Pages"))
        newest = step_named(self.deploy, "Upload only the newest push")
        # The whole script, because a one-word change in either branch (newest=true where main has moved on)
        # uploads every push again.
        self.assertEqual(
            newest["run"],
            'line=$(git ls-remote --exit-code "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY" refs/heads/main)\n'
            "head=${line%%[[:space:]]*}\n"
            'if [ "$head" = "$GITHUB_SHA" ]; then\n'
            '  echo "newest=true" >> "$GITHUB_OUTPUT"\n'
            "else\n"
            "  echo \"::notice::Not uploaded: main has moved on to $head from this run's $GITHUB_SHA."
            " The run for the newest commit on main uploads that commit's pages once its build passes.\"\n"
            '  echo "newest=false" >> "$GITHUB_OUTPUT"\n'
            "fi\n",
        )
        upload = step_named(self.deploy, "Upload to Cloudflare Pages")
        self.assertEqual(upload["if"], f"steps.{newest['id']}.outputs.newest == 'true'")

    def test_of_three_or_more_pushes_to_main_the_newest_ones_pages_are_uploaded_whatever_order_their_builds_finish_in(
        self,
    ):
        # By default GitHub lets one job wait in a group, and cancels it when another arrives. Of three pushes, the
        # newest one's deploy job can be the one waiting and an older one's the next to arrive: the newest is then
        # cancelled, and the older one skips, since main has moved on. With queue: max every deploy job waits for its
        # turn, so the newest one's comes, and main is still at its commit then, whichever job runs first.
        self.assertEqual(self.deploy["concurrency"].get("queue"), "max")

    def test_pages_built_for_an_upload_that_is_not_production_ask_not_to_be_indexed(self):
        command = step_named(self.build, "Build the pages")["run"]
        self.assertIn('if [ "$PAGES_BRANCH" = main ]', command)
        self.assertRegex(command, r"else\s+uv run --locked python -m sitebuild dist --noindex\s+fi")

    def test_every_action_is_pinned_to_a_full_commit_sha(self):
        for job in self.workflow["jobs"].values():
            for step in job["steps"]:
                if "uses" in step:
                    self.assertRegex(step["uses"], FULL_SHA)


TESTED = "Find whether the pull request's job checked this tree"
"""The build job's step that says whether the checks ran already, on the pull request whose merge this is."""


class TheBuilds(http.server.BaseHTTPRequestHandler):
    """A stand-in for GitHub's API, which answers for the builds of a commit what `answers` holds for it: a list of
    their conclusions, or the status of a refusal."""

    answers: dict[str, list[str] | int] = {}

    def do_GET(self):
        commit = self.path.split("/commits/")[1].split("/")[0]
        answer = self.answers.get(commit, [])
        if isinstance(answer, int):
            self.send_error(answer)
            return
        body = json.dumps({"check_runs": [{"name": "build", "conclusion": one} for one in answer]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *arguments):
        pass


class TheChecksOnAPushToMain(unittest.TestCase):
    """On a push to main the build job leaves the checks out only when the pull request's own job checked that very
    tree and passed, since `sitework ship` merges such a pull request alone and the second run cost each feature
    about eight minutes (#293). Each test makes a repository of its own, clones it as the job's checkout does, with
    one commit, and runs the step's own script against a stand-in for GitHub's API."""

    def setUp(self):
        self.step = step_named(load_workflow("deploy.yml")["jobs"]["build"], TESTED)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.origin = self.root / "origin"
        self.git(self.root, "init", "--quiet", "--initial-branch=main", str(self.origin))
        # The clone's fetch of a commit by its name is what the job's fetch from GitHub does.
        self.git(self.origin, "config", "uploadpack.allowAnySHA1InWant", "true")
        self.write("board.txt", "a board\n")
        self.builds = {}
        handler = type("Answers", (TheBuilds,), {"answers": self.builds})
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.api = f"http://127.0.0.1:{server.server_address[1]}"

    def git(self, where: Path, *arguments: str) -> str:
        settings = ["-c", "user.name=A test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
        settings += ["-c", "core.autocrlf=false"]
        done = subprocess.run(["git", *settings, *arguments], cwd=where, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def write(self, path: str, text: str) -> str:
        """Commit `text` to the file at `path` on the branch the origin is on, and give the commit."""
        (self.origin / path).write_text(text, encoding="utf-8", newline="\n")
        self.git(self.origin, "add", path)
        self.git(self.origin, "commit", "--quiet", "--message", f"Write {path}")
        return self.git(self.origin, "rev-parse", "HEAD")

    def pull_request(self) -> str:
        """A branch from main with one commit, and back on main: the pull request's head."""
        self.git(self.origin, "switch", "--quiet", "--create", "feature")
        head = self.write("feature.txt", "a feature\n")
        self.git(self.origin, "switch", "--quiet", "main")
        return head

    def merge(self) -> None:
        self.git(self.origin, "merge", "--quiet", "--no-ff", "--no-edit", "feature")

    def what_the_step_wrote(self) -> str:
        """Clone main as the job's checkout does, run the step's script there, and give what it wrote."""
        checkout = self.root / "checkout"
        self.git(self.root, "clone", "--quiet", "--depth=1", self.origin.as_uri(), str(checkout))
        script = self.root / "tested.py"
        script.write_text(self.step["run"], encoding="utf-8", newline="\n")
        written = self.root / "output"
        written.write_text("", encoding="utf-8")
        given = {
            "GITHUB_API_URL": self.api,
            "GITHUB_REPOSITORY": "AndrewGodlewsky/rising-repos-site",
            "GITHUB_OUTPUT": str(written),
            "NO_PROXY": "127.0.0.1",
        }
        command = [
            {"python3": sys.executable, "{0}": str(script)}.get(word, word) for word in self.step["shell"].split()
        ]
        done = subprocess.run(command, cwd=checkout, env=os.environ | given, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return written.read_text(encoding="utf-8").strip()

    def test_the_merge_of_a_pull_request_whose_job_checked_its_tree_and_passed_leaves_the_checks_out(self):
        self.builds[self.pull_request()] = ["success"]
        self.merge()
        self.assertEqual(self.what_the_step_wrote(), "tested=true")

    def test_the_merge_of_a_pull_request_whose_job_failed_runs_every_check(self):
        # A merge made by hand is held to nothing `sitework ship` holds, and main asks no check of a merge.
        self.builds[self.pull_request()] = ["success", "failure"]
        self.merge()
        self.assertEqual(self.what_the_step_wrote(), "tested=false")

    def test_a_merge_that_holds_more_than_its_pull_request_runs_every_check(self):
        # The pull request did not hold main's head, so its job checked another tree than the one that merged.
        self.builds[self.pull_request()] = ["success"]
        self.write("board.txt", "the next board\n")
        self.merge()
        self.assertEqual(self.what_the_step_wrote(), "tested=false")

    def test_a_merge_whose_builds_github_does_not_tell_runs_every_check(self):
        self.builds[self.pull_request()] = 403
        self.merge()
        self.assertEqual(self.what_the_step_wrote(), "tested=false")

    def test_a_pull_requests_own_job_always_runs_the_checks(self):
        # A pull request's checkout is a merge whose tree is the head's, so on a run made again the step would find
        # its own earlier build.
        self.assertEqual(self.step["if"], "github.event_name == 'push'")
        checks = step_named(load_workflow("deploy.yml")["jobs"]["build"], "Run the checks")
        self.assertEqual(checks["if"], f"steps.{self.step['id']}.outputs.tested != 'true'")


def run_python_step(job: dict, name: str, root: Path, given: dict[str, str]) -> subprocess.CompletedProcess:
    """Run the step of `job` named `name`, a Python script, as its `shell` says, in `root`, which stands for the job's
    folder, with the job's own `env` and `given`."""
    step = step_named(job, name)
    script = root / "step.py"
    script.write_text(step["run"], encoding="utf-8", newline="\n")
    command = [{"python3": sys.executable, "{0}": str(script)}.get(word, word) for word in step["shell"].split()]
    return subprocess.run(
        command, cwd=root, env=os.environ | job["env"] | given, capture_output=True, text=True, timeout=60
    )


KEY_FILE = "Write the IndexNow key"
PING = "Tell IndexNow of the newest board day's pages"


class TheIndexNowEndpoint(http.server.BaseHTTPRequestHandler):
    """A stand-in for IndexNow's endpoint, which keeps the type and the body of each ping in `received` and answers
    with `status`."""

    received: list = []
    status = 200

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.received.append((self.headers["Content-Type"], json.loads(body)))
        self.send_response(self.status)
        self.end_headers()

    def log_message(self, *arguments):
        pass


class TheIndexNowPing(unittest.TestCase):
    """Crawler Hints pings on a cache MISS and names no other trigger, and every page of the site answers DYNAMIC, so
    it most likely told Bing of no board day; the deploy job tells IndexNow itself (#316). Each test runs a step's own
    script in a folder that stands for the job's, the ping against a stand-in for IndexNow's endpoint."""

    def setUp(self):
        self.deploy = load_workflow("deploy.yml")["jobs"]["deploy"]
        self.key = self.deploy["env"]["INDEXNOW_KEY"]
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / "site").mkdir()
        self.received = []
        self.handler = type("Pings", (TheIndexNowEndpoint,), {"received": self.received})
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), self.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.endpoint = f"http://127.0.0.1:{server.server_address[1]}/indexnow"

    def newest(self, day: object) -> None:
        """The artifact's latest.json, with `day` as its board day."""
        text = json.dumps({"format": 1, "board_day": day, "rows": []})
        (self.root / "site" / "latest.json").write_text(text, encoding="utf-8")

    def run_step(self, name: str, endpoint: str | None = None) -> subprocess.CompletedProcess:
        given = {"INDEXNOW_ENDPOINT": endpoint or self.endpoint, "NO_PROXY": "127.0.0.1"}
        return run_python_step(self.deploy, name, self.root, given)

    def test_the_key_file_holds_the_key_at_the_sites_root_written_after_the_artifact_is_checked_before_the_upload(self):
        """IndexNow's key is 8 to 128 letters, digits, and hyphens, and IndexNow reads it back from /<key>.txt."""
        self.assertRegex(self.key, r"^[A-Za-z0-9-]{8,128}$")
        done = self.run_step(KEY_FILE)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.root / "site" / f"{self.key}.txt").read_text(encoding="utf-8"), self.key)
        steps = [step.get("name") for step in self.deploy["steps"]]
        self.assertLess(steps.index("Refuse code that would run on Cloudflare"), steps.index(KEY_FILE))
        self.assertLess(steps.index(KEY_FILE), steps.index("Upload to Cloudflare Pages"))

    def test_after_an_upload_to_production_it_tells_indexnow_of_the_five_pages_a_new_board_day_changes(self):
        """#365: Languages shows the newest board, as the sitemap's lastmod for it says (#310)."""
        self.newest("2026-11-28")
        done = self.run_step(PING)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        site = "https://risingrepos.com"
        self.assertEqual(
            self.received,
            [
                (
                    "application/json; charset=utf-8",
                    {
                        "host": "risingrepos.com",
                        "key": self.key,
                        "keyLocation": f"{site}/{self.key}.txt",
                        "urlList": [
                            f"{site}/",
                            f"{site}/days/",
                            f"{site}/baseline/",
                            f"{site}/languages/",
                            f"{site}/days/2026-11-28/",
                        ],
                    },
                )
            ],
        )
        ping = step_named(self.deploy, PING)
        self.assertEqual(
            ping["if"],
            "steps.newest.outputs.newest == 'true' && env.PAGES_BRANCH == 'main'"
            " && steps.workers_head.outputs.newest != 'false'",
        )
        steps = [step.get("name") for step in self.deploy["steps"]]
        self.assertLess(steps.index("Upload to Cloudflare Pages"), steps.index(PING))

    def uploaded(self, days: list[str], months: list[str]) -> None:
        """The artifact's board day and month folders, by their names."""
        for name in days:
            (self.root / "site" / "days" / name).mkdir(parents=True)
        for name in months:
            (self.root / "site" / "months" / name).mkdir(parents=True)

    def sent(self) -> list[str]:
        """The addresses of the one ping received, by their paths."""
        self.assertEqual(len(self.received), 1, self.received)
        return [url.removeprefix("https://risingrepos.com") for url in self.received[0][1]["urlList"]]

    def test_a_months_page_is_sent_on_the_first_board_day_on_or_after_its_last_day_and_not_after(self):
        """#365: a month's page is written on that board day and does not change after (#320)."""
        cases = [
            ("the month's last day", ["2026-11-29", "2026-11-30"], "2026-11-30", True),
            (
                "the first board day after a month whose last day had none",
                ["2026-11-29", "2026-12-01"],
                "2026-12-01",
                True,
            ),
            ("a later board day", ["2026-11-30", "2026-12-01"], "2026-12-01", False),
        ]
        for case, days, newest, expected in cases:
            with self.subTest(case):
                self.received.clear()
                for folder in ("days", "months"):
                    shutil.rmtree(self.root / "site" / folder, ignore_errors=True)
                self.uploaded(days, ["2026-10", "2026-11"])
                self.newest(newest)
                done = self.run_step(PING)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual("/months/2026-11/" in self.sent(), expected, self.sent())
                self.assertNotIn("/months/2026-10/", self.sent())

    def test_no_months_page_is_sent_while_no_month_is_over(self):
        self.uploaded(["2026-11-28"], [])
        self.newest("2026-11-28")
        done = self.run_step(PING)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse(any(path.startswith("/months/") for path in self.sent()))

    def test_a_ping_that_indexnow_refuses_or_that_cannot_be_sent_is_a_warning_and_never_fails_the_deploy(self):
        self.newest("2026-11-28")
        self.handler.status = 429
        for endpoint in (None, "http://127.0.0.1:9/indexnow"):
            with self.subTest(endpoint or "refused"):
                done = self.run_step(PING, endpoint)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn("::warning::IndexNow was not told of the newest board day's pages", done.stdout)
        self.assertIs(step_named(self.deploy, PING)["continue-on-error"], True)

    def test_a_newest_board_day_that_is_not_a_date_goes_into_no_address(self):
        """A data push writes latest.json, so what it says is a board day reaches IndexNow only as a date."""
        for day in ("../../somewhere", "2026-11-28/../..", 20261128):
            with self.subTest(day):
                self.newest(day)
                done = self.run_step(PING)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn("is not a date", done.stdout)
        self.assertEqual(self.received, [])


if __name__ == "__main__":
    unittest.main()


SECURITY_TXT = "Write security.txt"
REPORT_FORM = "https://github.com/AndrewGodlewsky/rising-repos-site/security/advisories/new"


class TheSecurityTxt(unittest.TestCase):
    """Whoever finds a fault in the site reads where to report it privately from /.well-known/security.txt, as
    RFC 9116 asks (#348). The deploy job writes the file, and each test runs that step's own script in a folder that
    stands for the job's."""

    def setUp(self):
        self.deploy = load_workflow("deploy.yml")["jobs"]["deploy"]
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / "site").mkdir()

    def fields(self) -> list[list[str]]:
        """Each field of the file the step writes, as its name and its value."""
        done = run_python_step(self.deploy, SECURITY_TXT, self.root, {})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        text = (self.root / "site" / ".well-known" / "security.txt").read_text(encoding="utf-8")
        return [line.split(": ", 1) for line in text.splitlines()]

    def test_its_one_contact_is_githubs_form_for_a_private_report_written_after_the_artifact_is_checked(self):
        """Under /.well-known/, where RFC 9116 says the file must be, and with no e-mail address (C5)."""
        self.assertEqual([value for name, value in self.fields() if name == "Contact"], [REPORT_FORM])
        steps = [step.get("name") for step in self.deploy["steps"]]
        self.assertLess(steps.index("Refuse code that would run on Cloudflare"), steps.index(SECURITY_TXT))
        self.assertLess(steps.index(SECURITY_TXT), steps.index("Upload to Cloudflare Pages"))

    def test_it_has_one_expires_about_eleven_months_after_the_upload_and_less_than_a_year(self):
        """RFC 9116 asks for Expires once, as a time of RFC 3339, and recommends less than a year ahead."""
        (expires,) = [value for name, value in self.fields() if name == "Expires"]
        self.assertRegex(expires, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        ahead = datetime.strptime(expires, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC) - datetime.now(UTC)
        self.assertLess(timedelta(days=320), ahead)
        self.assertLess(ahead, timedelta(days=365))

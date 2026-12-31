#!/usr/bin/env python3
"""Contract and disposable-shell tests for the asset release workflow."""

from __future__ import annotations

import importlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/release.yml"
HUB_SCRIPTS = ROOT / "third_party/ANTfrastructure/linux/scripts"
sys.path.insert(0, str(HUB_SCRIPTS))
load_yaml = importlib.import_module("verify_workflow_conventions").load_yaml
SHA_PIN = re.compile(r"[0-9a-f]{40}\Z")
BASH = shutil.which("bash") or "bash"
GIT = shutil.which("git") or "git"
PINNED_SOURCE = {
    "repository": "https://example.test/source",
    "commit": "0" * 40,
    "path": "Resources/demo",
}


def plain(node: Any) -> Any:
    """Drop the convention parser's source-line metadata."""
    if isinstance(node, dict):
        return {key: plain(value) for key, (value, _) in node.items()}
    return [plain(item) for item in node] if isinstance(node, list) else node


def step_run(text: str, name: str) -> str:
    """Extract one literal run block without evaluating workflow expressions."""
    section = text.split(f"      - name: {name}\n", 1)[1]
    section = re.split(r"(?m)^      - |^  [A-Za-z]", section, maxsplit=1)[0]
    return textwrap.dedent(section.split("        run: |\n", 1)[1])


def bash_directory(path: Path) -> str:
    """Return a POSIX path from an explicit Git Bash working directory."""
    result = subprocess.run([BASH, "-c", "pwd"], cwd=path, check=True, capture_output=True)
    value = result.stdout.decode("utf-8").strip()
    if re.match(r"^[A-Za-z]:/", value):
        value = f"/{value[0].lower()}{value[2:]}"
    return value


def bash_file(path: Path) -> str:
    """Return a file path through its existing parent directory."""
    return f"{bash_directory(path.parent)}/{path.name}"


def run_bash(
    script: str,
    cwd: Path,
    environment: dict[str, str],
    path_prepend: Path | None = None,
) -> subprocess.CompletedProcess[bytes]:
    """Run literal workflow shell with byte input, avoiding Windows CRLF injection."""
    if path_prepend is not None:
        script = f"PATH={shlex.quote(bash_directory(path_prepend))}:\"$PATH\"\nexport PATH\n{script}"
    env = os.environ.copy()
    env.update(environment)
    return subprocess.run(
        [BASH], input=script.encode("utf-8"), cwd=cwd, env=env, capture_output=True, check=False
    )


def result_output(result: subprocess.CompletedProcess[bytes]) -> str:
    """Decode combined test evidence without depending on stream ordering."""
    return (result.stdout + result.stderr).decode("utf-8", errors="replace")


def asset_doc(source: Any, *, name: str = "demo", version: Any = 2) -> dict[str, Any]:
    """Build the minimum identity metadata used by the producer."""
    return {"name": name, "version": version, "source": source}


def write_spec(repo: Path, doc: dict[str, Any]) -> None:
    """Write one disposable demo spec."""
    path = repo / "assets/demo/asset.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    """Run Git only inside a disposable repository."""
    return subprocess.run([GIT, "-C", str(repo), *args], check=True, capture_output=True)


def make_repo(base: Path, doc: dict[str, Any]) -> tuple[Path, str]:
    """Commit one spec so identity records a real full HEAD revision."""
    repo = base / "repo"
    repo.mkdir()
    write_spec(repo, doc)
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "fixture@example.test")
    git(repo, "config", "user.name", "Fixture")
    git(repo, "add", "assets/demo/asset.json")
    git(repo, "commit", "-qm", "fixture")
    revision = git(repo, "rev-parse", "HEAD").stdout.decode("ascii").strip()
    return repo, revision


def read_outputs(path: Path) -> dict[str, str]:
    """Read the line-oriented GitHub output fixture."""
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines())


def make_executable(path: Path) -> None:
    """Set the executable bit through Git Bash on every host."""
    subprocess.run(
        [BASH, "-c", 'chmod +x "$1"', "_", path.name],
        cwd=path.parent,
        check=True,
        capture_output=True,
    )


def write_fake_gh(base: Path) -> Path:
    """Install a fail-closed GitHub CLI shim with complete or patterned downloads."""
    binary = base / "bin"
    binary.mkdir()
    path = binary / "gh"
    path.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
{
  printf 'gh'
  printf ' %s' "$@"
  printf '\n'
} >>"${CALL_LOG}"
case "${1:-} ${2:-}" in
  "release view")
    [[ "${FAKE_GH_VIEW_STATUS:-0}" -eq 0 ]] || exit "${FAKE_GH_VIEW_STATUS}"
    printf '%s\n' "${FAKE_GH_DRAFT:-false}"
    ;;
  "release download")
    shift 3
    dir=""
    pattern=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --dir) dir="$2"; shift 2 ;;
        --pattern) pattern="$2"; shift 2 ;;
        --repo) shift 2 ;;
        *) exit 96 ;;
      esac
    done
    [[ -n "${dir}" ]] || exit 95
    mkdir -p "${dir}"
    for source in "${FAKE_RELEASE_DIR}"/*; do
      name="${source##*/}"
      if [[ -n "${pattern}" && "${name}" != "${pattern}" ]]; then continue; fi
      cp "${source}" "${dir}/${name}"
    done
    ;;
  *) exit 97 ;;
esac
""",
        encoding="utf-8",
    )
    make_executable(path)
    return binary


def write_producer_stubs(repo: Path) -> None:
    """Replace network fetch and archive packing with logging disposable stubs."""
    scripts = repo / "scripts"
    scripts.mkdir()
    (scripts / "fetch-source.sh").write_text(
        """#!/usr/bin/env bash
set -euo pipefail
{
  printf 'fetch'
  printf ' %s' "$@"
  printf '\n'
} >>"${CALL_LOG}"
mkdir -p "${2}/Resources"
""",
        encoding="utf-8",
    )
    (scripts / "release-files.sh").write_text(
        """#!/usr/bin/env bash
set -euo pipefail
{
  printf 'release-files'
  printf ' %s' "$@"
  printf '\n'
} >>"${CALL_LOG}"
mkdir -p "${3}/${TAG}"
printf 'archive\n' >"${3}/${TAG}/${2}.tar.xz"
cp "assets/${2}/asset.json" "${3}/${TAG}/${2}.asset.json"
printf 'checksums\n' >"${3}/${TAG}/SHA256SUMS"
""",
        encoding="utf-8",
    )


class WorkflowCase(unittest.TestCase):
    """Share parsed workflow and identity fixtures with both test groups."""

    def setUp(self) -> None:
        self.text = WORKFLOW.read_bytes().decode("utf-8").replace("\r\n", "\n")
        self.data = plain(load_yaml(WORKFLOW))
        self.jobs = self.data["jobs"]
        self.producer = self.jobs["produce"]
        self.steps = self.producer["steps"]

    def step(self, name: str) -> dict[str, Any]:
        """Find one producer step by its exact name."""
        return next(step for step in self.steps if step.get("name") == name)

    def action(self, prefix: str) -> dict[str, Any]:
        """Find one producer action by its action prefix."""
        return next(step for step in self.steps if step.get("uses", "").startswith(prefix + "@"))

    def run_step(self, name: str) -> str:
        """Extract a producer step from this test's workflow text."""
        return step_run(self.text, name)

    def record_identity(self, repo: Path, tag: str) -> tuple[subprocess.CompletedProcess[bytes], Path]:
        """Execute the local identity step, including on a hub-less old-tag fixture."""
        output = repo / "github-output"
        output.write_text("", encoding="utf-8")
        result = run_bash(
            self.run_step("Record the strict tag identity"),
            repo,
            {"TAG": tag, "GITHUB_OUTPUT": bash_file(output)},
        )
        return result, output


class WorkflowContractTest(WorkflowCase):
    """Assert least privilege, event gates and complete artifact wiring."""

    def test_permissions_concurrency_and_tag_only_finalizer(self) -> None:
        self.assertEqual(self.data["permissions"], {})
        self.assertEqual(set(self.jobs), {"produce", "finalize"})
        self.assertEqual(self.producer["permissions"], {"contents": "read"})
        finalizer = self.jobs["finalize"]
        self.assertEqual(finalizer["permissions"], {"contents": "write"})
        self.assertEqual(finalizer["needs"], "produce")
        self.assertEqual(finalizer["if"], "github.event_name == 'push' && github.ref_type == 'tag'")
        self.assertEqual(
            finalizer["uses"],
            "Kataglyphis/ANTfrastructure/.github/workflows/release-data-item.yml@develop",
        )
        concurrency = self.data["concurrency"]
        self.assertEqual(concurrency["group"], "release-${{ inputs.tag || github.ref_name }}")
        self.assertEqual(str(concurrency["cancel-in-progress"]).lower(), "false")
        tag_input = self.data["on"]["workflow_dispatch"]["inputs"]["tag"]
        self.assertIn(tag_input["required"], (True, "true"))

    def test_checkout_outputs_and_shared_identity_are_ordered(self) -> None:
        checkout = self.action("actions/checkout")
        self.assertEqual(checkout["with"]["ref"], "${{ inputs.tag || github.ref_name }}")
        self.assertIn(checkout["with"]["submodules"], (True, "true"))
        self.assertIn(checkout["with"]["persist-credentials"], (False, "false"))
        self.assertEqual(
            self.producer["outputs"],
            {
                "name": "${{ steps.item.outputs.name }}",
                "revision": "${{ steps.item.outputs.revision }}",
            },
        )
        identity = self.step("Record the strict tag identity")
        self.assertEqual(identity["id"], "item")
        shared = self.step("Check the pinned shared identity on a new tag")
        self.assertEqual(shared["if"], "github.event_name == 'push' && github.ref_type == 'tag'")
        self.assertEqual(shared["env"]["REVISION"], "${{ steps.item.outputs.revision }}")
        run = self.run_step("Check the pinned shared identity on a new tag")
        self.assertIn("python3 -I third_party/ANTfrastructure/shared/python/release_data_item.py", run)
        self.assertIn('--revision "${REVISION}" --identity-only', run)
        names = [step.get("name") for step in self.steps]
        self.assertLess(names.index(identity["name"]), names.index(shared["name"]))
        self.assertLess(names.index(shared["name"]), names.index("Repack a source-backed asset"))
        for step in self.steps:
            if "uses" in step:
                pin = step["uses"].partition("@")[2].split()[0]
                self.assertRegex(pin, SHA_PIN)

    def test_complete_flat_artifact_is_uploaded_on_both_events(self) -> None:
        upload = self.action("actions/upload-artifact")
        self.assertNotIn("if", upload)
        self.assertEqual(
            upload["with"],
            {
                "name": "asset-${{ steps.item.outputs.name }}",
                "path": "dist/${{ env.TAG }}/",
                "if-no-files-found": "error",
            },
        )
        self.assertEqual(
            self.jobs["finalize"]["with"],
            {
                "kind": "asset",
                "artifact": "asset-${{ needs.produce.outputs.name }}",
                "revision": "${{ needs.produce.outputs.revision }}",
            },
        )
        download = self.run_step("Download a complete release-only payload")
        self.assertIn('gh release download "${TAG}"', download)
        self.assertIn('--dir "${payload}"', download)
        self.assertNotIn("--pattern", download)

    def test_no_direct_publish_primary_check_or_repair(self) -> None:
        lowered = self.text.lower()
        for forbidden in (
            "gh release create",
            "gh release upload",
            "gh release delete",
            "gh release edit",
            "--clobber",
            "--pattern",
            "notes-file",
            "steps.asset.outputs.published",
        ):
            self.assertNotIn(forbidden, lowered)
        commands = re.findall(r"\bgh release ([a-z]+)", self.text)
        self.assertEqual(commands, ["view", "download"])
        write_jobs = [
            name
            for name, job in self.jobs.items()
            if job.get("permissions", {}).get("contents") == "write"
        ]
        self.assertEqual(write_jobs, ["finalize"])


class ProducerShellTest(WorkflowCase):
    """Execute identity and producer branches with real Bash and fake services."""

    def test_manual_old_tag_identity_records_head_without_shared_script(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo, revision = make_repo(Path(temporary), asset_doc(PINNED_SOURCE))
            result, output = self.record_identity(repo, "demo-v2")
            self.assertEqual(result.returncode, 0, result_output(result))
            self.assertEqual(
                read_outputs(output),
                {"name": "demo", "revision": revision, "source": "source-backed"},
            )
            self.assertFalse((repo / "third_party").exists())

    def test_strict_identity_rejects_bad_tags_versions_names_and_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo, _ = make_repo(Path(temporary), asset_doc(PINNED_SOURCE))
            missing_source = asset_doc(PINNED_SOURCE)
            del missing_source["source"]
            cases = [
                ("demo-v02", asset_doc(PINNED_SOURCE)),
                ("demo-v0", asset_doc(PINNED_SOURCE)),
                ("demo-v2-extra", asset_doc(PINNED_SOURCE)),
                ("demo-v2", asset_doc(PINNED_SOURCE, version=1)),
                ("demo-v2", asset_doc(PINNED_SOURCE, version=True)),
                ("demo-v2", asset_doc(PINNED_SOURCE, version=2.0)),
                ("demo-v2", asset_doc(PINNED_SOURCE, name="other")),
                ("demo-v2", missing_source),
                ("demo-v2", asset_doc("not-an-object")),
            ]
            for tag, doc in cases:
                with self.subTest(tag=tag, doc=doc):
                    write_spec(repo, doc)
                    result, output = self.record_identity(repo, tag)
                    self.assertNotEqual(result.returncode, 0, result_output(result))
                    self.assertEqual(output.read_text(encoding="utf-8"), "")

    def test_new_tag_shared_identity_step_executes_the_pinned_script(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo, revision = make_repo(Path(temporary), asset_doc(PINNED_SOURCE))
            script = repo / "third_party/ANTfrastructure/shared/python/release_data_item.py"
            script.parent.mkdir(parents=True)
            script.write_text(
                "import sys\n"
                "from pathlib import Path\n"
                "Path('identity-arguments').write_text('\\n'.join(sys.argv[1:]), encoding='utf-8')\n",
                encoding="utf-8",
            )
            result = run_bash(
                self.run_step("Check the pinned shared identity on a new tag"),
                repo,
                {"TAG": "demo-v2", "REVISION": revision},
            )
            self.assertEqual(result.returncode, 0, result_output(result))
            arguments = (repo / "identity-arguments").read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                arguments,
                [
                    "--kind",
                    "asset",
                    "--root",
                    ".",
                    "--tag",
                    "demo-v2",
                    "--revision",
                    revision,
                    "--identity-only",
                ],
            )

    def test_source_backed_repacks_for_absent_and_existing_releases(self) -> None:
        for release_state in ("absent", "present"):
            with self.subTest(release_state=release_state), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)
                repo, _ = make_repo(base, asset_doc(PINNED_SOURCE))
                write_producer_stubs(repo)
                binary = write_fake_gh(base)
                identity, output = self.record_identity(repo, "demo-v2")
                self.assertEqual(identity.returncode, 0, result_output(identity))
                self.assertEqual(read_outputs(output)["source"], "source-backed")
                log = base / "calls"
                log.write_text("", encoding="utf-8")
                runner = base / "runner"
                runner.mkdir()
                result = run_bash(
                    self.run_step("Repack a source-backed asset"),
                    repo,
                    {
                        "NAME": "demo",
                        "TAG": "demo-v2",
                        "RUNNER_TEMP": bash_directory(runner),
                        "CALL_LOG": bash_file(log),
                        "FAKE_GH_VIEW_STATUS": "1" if release_state == "absent" else "0",
                    },
                    binary,
                )
                self.assertEqual(result.returncode, 0, result_output(result))
                payload = repo / "dist/demo-v2"
                self.assertEqual(
                    sorted(path.name for path in payload.iterdir()),
                    ["SHA256SUMS", "demo.asset.json", "demo.tar.xz"],
                )
                calls = log.read_text(encoding="utf-8")
                self.assertIn("fetch demo", calls)
                self.assertIn("release-files", calls)
                self.assertNotIn("gh ", calls)
                self.assertFalse((repo / "third_party").exists())

    def test_release_only_downloads_the_complete_existing_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            repo, _ = make_repo(base, asset_doc(None))
            binary = write_fake_gh(base)
            identity, output = self.record_identity(repo, "demo-v2")
            self.assertEqual(identity.returncode, 0, result_output(identity))
            self.assertEqual(read_outputs(output)["source"], "release-only")
            published = base / "published"
            published.mkdir()
            expected = {
                "demo.tar.xz": b"archive\n",
                "demo.asset.json": b"metadata\n",
                "SHA256SUMS": b"checksums\n",
            }
            for name, content in expected.items():
                (published / name).write_bytes(content)
            log = base / "calls"
            log.write_text("", encoding="utf-8")
            result = run_bash(
                self.run_step("Download a complete release-only payload"),
                repo,
                {
                    "NAME": "demo",
                    "TAG": "demo-v2",
                    "GH_REPO": "Kataglyphis/AssetANT",
                    "GH_TOKEN": "fixture",
                    "CALL_LOG": bash_file(log),
                    "FAKE_RELEASE_DIR": bash_directory(published),
                },
                binary,
            )
            self.assertEqual(result.returncode, 0, result_output(result))
            payload = repo / "dist/demo-v2"
            self.assertEqual({path.name: path.read_bytes() for path in payload.iterdir()}, expected)
            calls = log.read_text(encoding="utf-8")
            self.assertIn("gh release view demo-v2", calls)
            self.assertIn("gh release download demo-v2", calls)
            self.assertNotIn("--pattern", calls)
            self.assertNotIn("release-files", calls)
            self.assertFalse((repo / "third_party").exists())

    def test_release_only_absent_and_draft_fail_without_download_or_repair(self) -> None:
        cases = [
            ("absent", {"FAKE_GH_VIEW_STATUS": "1"}, "release-only-publication"),
            ("draft", {"FAKE_GH_DRAFT": "true"}, "drafts are never repaired"),
        ]
        for label, extra, message in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)
                repo, _ = make_repo(base, asset_doc(None))
                binary = write_fake_gh(base)
                published = base / "published"
                published.mkdir()
                (published / "demo.tar.xz").write_bytes(b"archive\n")
                log = base / "calls"
                log.write_text("", encoding="utf-8")
                environment = {
                    "NAME": "demo",
                    "TAG": "demo-v2",
                    "GH_REPO": "Kataglyphis/AssetANT",
                    "GH_TOKEN": "fixture",
                    "CALL_LOG": bash_file(log),
                    "FAKE_RELEASE_DIR": bash_directory(published),
                    **extra,
                }
                result = run_bash(
                    self.run_step("Download a complete release-only payload"),
                    repo,
                    environment,
                    binary,
                )
                self.assertNotEqual(result.returncode, 0)
                output = result_output(result)
                self.assertIn(message, output)
                if label == "absent":
                    self.assertIn("--publish", output)
                    self.assertIn("after the tag exists remotely", output)
                    self.assertIn("rerun the tag workflow", output)
                calls = log.read_text(encoding="utf-8")
                self.assertIn("gh release view demo-v2", calls)
                self.assertNotIn("gh release download", calls)
                self.assertNotIn("gh release create", calls)
                self.assertNotIn("gh release edit", calls)


if __name__ == "__main__":
    unittest.main()

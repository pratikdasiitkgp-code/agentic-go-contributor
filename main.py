
import os
import subprocess
from pathlib import Path

from agents.issue_analyzer import extract_issue
from agents.repo_search import get_go_files
from agents.context_builder import build_context, search_context
from agents.planner import create_plan
from agents.code_generator import generate_patch
from agents.validator import validate_and_test
from agents.pr_generator import generate_pr


BASE_DIR = Path(__file__).resolve().parent

REPOSITORIES_DIR = BASE_DIR / "repositories"
WORKSPACES_DIR = BASE_DIR / "workspaces"
OUTPUTS_DIR = BASE_DIR / "outputs"

SUPPORTED_REPOSITORIES = {
    ("gin-gonic", "gin"),
    ("spf13", "cobra"),
    ("go-playground", "validator"),
    ("golangci", "golangci-lint")
}


def run_command(command, cwd=None):
    """Execute a command and report errors."""

    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(command)}\n"
            f"{result.stderr}"
        )

    return result


def prepare_repository(issue):
    """Clone or reuse the supported source repository."""

    owner = issue["owner"]
    repo_name = issue["repo_name"]

    if (owner, repo_name) not in SUPPORTED_REPOSITORIES:
        raise ValueError(
            f"Unsupported repository: {owner}/{repo_name}"
        )

    repo_path = REPOSITORIES_DIR / repo_name

    REPOSITORIES_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if not repo_path.exists():
        print("Cloning source repository...")

        run_command([
            "git",
            "clone",
            issue["repo_url"],
            str(repo_path)
        ])

    else:
        print("Repository already exists.")

        remote = run_command(
            ["git", "remote", "get-url", "origin"],
            cwd=repo_path
        ).stdout.strip()

        expected = f"github.com/{owner}/{repo_name}"

        if expected.lower() not in remote.lower():
            raise ValueError(
                "Existing repository remote does not match "
                "the supplied GitHub issue."
            )

    return repo_path


def create_isolated_workspace(repo_path, issue):
    """Create a separate Git clone for patch validation."""

    WORKSPACES_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    workspace_name = (
        f"{issue['repo_name']}-issue-{issue['issue_number']}"
    )

    workspace_path = WORKSPACES_DIR / workspace_name

    if workspace_path.exists():
        raise FileExistsError(
            f"Workspace already exists: {workspace_path}\n"
            "Inspect it before removing or reusing it."
        )

    print("Creating isolated working copy...")

    run_command([
        "git",
        "clone",
        "--shared",
        str(repo_path),
        str(workspace_path)
    ])

    return workspace_path


def main():

    OUTPUTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    issue_url = input(
        "Enter GitHub Issue URL: "
    ).strip()

    # Agent 1: Issue analysis
    print("\n[1/7] Analyzing GitHub issue...")

    issue = extract_issue(issue_url)

    print("Issue:", issue["title"])
    print(
        "Repository:",
        f"{issue['owner']}/{issue['repo_name']}"
    )

    # Repository preparation
    repo_path = prepare_repository(issue)

    # Agent 2: Repository search
    print("\n[2/7] Searching Go repository...")

    go_files = get_go_files(str(repo_path))

    print("Go files discovered:", len(go_files))

    if not go_files:
        raise ValueError(
            "No Go source files found in the repository."
        )

    # Agent 3: RAG context builder
    print("\n[3/7] Building FAISS repository index...")

    index, chunks, file_names = build_context(go_files)

    context = search_context(
        issue["title"] + "\n" + issue["description"],
        index,
        chunks,
        file_names
    )

    if not context.strip():
        raise ValueError(
            "FAISS retrieval returned no repository context."
        )

    print("Retrieved repository context successfully.")

    # Agent 4: Fix planner
    print("\n[4/7] Preparing root-cause analysis and fix plan...")

    plan = create_plan(
        issue,
        context
    )

    plan_path = OUTPUTS_DIR / "plan.json"

    plan_path.write_text(
        plan,
        encoding="utf-8"
    )

    print("Fix plan saved:", plan_path)

    # Agent 5: Code generator
    print("\n[5/7] Generating proposed Git patch...")

    patch = generate_patch(
        issue,
        context,
        plan
    )

    patch_path = OUTPUTS_DIR / "patch.diff"

    patch_path.write_text(
        patch,
        encoding="utf-8"
    )

    print("Patch saved:", patch_path)

    # Create isolated workspace
    workspace_path = create_isolated_workspace(
        repo_path,
        issue
    )

    # Agent 6: Patch validation and Go tests
    print("\n[6/7] Validating patch and running Go tests...")

    validation = validate_and_test(
        str(workspace_path),
        str(patch_path)
    )

    print("Patch valid:", validation["patch_valid"])
    print("Patch applied:", validation["patch_applied"])
    print("Go test status:", validation["test_status"])

    if validation.get("stdout"):
        print("\nTest output:")
        print(validation["stdout"])

    if validation.get("stderr"):
        print("\nValidation messages:")
        print(validation["stderr"])

    # Agent 7: PR generation
    print("\n[7/7] Generating PR draft...")

    pr = generate_pr(
        issue,
        patch,
        validation
    )

    pr_path = OUTPUTS_DIR / "pr.md"

    pr_path.write_text(
        pr,
        encoding="utf-8"
    )

    print("\nWorkflow completed.")

    print("Generated files:")
    print("- outputs/plan.json")
    print("- outputs/patch.diff")
    print("- outputs/pr.md")

    print("\nWorkspace:", workspace_path)


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print("\nWorkflow stopped:")
        print(error)

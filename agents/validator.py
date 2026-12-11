
import os
import shutil
import subprocess


def validate_and_test(repo_path, patch_path):
    """
    Validate and apply a patch, then run Go tests.

    IMPORTANT:
    repo_path must point to an isolated working copy,
    never the original repository.
    """

    if not os.path.isdir(repo_path):
        return {
            "patch_valid": False,
            "patch_applied": False,
            "test_status": "not_run",
            "return_code": None,
            "stdout": "",
            "stderr": f"Repository not found: {repo_path}"
        }

    if not os.path.isfile(patch_path):
        return {
            "patch_valid": False,
            "patch_applied": False,
            "test_status": "not_run",
            "return_code": None,
            "stdout": "",
            "stderr": f"Patch file not found: {patch_path}"
        }

    if not shutil.which("git"):
        return {
            "patch_valid": False,
            "patch_applied": False,
            "test_status": "not_run",
            "return_code": None,
            "stdout": "",
            "stderr": "Git executable not found."
        }

    # Step 1: Check patch applicability
    check_result = subprocess.run(
        ["git", "apply", "--check", patch_path],
        cwd=repo_path,
        capture_output=True,
        text=True
    )

    if check_result.returncode != 0:
        return {
            "patch_valid": False,
            "patch_applied": False,
            "test_status": "not_run",
            "return_code": check_result.returncode,
            "stdout": check_result.stdout,
            "stderr": check_result.stderr
        }

    # Step 2: Apply patch to the isolated working copy
    apply_result = subprocess.run(
        ["git", "apply", patch_path],
        cwd=repo_path,
        capture_output=True,
        text=True
    )

    if apply_result.returncode != 0:
        return {
            "patch_valid": True,
            "patch_applied": False,
            "test_status": "not_run",
            "return_code": apply_result.returncode,
            "stdout": apply_result.stdout,
            "stderr": apply_result.stderr
        }

    # Step 3: Check Go availability
    if not shutil.which("go"):
        return {
            "patch_valid": True,
            "patch_applied": True,
            "test_status": "skipped",
            "return_code": None,
            "stdout": "",
            "stderr": (
                "Go compiler not found. "
                "Patch was applied, but tests were skipped."
            )
        }

    # Step 4: Run tests inside the repository
    try:
        test_result = subprocess.run(
            ["go", "test", "./..."],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=600
        )

        return {
            "patch_valid": True,
            "patch_applied": True,
            "test_status": (
                "passed"
                if test_result.returncode == 0
                else "failed"
            ),
            "return_code": test_result.returncode,
            "stdout": test_result.stdout,
            "stderr": test_result.stderr
        }

    except subprocess.TimeoutExpired:
        return {
            "patch_valid": True,
            "patch_applied": True,
            "test_status": "timeout",
            "return_code": None,
            "stdout": "",
            "stderr": "Go tests exceeded the 600-second timeout."
        }


def run_tests(repo_path):
    """
    Run Go tests without applying any patch.
    """

    if not os.path.isdir(repo_path):
        return {
            "test_status": "not_run",
            "return_code": None,
            "stdout": "",
            "stderr": f"Repository not found: {repo_path}"
        }

    if not shutil.which("go"):
        return {
            "test_status": "skipped",
            "return_code": None,
            "stdout": "",
            "stderr": "Go compiler not found. Tests skipped."
        }

    try:
        result = subprocess.run(
            ["go", "test", "./..."],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=600
        )

        return {
            "test_status": (
                "passed" if result.returncode == 0 else "failed"
            ),
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }

    except subprocess.TimeoutExpired:
        return {
            "test_status": "timeout",
            "return_code": None,
            "stdout": "",
            "stderr": "Go tests exceeded the 600-second timeout."
        }

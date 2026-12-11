
import re


def extract_changed_files(patch):
    """Extract changed file paths from a Git diff."""

    changed_files = []

    for line in patch.splitlines():
        if line.startswith("diff --git "):
            match = re.match(
                r"diff --git a/(.+) b/(.+)",
                line
            )

            if match:
                changed_files.append(match.group(2))

    return sorted(set(changed_files))


def generate_pr(issue, patch, validation=None):
    """
    Generate a PR draft based on the issue,
    actual patch contents and validation results.

    This function creates a draft only.
    It does not submit a GitHub pull request.
    """

    validation = validation or {}

    title = issue.get("title", "Proposed repository improvement")

    issue_number = issue.get("issue_number")
    owner = issue.get("owner")
    repo_name = issue.get("repo_name")

    changed_files = extract_changed_files(patch)

    # Patch status
    patch_valid = validation.get("patch_valid")
    patch_applied = validation.get("patch_applied")

    if patch_valid is True:
        patch_status = "Passed"
    elif patch_valid is False:
        patch_status = "Failed"
    else:
        patch_status = "Not verified"

    if patch_applied is True:
        application_status = "Applied to the isolated working copy"
    elif patch_applied is False:
        application_status = "Not applied"
    else:
        application_status = "Not verified"

    # Go test status
    test_status = validation.get(
        "test_status",
        "not_run"
    )

    test_status_labels = {
        "passed": "Passed",
        "failed": "Failed",
        "skipped": "Skipped",
        "timeout": "Timed out",
        "not_run": "Not run"
    }

    test_description = test_status_labels.get(
        test_status,
        "Unknown"
    )

    stdout = validation.get("stdout", "").strip()
    stderr = validation.get("stderr", "").strip()

    # Build PR description
    pr = f"""# {title}

## Related Issue

Closes #{issue_number}

Repository: {owner}/{repo_name}

## Problem

{issue.get("description", "No issue description provided.")}

## Proposed Changes

This draft describes the changes contained in the generated patch.

"""

    if changed_files:
        pr += "### Files Changed\n\n"

        for file_path in changed_files:
            pr += f"- `{file_path}`\n"
    else:
        pr += "No changed file paths could be extracted from the patch.\n"

    pr += f"""

## Validation Results

- Patch applicability: {patch_status}
- Patch application: {application_status}
- Go test status: {test_description}

"""

    if stdout:
        pr += f"""### Test Output

```text
{stdout[:4000]}
```

"""

    if stderr:
        pr += f"""### Validation Messages

```text
{stderr[:4000]}
```

"""

    pr += """
## Review Notes

- This is an AI-generated pull request draft.
- Review the proposed code changes before merging.
- Verify the implementation and regression coverage.
- This script does not automatically submit a GitHub pull request.
"""

    return pr

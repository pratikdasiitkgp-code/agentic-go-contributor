
import re
from urllib.parse import urlparse

import requests


def extract_issue(issue_url):
    """
    Extract structured information from a public GitHub issue
    using the GitHub REST API.
    """

    # Step 1: Validate the GitHub URL
    parsed_url = urlparse(issue_url.strip())

    if parsed_url.netloc.lower() not in (
        "github.com",
        "www.github.com"
    ):
        raise ValueError(
            "Please provide a valid GitHub issue URL."
        )

    # Step 2: Extract owner, repository and issue number
    match = re.fullmatch(
        r"/([^/]+)/([^/]+)/issues/(\d+)/?",
        parsed_url.path
    )

    if not match:
        raise ValueError(
            "Invalid issue URL format. Expected:\n"
            "https://github.com/owner/repository/issues/123"
        )

    owner, repo_name, issue_number = match.groups()

    # Step 3: Construct GitHub API URL
    api_url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo_name}/issues/{issue_number}"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Agentic-Go-Contributor"
    }

    # Step 4: Fetch issue details
    try:
        response = requests.get(
            api_url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

    except requests.exceptions.HTTPError as error:
        raise ValueError(
            f"GitHub API returned an error: {response.status_code}. "
            "Check whether the repository and issue exist."
        ) from error

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            f"Could not connect to GitHub: {error}"
        ) from error

    data = response.json()

    # Step 5: Make sure the URL points to an issue, not a PR
    if "pull_request" in data:
        raise ValueError(
            "The supplied URL points to a pull request, not an issue."
        )

    # Step 6: Return structured issue information
    return {
        "title": data.get("title", ""),
        "description": data.get("body") or "",
        "issue_number": int(issue_number),
        "owner": owner,
        "repo_name": repo_name,
        "repo_url": f"https://github.com/{owner}/{repo_name}",
        "issue_url": issue_url,
        "labels": [
            label["name"]
            for label in data.get("labels", [])
        ]
    }

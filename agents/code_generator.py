
import os
import re

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError(
        "OPENAI_API_KEY is missing. Check your .env file."
    )

client = OpenAI(api_key=api_key)


def extract_git_diff(response_text):
    """
    Extract a clean Git diff from the LLM response.
    Reject responses that do not contain a valid-looking diff.
    """

    # Remove common Markdown code fences
    response_text = response_text.strip()

    response_text = re.sub(
        r"^```(?:diff|patch)?\s*",
        "",
        response_text
    )

    response_text = re.sub(
        r"\s*```$",
        "",
        response_text
    )

    # Locate the beginning of the Git diff
    diff_start = response_text.find("diff --git ")

    if diff_start == -1:
        raise ValueError(
            "Code generator did not return a Git diff."
        )

    patch = response_text[diff_start:].strip()

    # Basic structural checks
    if not re.search(r"^diff --git ", patch, re.MULTILINE):
        raise ValueError("Invalid Git diff header.")

    if not re.search(r"^@@ ", patch, re.MULTILINE):
        raise ValueError(
            "Git diff does not contain a valid change hunk."
        )

    return patch + "\n"


def generate_patch(issue, context, plan=None):
    """
    Generate a Git patch using issue details,
    retrieved repository context and planner analysis.
    """

    if not context or not context.strip():
        raise ValueError(
            "Repository context is empty. "
            "Cannot generate a repository-grounded patch."
        )

    planner_analysis = plan or (
        "No separate planner analysis was provided. "
        "Use the issue and repository context carefully."
    )

    prompt = f"""
You are an experienced Go developer contributing
to an open-source repository.

Your task is to generate a proposed Git patch
for the supplied GitHub issue.

GITHUB ISSUE:

Repository: {issue.get("owner")}/{issue.get("repo_name")}
Issue number: {issue.get("issue_number")}
Title: {issue.get("title")}

Description:
{issue.get("description")}

REPOSITORY CONTEXT RETRIEVED USING FAISS:

{context}

PLANNER ANALYSIS:

{planner_analysis}

REQUIREMENTS:

1. Understand the issue and identify the required code change.

2. Modify only files supported by the supplied repository context.
   Do not invent file paths or functions.

3. Use paths relative to the repository root.
   Do not include the local folder name "repositories".

4. Preserve existing project conventions and Go coding style.

5. Include appropriate test changes when the context supports them.

6. Avoid unrelated refactoring or unnecessary changes.

7. Do not claim that tests have passed.

OUTPUT FORMAT:

Return ONLY a standard unified Git diff.

The output must begin with:

diff --git a/

Use proper Git diff headers and change hunks.

Do not include:
- Markdown code fences
- Explanatory paragraphs
- PR descriptions
- Test execution claims
- Placeholder code
- Fabricated file contents

If the supplied context is insufficient to implement
the issue safely, return exactly:

INSUFFICIENT_CONTEXT

Do not guess.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful Go code contributor. "
                    "Generate repository-grounded Git patches. "
                    "Never fabricate source code or file paths."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1
    )

    result = response.choices[0].message.content or ""

    if "INSUFFICIENT_CONTEXT" in result:
        raise ValueError(
            "The retrieved context is insufficient "
            "to generate a reliable patch."
        )

    return extract_git_diff(result)

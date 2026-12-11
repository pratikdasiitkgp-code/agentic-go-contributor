
import os
import json

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError(
        "OPENAI_API_KEY is missing. Check your .env file."
    )

client = OpenAI(api_key=api_key)


def create_plan(issue, context=""):
    """
    Analyze a GitHub issue using retrieved repository context.

    Produces a structured implementation and testing plan.
    """

    prompt = f"""
You are a senior Go software engineer reviewing
an issue in an open-source repository.

Your task is to analyze the issue using the
provided repository context.

GITHUB ISSUE:

Repository: {issue.get("owner")}/{issue.get("repo_name")}
Issue Number: {issue.get("issue_number")}
Title: {issue.get("title")}

Description:
{issue.get("description")}

RETRIEVED REPOSITORY CONTEXT:

{context}

YOUR TASK:

1. ROOT CAUSE ANALYSIS
   - Explain the problem described in the issue.
   - Identify the likely underlying cause.
   - Distinguish confirmed evidence from hypotheses.

2. AFFECTED FILES
   - Identify relevant source files.
   - Use only file paths present in the retrieved context.
   - Explain why each file is relevant.
   - Do not invent file names.

3. FIX STRATEGY
   - Describe the proposed code changes.
   - Identify the relevant functions or logic.
   - Explain how the proposed changes address the issue.

4. TEST STRATEGY
   - Identify relevant existing test files if visible.
   - Suggest specific test cases.
   - Include normal cases and edge cases.
   - Do not claim tests have already been executed.

5. RISKS
   - Mention possible regressions or compatibility concerns.

IMPORTANT RULES:

- Base your analysis on the supplied repository context.
- Never invent source files, functions or test results.
- If the retrieved context is insufficient, explicitly say so.
- Separate confirmed facts from assumptions.
- Do not generate code or a Git patch at this stage.

Return valid JSON using this structure:

{{
    "root_cause": "",
    "evidence": [],
    "affected_files": [],
    "fix_strategy": [],
    "test_strategy": [],
    "risks": [],
    "missing_information": []
}}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an experienced Go engineer. "
                    "Be evidence-based and never fabricate "
                    "repository information."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={
            "type": "json_object"
        },
        temperature=0.2
    )

    result = response.choices[0].message.content

    # Verify that the model returned valid JSON
    plan = json.loads(result)

    return json.dumps(
        plan,
        indent=4
    )

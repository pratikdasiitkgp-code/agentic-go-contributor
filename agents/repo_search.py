
import os


EXCLUDED_DIRS = {
    ".git",
    ".github",
    "vendor",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "build",
    "dist"
}


def get_go_files(repo_path):
    """
    Collect Go source and test files from a repository.

    Excludes unnecessary directories while retaining
    *_test.go files for test discovery.
    """

    if not os.path.isdir(repo_path):
        raise FileNotFoundError(
            f"Repository directory not found: {repo_path}"
        )

    go_files = []

    for root, dirs, filenames in os.walk(
        repo_path,
        topdown=True
    ):
        # Avoid scanning irrelevant directories
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in EXCLUDED_DIRS
        ]

        for filename in filenames:
            if filename.endswith(".go"):
                file_path = os.path.join(
                    root,
                    filename
                )

                go_files.append(file_path)

    return sorted(go_files)

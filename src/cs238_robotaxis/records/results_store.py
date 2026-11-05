"""Results in the private Hugging Face dataset repository.

Decided (research/experiment-tracking/index.md, items 9 and 10): results live
in `nicolasnicbk/cs238-robotaxis-results`, never in git. The token is read
from `HF_TOKEN` by huggingface_hub; it is never printed or written.
"""

from __future__ import annotations

from pathlib import Path

RESULTS_REPO = "nicolasnicbk/cs238-robotaxis-results"


def upload_run(directory: Path, kind: str) -> str:
    """Upload one run folder to `<kind>/<folder name>/`; return its URL."""
    from huggingface_hub import HfApi

    path = f"{kind}/{directory.name}"
    HfApi().upload_folder(
        folder_path=str(directory),
        path_in_repo=path,
        repo_id=RESULTS_REPO,
        repo_type="dataset",
        commit_message=f"Add {path}",
    )
    return f"https://huggingface.co/datasets/{RESULTS_REPO}/tree/main/{path}"

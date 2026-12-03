import logging

import pandas as pd
from sqlmodel import Session

from src.data_collection.repo.repo import Repo
from src.shared.paths import REPOS_LIST_ORIGINAL

_logger = logging.getLogger(__name__)


def load_blockchain_repos_from_csv(session: Session) -> None:
    if not REPOS_LIST_ORIGINAL.is_file():
        raise FileNotFoundError(
            f"Repository list file not found: {REPOS_LIST_ORIGINAL}"
        )

    _logger.info("Loading blockchain repos from CSV=%s ...", REPOS_LIST_ORIGINAL)

    df = pd.read_csv(REPOS_LIST_ORIGINAL)
    blockchain_repos = df.loc[
        df["blockchain"].fillna("").astype(str).str.strip().ne("") & df["url"].notna()
    ]

    for _, row in blockchain_repos.iterrows():
        repo_id = int(row["id"])
        repo = session.get(Repo, repo_id) or Repo(id=repo_id)

        repo.api_url = row["url"]
        repo.name = row["name"]
        repo.owner_login = row["owner"]
        repo.blockchain = (
            str(row["blockchain"]).strip() if pd.notna(row["blockchain"]) else None
        )
        repo.category = (
            str(row["Category"]).strip() if pd.notna(row["Category"]) else None
        )

        session.add(repo)

    session.commit()

    _logger.info("Finished loading repos from CSV.")

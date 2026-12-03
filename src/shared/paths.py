from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

DB_FILE = PROJECT_ROOT / "data" / "repos_data.sqlite"
ENV_FILE = PROJECT_ROOT / ".env"
LOGS_DIR = PROJECT_ROOT / "logs"
REPOS_LIST_BLOCKCHAIN = PROJECT_ROOT / "data" / "blockchain_repos.csv"
REPOS_LIST_ORIGINAL = PROJECT_ROOT / "data" / "repo-metadata-das_et_al.csv"
RESULTS_OUTPUT_DIR = PROJECT_ROOT / "results"

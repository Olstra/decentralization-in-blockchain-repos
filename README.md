# Decentralization in Blockchain Codebases

A Python pipeline for selecting blockchain repositories, collecting GitHub
repository data, measuring decentralization, and generating analysis
visualizations.

## Requirements

- Python 3.13 or newer
- [`uv`](https://docs.astral.sh/uv/)
- A GitHub personal access token

## Setup

Install dependencies:

```bash
uv sync
```

Create your local environment file:

```bash
cp .env.example .env
```

Set `GITHUB_TOKEN` in `.env`:

```text
GITHUB_TOKEN="<your-github-token>"
```

## Run

Run the project entry point:

```bash
uv run python -m src
```

The default entry point creates visualizations using the repositories stored
in `data/repos_data.sqlite`. Logs are written to `logs/`.

## Tests

```bash
uv run pytest
```

## Project Structure

- `src/repo_selection/` - selects and matches blockchain repositories
- `src/data_collection/` - collects commits, pull requests, issues, and reviews
- `src/analysis/` - calculates decentralization and issue-resolution metrics
- `src/visualizations/` - creates analysis plots
- `src/persistance/` - database models and SQLite setup
- `data/` - repository metadata and the SQLite database

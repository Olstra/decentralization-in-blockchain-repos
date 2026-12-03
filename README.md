# Decentralization in Blockchain Codebases
TODO: add description

---
## 🛠️ Project Setup & Prerequisites

This project uses [`uv`](https://docs.astral.sh/uv/) for fast Python dependency management.

### 1. Install `uv`

If you do not have `uv` installed, install it via standalone installer or Package Manager:

```bash
# macOS/Linux
curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh

# macOS via Homebrew
brew install uv
```

### 2. Environment Configuration

1. Copy the template environment file:
   ```bash
   cp .env.example .env
   ```
2. Fill in your respective API keys inside `.env` (OpenAI, Anthropic, Google, xAI, CoinGecko, etc.).

### 3. Install Dependencies with `uv`

Sync project dependencies and create a virtual environment automatically:

```bash
uv sync
```

### 4. Run the architecture miner

On Windows, repository clones automatically enable Git's `core.longpaths`
option. The default clone timeout is 15 minutes; it can be increased for
especially large repositories:

```powershell
uv run python -m src --clone-timeout 1800 --workers 2
```

A normal run resets repositories with `analysis_status='failed'` to `pending`
and retries them automatically. The `--reset-failed` option remains available
for explicitly selecting this behavior.

Each repository has a 300-second processing timeout by default. Use
`--task-timeout` to change it; timed-out repositories are marked as failed and
the next pending repository is started.

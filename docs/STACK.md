# Stack

## Used

| Tool | Why |
|---|---|
| Python >= 3.10 | Widest supported range that still allows modern typing syntax. |
| uv | Fast, reproducible environments and builds. |
| hatchling | Simple, standards-based build backend; no setup.py. |
| ruff | Lint and format in one fast tool. |
| pytest + pytest-cov | Test runner with coverage reporting. |

## Discarded

| Tool | Why not |
|---|---|
| Poetry | Slower, and uv covers the same needs with standard dependency groups. |
| black + isort + flake8 | Replaced by ruff: one tool instead of three. |

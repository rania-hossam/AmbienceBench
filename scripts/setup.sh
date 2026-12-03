#!/usr/bin/env bash
# Step 1: create the Python environment (Python 3.14, vLLM, PyTorch) under $AMBIENCEBENCH_WORK.
# Uses uv. Model caches and temporary files also go under the working directory.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | UV_NO_MODIFY_PATH=1 sh; }
uv venv "$AMBIENCEBENCH_WORK/.venv" --python 3.14 --seed --managed-python
source "$AMBIENCEBENCH_WORK/.venv/bin/activate"
uv pip install -r requirements.txt
python -c "import torch; print('cards:', torch.cuda.device_count(), torch.cuda.get_device_name(0))"

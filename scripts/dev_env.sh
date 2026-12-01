# Source this to keep all tool state inside the project folder (laptop dev only).
#   source scripts/dev_env.sh
_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$_ROOT/.tools/uvenv/Scripts:$PATH"
export UV_PYTHON_INSTALL_DIR="$_ROOT/.uv/python"
export HF_HOME="$_ROOT/.cache/huggingface"
export HF_HUB_DISABLE_TELEMETRY=1
export PYTHONUTF8=1
export HF_HUB_DISABLE_SYMLINKS_WARNING=1

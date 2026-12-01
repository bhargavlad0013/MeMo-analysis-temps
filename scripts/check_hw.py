"""Print GPU name, VRAM, CUDA version, bf16 support and the recommended model config.

Usage: uv run python scripts/check_hw.py
"""

from ixmem.utils.hw import format_hw, inspect_hw

if __name__ == "__main__":
    print(format_hw(inspect_hw()))

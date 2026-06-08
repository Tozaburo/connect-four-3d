from __future__ import annotations

import argparse
import os

from .ai import CodexExecAI
from .tui import run_tui


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Play 4x4x4 Connect Four against Codex exec in the terminal."
    )
    parser.add_argument(
        "--ai",
        choices=("codex", "heuristic"),
        default=os.environ.get("CONNECT4_AI", "codex"),
        help="AI backend. 'codex' calls codex exec and falls back to heuristic.",
    )
    parser.add_argument(
        "--codex-command",
        default=os.environ.get("CONNECT4_CODEX_COMMAND", "codex"),
        help="Command used for Codex CLI. 'exec' is appended if missing.",
    )
    parser.add_argument(
        "--codex-timeout",
        type=float,
        default=float(os.environ.get("CONNECT4_CODEX_TIMEOUT", "40")),
        help="Seconds to wait for codex exec before falling back.",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=int(os.environ.get("CONNECT4_HEURISTIC_DEPTH", "3")),
        help="Fallback heuristic minimax depth.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ai = CodexExecAI(
        enabled=args.ai == "codex",
        command=args.codex_command,
        timeout=args.codex_timeout,
        fallback_depth=max(1, args.depth),
    )
    run_tui(ai)
    return 0

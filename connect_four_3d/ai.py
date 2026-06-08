from __future__ import annotations

import json
import re
import shlex
import subprocess
from dataclasses import dataclass

from .core import (
    SIZE,
    WINNING_LINES,
    Board,
    coord_name,
    opponent,
)


@dataclass(frozen=True)
class AIMove:
    x: int
    y: int
    source: str
    reason: str = ""
    reasoning_effort: str = ""


@dataclass(frozen=True)
class ReasoningDecision:
    effort: str = "xhigh"
    reason: str = "fixed reasoning mode"


REASONING_EFFORT = "xhigh"


class CodexExecAI:
    def __init__(
        self,
        *,
        enabled: bool = True,
        command: str = "codex",
        timeout: float = 40.0,
        fallback_depth: int = 3,
    ) -> None:
        self.enabled = enabled
        self.command = command
        self.timeout = timeout
        self.fallback_depth = fallback_depth
        self.last_error = ""
        self.last_reasoning_decision = ReasoningDecision()

    def choose_move(self, board: Board, piece: str) -> AIMove:
        decision = ReasoningDecision()
        self.last_reasoning_decision = decision
        if self.enabled:
            try:
                return self._choose_with_codex(board, piece, decision)
            except Exception as exc:  # The TUI surfaces this and keeps the game playable.
                self.last_error = str(exc)

        move = choose_heuristic_move(board, piece, depth=self.fallback_depth)
        source = f"heuristic depth {self.fallback_depth}"
        reason = (
            f"codex exec fallback after {decision.effort}"
            if self.last_error
            else "local heuristic"
        )
        return AIMove(move[0], move[1], source, reason, decision.effort)

    def _choose_with_codex(
        self,
        board: Board,
        piece: str,
        decision: ReasoningDecision,
    ) -> AIMove:
        prompt = build_codex_prompt(board, piece)
        args = build_codex_exec_args(self.command, prompt, decision.effort)

        completed = subprocess.run(
            args,
            text=True,
            capture_output=True,
            timeout=self.timeout,
            check=False,
        )
        output = "\n".join(part for part in (completed.stdout, completed.stderr) if part)
        if completed.returncode != 0:
            raise RuntimeError(
                f"codex exec exited with {completed.returncode}: {output.strip()[:500]}"
            )

        payload = parse_json_object(output)
        x = int(payload["x"])
        y = int(payload["y"])
        legal = set(board.legal_moves())
        if (x, y) not in legal:
            raise RuntimeError(
                f"codex exec returned illegal move {(x, y)!r}; "
                f"legal moves are {sorted(legal)!r}"
            )
        reason = str(payload.get("reason", "")).strip()
        if decision.reason and reason:
            reason = f"{reason}; {decision.reason}"
        elif decision.reason:
            reason = decision.reason
        return AIMove(x, y, "codex exec", reason, decision.effort)


def build_codex_exec_args(command: str, prompt: str, reasoning_effort: str) -> list[str]:
    if reasoning_effort != REASONING_EFFORT:
        raise ValueError(f"reasoning effort must be {REASONING_EFFORT!r}")
    args = shlex.split(command)
    if not args:
        raise RuntimeError("empty codex command")
    if "exec" not in args and "e" not in args:
        args.append("exec")
    args.extend(["-c", f"model_reasoning_effort={reasoning_effort}", prompt])
    return args


def build_codex_prompt(board: Board, piece: str) -> str:
    payload = board.to_prompt_payload(piece)
    opponent_piece = opponent(piece)
    return (
        "You are the AI player in a 4x4x4 Connect Four game.\n"
        "Rules: a move chooses only x and y. The piece falls to the lowest "
        "available z in that column. Four equal pieces in any straight line "
        "wins: vertical, horizontal, any 2-axis diagonal, or any 3-axis "
        "diagonal.\n"
        f"You are {piece}; the opponent is {opponent_piece}. "
        "Choose a legal move that maximizes your chance to win. If you can win "
        "immediately, do it. If the opponent can win immediately, block it.\n"
        "Return only a single JSON object with integer zero-based coordinates "
        'in this exact shape: {"x": 0, "y": 0, "reason": "short reason"}.\n'
        "Board state JSON follows:\n"
        f"{json.dumps(payload, ensure_ascii=False)}"
    )


def parse_json_object(text: str) -> dict[str, object]:
    stripped = text.strip()
    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError:
        matches = list(re.finditer(r"\{.*?\}", stripped, flags=re.DOTALL))
        if not matches:
            raise RuntimeError(f"no JSON object found in codex output: {stripped[:500]}")
        payload = json.loads(matches[-1].group(0))

    if not isinstance(payload, dict) or "x" not in payload or "y" not in payload:
        raise RuntimeError(f"codex output must contain x and y: {payload!r}")
    return payload


def choose_heuristic_move(board: Board, piece: str, *, depth: int = 3) -> tuple[int, int]:
    legal = board.legal_moves()
    if not legal:
        raise RuntimeError("no legal moves")

    for move in ordered_moves(legal):
        child = board.clone()
        child.drop(piece, *move)
        if (winner := child.check_winner()) and winner.piece == piece:
            return move

    enemy = opponent(piece)
    for move in ordered_moves(legal):
        child = board.clone()
        child.drop(enemy, *move)
        if (winner := child.check_winner()) and winner.piece == enemy:
            return move

    best_move = ordered_moves(legal)[0]
    best_score = -10**12
    for move in ordered_moves(legal):
        child = board.clone()
        child.drop(piece, *move)
        score = minimax(
            child,
            to_move=enemy,
            maximizing_piece=piece,
            depth=max(0, depth - 1),
            alpha=-10**12,
            beta=10**12,
        )
        score += center_bias(*move)
        if score > best_score:
            best_score = score
            best_move = move
    return best_move


def minimax(
    board: Board,
    *,
    to_move: str,
    maximizing_piece: str,
    depth: int,
    alpha: int,
    beta: int,
) -> int:
    winner = board.check_winner()
    if winner:
        remaining = SIZE * SIZE * SIZE - len(board.move_history)
        if winner.piece == maximizing_piece:
            return 1_000_000 + remaining
        return -1_000_000 - remaining
    if board.is_draw():
        return 0
    if depth == 0:
        return evaluate_board(board, maximizing_piece)

    moves = ordered_moves(board.legal_moves())
    if to_move == maximizing_piece:
        value = -10**12
        for move in moves:
            child = board.clone()
            child.drop(to_move, *move)
            value = max(
                value,
                minimax(
                    child,
                    to_move=opponent(to_move),
                    maximizing_piece=maximizing_piece,
                    depth=depth - 1,
                    alpha=alpha,
                    beta=beta,
                ),
            )
            alpha = max(alpha, value)
            if beta <= alpha:
                break
        return value

    value = 10**12
    for move in moves:
        child = board.clone()
        child.drop(to_move, *move)
        value = min(
            value,
            minimax(
                child,
                to_move=opponent(to_move),
                maximizing_piece=maximizing_piece,
                depth=depth - 1,
                alpha=alpha,
                beta=beta,
            ),
        )
        beta = min(beta, value)
        if beta <= alpha:
            break
    return value


def evaluate_board(board: Board, piece: str) -> int:
    enemy = opponent(piece)
    score = 0
    for line in WINNING_LINES:
        pieces = [board.cell(*cell) for cell in line]
        own_count = pieces.count(piece)
        enemy_count = pieces.count(enemy)
        if own_count and enemy_count:
            continue
        if own_count:
            score += line_weight(own_count)
        elif enemy_count:
            score -= line_weight(enemy_count) + (10 if enemy_count == 3 else 0)
    return score


def line_weight(count: int) -> int:
    return {0: 0, 1: 2, 2: 18, 3: 650, 4: 1_000_000}[count]


def center_bias(x: int, y: int) -> int:
    return int((6 - abs((x * 2) - 3) - abs((y * 2) - 3)) * 3)


def ordered_moves(moves: tuple[tuple[int, int], ...]) -> list[tuple[int, int]]:
    return sorted(moves, key=lambda move: (-center_bias(*move), coord_name(*move)))

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterable

SIZE = 4
EMPTY = "."
BLACK = "B"
WHITE = "W"
PIECES = {BLACK, WHITE}


@dataclass(frozen=True)
class Move:
    piece: str
    x: int
    y: int
    z: int


@dataclass(frozen=True)
class Win:
    piece: str
    cells: tuple[tuple[int, int, int], ...]


def opponent(piece: str) -> str:
    if piece == BLACK:
        return WHITE
    if piece == WHITE:
        return BLACK
    raise ValueError(f"unknown piece: {piece!r}")


def in_bounds(x: int, y: int, z: int) -> bool:
    return 0 <= x < SIZE and 0 <= y < SIZE and 0 <= z < SIZE


def coord_name(x: int, y: int) -> str:
    return f"{chr(ord('A') + x)}{y + 1}"


def cell_name(x: int, y: int, z: int) -> str:
    return f"{coord_name(x, y)}:{z + 1}"


def _canonical_directions() -> tuple[tuple[int, int, int], ...]:
    directions: list[tuple[int, int, int]] = []
    for dx, dy, dz in product((-1, 0, 1), repeat=3):
        if (dx, dy, dz) == (0, 0, 0):
            continue
        first_nonzero = next(value for value in (dx, dy, dz) if value != 0)
        if first_nonzero > 0:
            directions.append((dx, dy, dz))
    return tuple(directions)


DIRECTIONS = _canonical_directions()


def _generate_winning_lines() -> tuple[tuple[tuple[int, int, int], ...], ...]:
    lines: list[tuple[tuple[int, int, int], ...]] = []
    for x, y, z in product(range(SIZE), repeat=3):
        for dx, dy, dz in DIRECTIONS:
            previous = (x - dx, y - dy, z - dz)
            if in_bounds(*previous):
                continue

            cells = tuple((x + dx * i, y + dy * i, z + dz * i) for i in range(SIZE))
            if all(in_bounds(*cell) for cell in cells):
                lines.append(cells)
    return tuple(lines)


WINNING_LINES = _generate_winning_lines()


class Board:
    def __init__(self) -> None:
        self._grid = [
            [[EMPTY for _x in range(SIZE)] for _y in range(SIZE)]
            for _z in range(SIZE)
        ]
        self.move_history: list[Move] = []

    def clone(self) -> Board:
        new = Board()
        new._grid = [[row[:] for row in layer] for layer in self._grid]
        new.move_history = self.move_history[:]
        return new

    def cell(self, x: int, y: int, z: int) -> str:
        if not in_bounds(x, y, z):
            raise ValueError(f"cell is out of bounds: {(x, y, z)!r}")
        return self._grid[z][y][x]

    def height(self, x: int, y: int) -> int:
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            raise ValueError(f"column is out of bounds: {(x, y)!r}")
        return sum(1 for z in range(SIZE) if self._grid[z][y][x] != EMPTY)

    def landing_z(self, x: int, y: int) -> int | None:
        height = self.height(x, y)
        if height >= SIZE:
            return None
        return height

    def legal_moves(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (x, y)
            for y in range(SIZE)
            for x in range(SIZE)
            if self.landing_z(x, y) is not None
        )

    def drop(self, piece: str, x: int, y: int) -> Move:
        if piece not in PIECES:
            raise ValueError(f"unknown piece: {piece!r}")
        z = self.landing_z(x, y)
        if z is None:
            raise ValueError(f"column is full: {coord_name(x, y)}")

        self._grid[z][y][x] = piece
        move = Move(piece=piece, x=x, y=y, z=z)
        self.move_history.append(move)
        return move

    def check_winner(self) -> Win | None:
        for line in WINNING_LINES:
            first = self.cell(*line[0])
            if first == EMPTY:
                continue
            if all(self.cell(*cell) == first for cell in line[1:]):
                return Win(first, line)
        return None

    def is_draw(self) -> bool:
        return self.check_winner() is None and all(
            self.landing_z(x, y) is None for y in range(SIZE) for x in range(SIZE)
        )

    def top_piece(self, x: int, y: int) -> str:
        for z in range(SIZE - 1, -1, -1):
            piece = self._grid[z][y][x]
            if piece != EMPTY:
                return piece
        return EMPTY

    def occupied_cells(self) -> Iterable[dict[str, int | str]]:
        for z, y, x in product(range(SIZE), repeat=3):
            piece = self._grid[z][y][x]
            if piece != EMPTY:
                yield {"x": x, "y": y, "z": z, "piece": piece}

    def to_prompt_payload(self, to_move: str) -> dict[str, object]:
        return {
            "size": SIZE,
            "to_move": to_move,
            "pieces": {"black": BLACK, "white": WHITE, "empty": EMPTY},
            "coordinates": {
                "x": "0-3, displayed as A-D",
                "y": "0-3, displayed as 1-4",
                "z": "0-3, automatic by gravity; 0 is bottom",
            },
            "legal_moves": [
                {
                    "x": x,
                    "y": y,
                    "coord": coord_name(x, y),
                    "landing_z": self.landing_z(x, y),
                }
                for x, y in self.legal_moves()
            ],
            "cells": list(self.occupied_cells()),
            "move_history": [
                {
                    "piece": move.piece,
                    "x": move.x,
                    "y": move.y,
                    "z": move.z,
                    "coord": coord_name(move.x, move.y),
                }
                for move in self.move_history
            ],
        }

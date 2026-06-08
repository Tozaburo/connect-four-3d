# Connect Four 3D

A terminal 4x4x4 Connect Four game where you play against Codex.

Pieces fall with gravity. The first player to connect four pieces in any straight line wins, including rows, columns, verticals, 2-axis diagonals, and 3-axis diagonals.

## Run

```bash
python3 -m connect_four_3d
```

Use the local fallback AI only:

```bash
python3 -m connect_four_3d --ai heuristic
```

## Controls

- Arrow keys or `hjkl`: move the cursor
- Enter: drop a piece
- Enter after a Codex move: continue to your turn
- `q`: quit
- `r`: restart after a game ends

## AI

The Codex player is called through:

```bash
codex exec -c model_reasoning_effort=xhigh
```

If Codex is unavailable or returns an invalid move, the game falls back to a local minimax-based AI.

## Test

```bash
python3 -m unittest discover -s tests
```

The game uses only the Python standard library.

from __future__ import annotations

import curses
from dataclasses import dataclass

from .ai import AIMove, CodexExecAI
from .core import BLACK, EMPTY, SIZE, WHITE, Board, Move, Win, cell_name, coord_name, opponent

SYMBOLS = {BLACK: "X", WHITE: "O", EMPTY: "."}
NAMES = {BLACK: "Black X", WHITE: "White O"}


@dataclass
class GameState:
    board: Board
    human_piece: str
    ai_piece: str
    turn: str = BLACK
    cursor_x: int = 1
    cursor_y: int = 1
    message: str = ""
    ai_note: str = ""
    winner: Win | None = None
    draw: bool = False
    last_ai_move: Move | None = None
    awaiting_ai_ack: bool = False


def run_tui(ai: CodexExecAI) -> None:
    curses.wrapper(lambda stdscr: _run(stdscr, ai))


def _run(stdscr: curses.window, ai: CodexExecAI) -> None:
    setup_screen(stdscr)
    human_first = choose_turn_order(stdscr)
    human_piece = BLACK if human_first else WHITE
    state = GameState(
        board=Board(),
        human_piece=human_piece,
        ai_piece=opponent(human_piece),
        message="Arrow keys move. Enter drops. q quits.",
    )

    while True:
        draw_game(stdscr, state, ai)
        if state.winner or state.draw:
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 27):
                return
            if key in (ord("r"), ord("R")):
                human_first = choose_turn_order(stdscr)
                human_piece = BLACK if human_first else WHITE
                state = GameState(
                    board=Board(),
                    human_piece=human_piece,
                    ai_piece=opponent(human_piece),
                    message="New game.",
                )
            continue

        if state.awaiting_ai_ack:
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 27):
                return
            if key in (curses.KEY_ENTER, 10, 13):
                acknowledge_ai_move(state)
            continue

        if state.turn == state.ai_piece:
            state.message = "Codex is thinking..."
            draw_game(stdscr, state, ai)
            ai_move = ai.choose_move(state.board, state.ai_piece)
            apply_ai_move(state, ai_move)
            continue

        key = stdscr.getch()
        if key in (ord("q"), ord("Q"), 27):
            return
        if key in (curses.KEY_LEFT, ord("h"), ord("H")):
            state.cursor_x = max(0, state.cursor_x - 1)
            state.message = ""
        elif key in (curses.KEY_RIGHT, ord("l"), ord("L")):
            state.cursor_x = min(SIZE - 1, state.cursor_x + 1)
            state.message = ""
        elif key in (curses.KEY_UP, ord("k"), ord("K")):
            state.cursor_y = max(0, state.cursor_y - 1)
            state.message = ""
        elif key in (curses.KEY_DOWN, ord("j"), ord("J")):
            state.cursor_y = min(SIZE - 1, state.cursor_y + 1)
            state.message = ""
        elif key in (curses.KEY_ENTER, 10, 13):
            apply_human_move(state)


def setup_screen(stdscr: curses.window) -> None:
    curses.curs_set(0)
    stdscr.keypad(True)
    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_CYAN, -1)
        curses.init_pair(2, curses.COLOR_YELLOW, -1)
        curses.init_pair(3, curses.COLOR_GREEN, -1)
        curses.init_pair(4, curses.COLOR_RED, -1)


def choose_turn_order(stdscr: curses.window) -> bool:
    selected = 0
    options = (
        ("You first", "You play Black X and make the opening move."),
        ("Codex first", "Codex plays Black X. You respond as White O."),
    )
    while True:
        stdscr.erase()
        safe_add(stdscr, 1, 2, "3D CONNECT FOUR", curses.A_BOLD)
        safe_add(stdscr, 3, 2, "Choose turn order")
        for index, (label, description) in enumerate(options):
            marker = ">" if index == selected else " "
            attr = curses.A_REVERSE if index == selected else curses.A_NORMAL
            safe_add(stdscr, 5 + index * 2, 4, f"{marker} {label}", attr)
            safe_add(stdscr, 6 + index * 2, 8, description)
        safe_add(stdscr, 11, 2, "Arrow keys select. Enter confirms. q quits.")
        stdscr.refresh()

        key = stdscr.getch()
        if key in (ord("q"), ord("Q"), 27):
            raise SystemExit
        if key in (curses.KEY_UP, curses.KEY_DOWN, ord("j"), ord("k"), ord("J"), ord("K")):
            selected = 1 - selected
        elif key in (curses.KEY_ENTER, 10, 13):
            return selected == 0


def apply_human_move(state: GameState) -> None:
    x = state.cursor_x
    y = state.cursor_y
    if state.board.landing_z(x, y) is None:
        state.message = f"{coord_name(x, y)} is full. Choose another column."
        return
    move = state.board.drop(state.human_piece, x, y)
    state.message = f"You dropped {SYMBOLS[move.piece]} at {cell_name(move.x, move.y, move.z)}."
    finish_turn(state)


def apply_ai_move(state: GameState, ai_move: AIMove) -> None:
    try:
        move = state.board.drop(state.ai_piece, ai_move.x, ai_move.y)
    except ValueError as exc:
        state.message = f"AI returned an invalid move: {exc}"
        return

    note = f"{ai_move.source}"
    if ai_move.reasoning_effort:
        note += f" / effort {ai_move.reasoning_effort}"
    if ai_move.reason:
        note += f" / {ai_move.reason}"
    state.ai_note = note
    state.message = (
        f"Codex dropped {SYMBOLS[move.piece]} at {cell_name(move.x, move.y, move.z)}. "
        "Press Enter to continue."
    )
    state.last_ai_move = move
    state.winner = state.board.check_winner()
    state.draw = state.board.is_draw()
    if not state.winner and not state.draw:
        state.awaiting_ai_ack = True


def acknowledge_ai_move(state: GameState) -> None:
    state.awaiting_ai_ack = False
    state.last_ai_move = None
    state.turn = state.human_piece
    state.message = "Your turn. Choose a column and press Enter."


def finish_turn(state: GameState) -> None:
    state.winner = state.board.check_winner()
    state.draw = state.board.is_draw()
    if not state.winner and not state.draw:
        state.turn = opponent(state.turn)


def draw_game(stdscr: curses.window, state: GameState, ai: CodexExecAI) -> None:
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    if height < 27 or width < 78:
        safe_add(stdscr, 1, 2, "Terminal too small. Please resize to at least 78x27.")
        stdscr.refresh()
        return

    safe_add(stdscr, 0, 2, "3D CONNECT FOUR", curses.A_BOLD)
    safe_add(stdscr, 1, 2, "Top view: choose a column. z is filled from bottom to top.")
    safe_add(stdscr, 2, 2, f"You: {NAMES[state.human_piece]}   Codex: {NAMES[state.ai_piece]}")

    if state.winner:
        result = "You win." if state.winner.piece == state.human_piece else "Codex wins."
        safe_add(stdscr, 3, 2, f"{result} Press r to restart or q to quit.", color(3) | curses.A_BOLD)
    elif state.draw:
        safe_add(stdscr, 3, 2, "Draw. Press r to restart or q to quit.", color(3) | curses.A_BOLD)
    elif state.awaiting_ai_ack:
        safe_add(
            stdscr,
            3,
            2,
            "Codex move shown. Press Enter to start your input.",
            color(3) | curses.A_BOLD,
        )
    else:
        actor = "You" if state.turn == state.human_piece else "Codex"
        safe_add(stdscr, 3, 2, f"Turn: {actor} ({NAMES[state.turn]})")

    draw_top_view(stdscr, 5, 2, state)
    draw_layers(stdscr, 5, 34, state)
    draw_move_log(stdscr, 17, 2, state)
    draw_help(stdscr, 22, 2, ai)

    if state.message:
        safe_add(stdscr, height - 3, 2, state.message, color(1) | curses.A_BOLD)
    if ai.last_error:
        safe_add(stdscr, height - 2, 2, f"codex exec fallback: {ai.last_error[:120]}", color(4))
    elif state.ai_note:
        safe_add(stdscr, height - 2, 2, f"AI: {state.ai_note}")
    stdscr.refresh()


def draw_top_view(stdscr: curses.window, row: int, col: int, state: GameState) -> None:
    safe_add(stdscr, row, col, "TOP VIEW", curses.A_BOLD)
    safe_add(stdscr, row + 1, col + 8, "A      B      C      D")
    win_cells = set(state.winner.cells) if state.winner else set()
    highlighted = state.last_ai_move
    for y in range(SIZE):
        safe_add(stdscr, row + 3 + y * 2, col, str(y + 1))
        for x in range(SIZE):
            top = SYMBOLS[state.board.top_piece(x, y)]
            height = state.board.height(x, y)
            landing = state.board.landing_z(x, y)
            text = f" {top}{height} "
            attr = piece_attr(state.board.top_piece(x, y))
            if any((x, y, z) in win_cells for z in range(SIZE)):
                attr |= curses.A_BOLD | color(3)
            if highlighted and x == highlighted.x and y == highlighted.y:
                attr |= curses.A_REVERSE | curses.A_BOLD | color(3)
            if (
                not state.awaiting_ai_ack
                and x == state.cursor_x
                and y == state.cursor_y
                and state.turn == state.human_piece
            ):
                attr |= curses.A_REVERSE
            if landing is None and not (
                highlighted and x == highlighted.x and y == highlighted.y
            ):
                attr |= curses.A_DIM
            safe_add(stdscr, row + 3 + y * 2, col + 6 + x * 7, text, attr)
    safe_add(stdscr, row + 12, col, "Cell text is top-piece + column height, e.g. X3.")


def draw_layers(stdscr: curses.window, row: int, col: int, state: GameState) -> None:
    safe_add(stdscr, row, col, "LAYERS", curses.A_BOLD)
    win_cells = set(state.winner.cells) if state.winner else set()
    highlighted_cell = None
    if state.last_ai_move:
        highlighted_cell = (
            state.last_ai_move.x,
            state.last_ai_move.y,
            state.last_ai_move.z,
        )
    start = row + 2
    for display_index, z in enumerate(range(SIZE - 1, -1, -1)):
        block_col = col + (display_index % 2) * 21
        block_row = start + (display_index // 2) * 8
        label = "top" if z == SIZE - 1 else "bottom" if z == 0 else ""
        safe_add(stdscr, block_row, block_col, f"z={z + 1} {label}".rstrip())
        safe_add(stdscr, block_row + 1, block_col + 4, "A B C D")
        for y in range(SIZE):
            safe_add(stdscr, block_row + 2 + y, block_col, str(y + 1))
            for x in range(SIZE):
                piece = state.board.cell(x, y, z)
                attr = piece_attr(piece)
                if (x, y, z) in win_cells:
                    attr |= curses.A_BOLD | curses.A_REVERSE | color(3)
                elif highlighted_cell == (x, y, z):
                    attr |= curses.A_BOLD | curses.A_REVERSE | color(3)
                safe_add(
                    stdscr,
                    block_row + 2 + y,
                    block_col + 4 + x * 2,
                    SYMBOLS[piece],
                    attr,
                )


def draw_move_log(stdscr: curses.window, row: int, col: int, state: GameState) -> None:
    safe_add(stdscr, row, col, "LAST MOVES", curses.A_BOLD)
    moves = state.board.move_history[-6:]
    if not moves:
        safe_add(stdscr, row + 1, col, "No moves yet.")
        return
    for index, move in enumerate(reversed(moves)):
        owner = "You" if move.piece == state.human_piece else "Codex"
        safe_add(
            stdscr,
            row + 1 + index,
            col,
            f"{len(state.board.move_history) - index:02d}. {owner:<5} "
            f"{SYMBOLS[move.piece]} {cell_name(move.x, move.y, move.z)}",
        )


def draw_help(stdscr: curses.window, row: int, col: int, ai: CodexExecAI) -> None:
    safe_add(stdscr, row, col, "CONTROLS", curses.A_BOLD)
    safe_add(stdscr, row + 1, col, "Arrow keys / hjkl: move cursor   Enter: drop   q: quit")
    mode = "codex exec with heuristic fallback" if ai.enabled else "local heuristic"
    safe_add(stdscr, row + 2, col, f"AI mode: {mode}")
    decision = ai.last_reasoning_decision
    safe_add(stdscr, row + 3, col, f"Reasoning: {decision.effort} ({decision.reason})")


def piece_attr(piece: str) -> int:
    if piece == BLACK:
        return color(1) | curses.A_BOLD
    if piece == WHITE:
        return color(2) | curses.A_BOLD
    return curses.A_NORMAL


def color(number: int) -> int:
    if curses.has_colors():
        return curses.color_pair(number)
    return curses.A_NORMAL


def safe_add(
    window: curses.window,
    row: int,
    col: int,
    text: str,
    attr: int = curses.A_NORMAL,
) -> None:
    height, width = window.getmaxyx()
    if row < 0 or row >= height or col < 0 or col >= width:
        return
    visible = text[: max(0, width - col - 1)]
    if not visible:
        return
    try:
        window.addstr(row, col, visible, attr)
    except curses.error:
        pass

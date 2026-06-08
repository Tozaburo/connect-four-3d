import unittest

from connect_four_3d.ai import choose_heuristic_move
from connect_four_3d.core import BLACK, WHITE, SIZE, WINNING_LINES, Board


class CoreRulesTest(unittest.TestCase):
    def test_winning_line_count_is_standard_4x4x4_count(self) -> None:
        self.assertEqual(len(WINNING_LINES), 76)

    def test_gravity_fills_from_bottom(self) -> None:
        board = Board()
        first = board.drop(BLACK, 0, 0)
        second = board.drop(WHITE, 0, 0)

        self.assertEqual(first.z, 0)
        self.assertEqual(second.z, 1)
        self.assertEqual(board.height(0, 0), 2)

    def test_full_column_is_not_legal(self) -> None:
        board = Board()
        for _ in range(SIZE):
            board.drop(BLACK, 0, 0)

        self.assertIsNone(board.landing_z(0, 0))
        self.assertNotIn((0, 0), board.legal_moves())

    def test_vertical_win(self) -> None:
        board = Board()
        for _ in range(SIZE):
            board.drop(BLACK, 0, 0)

        winner = board.check_winner()
        self.assertIsNotNone(winner)
        assert winner is not None
        self.assertEqual(winner.piece, BLACK)

    def test_horizontal_win(self) -> None:
        board = Board()
        for x in range(SIZE):
            board.drop(WHITE, x, 2)

        winner = board.check_winner()
        self.assertIsNotNone(winner)
        assert winner is not None
        self.assertEqual(winner.piece, WHITE)

    def test_two_axis_diagonal_win(self) -> None:
        board = Board()
        for index in range(SIZE):
            for _support in range(index):
                board.drop(WHITE, index, 0)
            board.drop(BLACK, index, 0)

        winner = board.check_winner()
        self.assertIsNotNone(winner)
        assert winner is not None
        self.assertEqual(winner.piece, BLACK)

    def test_three_axis_diagonal_win(self) -> None:
        board = Board()
        for index in range(SIZE):
            for _support in range(index):
                board.drop(WHITE, index, index)
            board.drop(BLACK, index, index)

        winner = board.check_winner()
        self.assertIsNotNone(winner)
        assert winner is not None
        self.assertEqual(winner.piece, BLACK)
        self.assertEqual(
            winner.cells,
            ((0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 3, 3)),
        )

    def test_heuristic_takes_immediate_win(self) -> None:
        board = Board()
        for x in range(3):
            board.drop(BLACK, x, 0)

        self.assertEqual(choose_heuristic_move(board, BLACK, depth=2), (3, 0))

    def test_heuristic_blocks_immediate_win(self) -> None:
        board = Board()
        for x in range(3):
            board.drop(WHITE, x, 0)

        self.assertEqual(choose_heuristic_move(board, BLACK, depth=2), (3, 0))


if __name__ == "__main__":
    unittest.main()

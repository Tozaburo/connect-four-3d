import unittest

from connect_four_3d.ai import AIMove
from connect_four_3d.core import BLACK, WHITE, Board
from connect_four_3d.tui import GameState, acknowledge_ai_move, apply_ai_move


class TuiStateTest(unittest.TestCase):
    def test_ai_move_waits_for_enter_before_human_turn(self) -> None:
        state = GameState(
            board=Board(),
            human_piece=BLACK,
            ai_piece=WHITE,
            turn=WHITE,
        )

        apply_ai_move(state, AIMove(1, 2, "test"))

        self.assertTrue(state.awaiting_ai_ack)
        self.assertEqual(state.turn, WHITE)
        self.assertIsNotNone(state.last_ai_move)
        assert state.last_ai_move is not None
        self.assertEqual((state.last_ai_move.x, state.last_ai_move.y), (1, 2))
        self.assertIn("Press Enter", state.message)

        acknowledge_ai_move(state)

        self.assertFalse(state.awaiting_ai_ack)
        self.assertIsNone(state.last_ai_move)
        self.assertEqual(state.turn, BLACK)


if __name__ == "__main__":
    unittest.main()

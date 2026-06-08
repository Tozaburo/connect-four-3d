import unittest

from connect_four_3d.ai import CodexExecAI, build_codex_exec_args


class AIReasoningTest(unittest.TestCase):
    def test_codex_exec_ai_defaults_to_xhigh(self) -> None:
        ai = CodexExecAI()

        self.assertEqual(ai.last_reasoning_decision.effort, "xhigh")

    def test_codex_exec_args_include_reasoning_effort(self) -> None:
        args = build_codex_exec_args(
            "codex exec --model gpt-5.3-codex",
            "choose a move",
            "xhigh",
        )

        self.assertEqual(args.count("exec"), 1)
        self.assertIn("-c", args)
        self.assertIn("model_reasoning_effort=xhigh", args)
        self.assertEqual(args[-1], "choose a move")


if __name__ == "__main__":
    unittest.main()

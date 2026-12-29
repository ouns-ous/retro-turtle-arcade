"""Unit tests for command line parsing and configuration defaults."""

import unittest
from unittest.mock import patch
from retro_arcade.cli import parse_arguments


class TestCLI(unittest.TestCase):
    def test_default_arguments(self):
        with patch("sys.argv", ["retro-arcade"]):
            args = parse_arguments()
            self.assertEqual(args.game, "menu")
            self.assertEqual(args.mode, "1p")
            self.assertEqual(args.difficulty, "medium")
            self.assertEqual(args.theme, "neon")
            self.assertFalse(args.mute)
            self.assertFalse(args.leaderboard)

    def test_custom_game_and_flags(self):
        with patch("sys.argv", [
            "retro-arcade",
            "--game", "pong",
            "--mode", "2p",
            "--theme", "synthwave",
            "--mute",
        ]):
            args = parse_arguments()
            self.assertEqual(args.game, "pong")
            self.assertEqual(args.mode, "2p")
            self.assertEqual(args.theme, "synthwave")
            self.assertTrue(args.mute)

    def test_invaders_cli_and_headless_sim(self):
        with patch("sys.argv", [
            "retro-arcade",
            "--game", "invaders",
            "--headless-sim", "invaders",
            "--sim-steps", "50",
            "--mute",
        ]):
            args = parse_arguments()
            self.assertEqual(args.game, "invaders")
            self.assertEqual(args.headless_sim, "invaders")
            self.assertEqual(args.sim_steps, 50)
            self.assertTrue(args.mute)

    def test_memory_cli_and_headless_sim(self):
        with patch("sys.argv", [
            "retro-arcade",
            "--game", "memory",
            "--headless-sim", "memory",
            "--sim-steps", "80",
            "--mute",
        ]):
            args = parse_arguments()
            self.assertEqual(args.game, "memory")
            self.assertEqual(args.headless_sim, "memory")
            self.assertEqual(args.sim_steps, 80)
            self.assertTrue(args.mute)

    def test_tictactoe_cli_and_headless_sim(self):
        with patch("sys.argv", [
            "retro-arcade",
            "--game", "tictactoe",
            "--mode", "1p",
            "--difficulty", "impossible",
            "--headless-sim", "tictactoe",
            "--sim-steps", "120",
            "--mute",
        ]):
            args = parse_arguments()
            self.assertEqual(args.game, "tictactoe")
            self.assertEqual(args.mode, "1p")
            self.assertEqual(args.difficulty, "impossible")
            self.assertEqual(args.headless_sim, "tictactoe")
            self.assertEqual(args.sim_steps, 120)
            self.assertTrue(args.mute)


if __name__ == "__main__":
    unittest.main()

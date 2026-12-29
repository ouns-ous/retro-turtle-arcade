"""Unit tests for persistent scoreboard and high score records."""

import unittest
import os
import tempfile
from retro_arcade.scoreboard import ScoreManager


class TestScoreManager(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.score_file = os.path.join(self.tmp_dir.name, "test_scores.json")
        self.mgr = ScoreManager(self.score_file)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_initial_structure(self):
        self.assertEqual(self.mgr.data["pong"]["player_wins"], 0)
        self.assertEqual(self.mgr.data["snake"]["high_score"], 0)
        self.assertEqual(self.mgr.data["breakout"]["high_score"], 0)
        self.assertEqual(self.mgr.data["invaders"]["high_score"], 0)
        self.assertEqual(self.mgr.data["invaders"]["max_wave"], 1)
        self.assertEqual(self.mgr.data["memory"]["high_score"], 0)
        self.assertEqual(self.mgr.data["memory"]["best_stage"], 1)
        self.assertEqual(self.mgr.data["tictactoe"]["x_wins"], 0)
        self.assertEqual(self.mgr.data["tictactoe"]["ai_wins"], 0)

    def test_record_pong_result(self):
        self.mgr.record_pong_result("Player 1", 5, 3, 12)
        self.assertEqual(self.mgr.data["pong"]["player_wins"], 1)
        self.assertEqual(self.mgr.data["pong"]["high_rally"], 12)

        # Reload from disk
        reloaded = ScoreManager(self.score_file)
        self.assertEqual(reloaded.data["pong"]["player_wins"], 1)
        self.assertEqual(reloaded.data["pong"]["high_rally"], 12)

    def test_record_snake_score(self):
        is_high = self.mgr.record_snake_score("CyberAce", 150, 15)
        self.assertTrue(is_high)
        self.assertEqual(self.mgr.data["snake"]["high_score"], 150)
        self.assertEqual(self.mgr.data["snake"]["longest_length"], 15)

        # Lower score should not be new high
        is_high_lower = self.mgr.record_snake_score("CyberAce", 80, 8)
        self.assertFalse(is_high_lower)
        self.assertEqual(self.mgr.data["snake"]["high_score"], 150)

    def test_record_breakout_score(self):
        is_high = self.mgr.record_breakout_score("BrickMaster", 500, 25)
        self.assertTrue(is_high)
        self.assertEqual(self.mgr.data["breakout"]["high_score"], 500)
        self.assertEqual(self.mgr.data["breakout"]["max_bricks_cleared"], 25)

    def test_record_invaders_score(self):
        is_high = self.mgr.record_invaders_score("StarPilot", 850, 3, 42)
        self.assertTrue(is_high)
        self.assertEqual(self.mgr.data["invaders"]["high_score"], 850)
        self.assertEqual(self.mgr.data["invaders"]["max_wave"], 3)
        self.assertEqual(self.mgr.data["invaders"]["total_aliens_defeated"], 42)

        is_high_lower = self.mgr.record_invaders_score("StarPilot", 300, 2, 12)
        self.assertFalse(is_high_lower)
        self.assertEqual(self.mgr.data["invaders"]["high_score"], 850)
        self.assertEqual(self.mgr.data["invaders"]["total_aliens_defeated"], 54)

    def test_record_memory_score(self):
        is_high = self.mgr.record_memory_score("MindMaster", 2400, 3, 28, 6)
        self.assertTrue(is_high)
        self.assertEqual(self.mgr.data["memory"]["high_score"], 2400)
        self.assertEqual(self.mgr.data["memory"]["best_stage"], 3)
        self.assertEqual(self.mgr.data["memory"]["best_combo"], 6)
        self.assertEqual(self.mgr.data["memory"]["fewest_moves"], 28)

        is_high_lower = self.mgr.record_memory_score("MindMaster", 1100, 2, 34, 3)
        self.assertFalse(is_high_lower)
        self.assertEqual(self.mgr.data["memory"]["high_score"], 2400)
        self.assertEqual(self.mgr.data["memory"]["fewest_moves"], 28)

    def test_record_tictactoe_result(self):
        self.mgr.record_tictactoe_result("1p", "X", difficulty="hard", rounds_played=3)
        self.mgr.record_tictactoe_result("1p", "X", difficulty="impossible", rounds_played=4)
        self.assertEqual(self.mgr.data["tictactoe"]["x_wins"], 2)
        self.assertEqual(self.mgr.data["tictactoe"]["matches_won"], 2)
        self.assertEqual(self.mgr.data["tictactoe"]["best_streak"], 2)

        self.mgr.record_tictactoe_result("1p", "AI", difficulty="impossible", rounds_played=3)
        self.assertEqual(self.mgr.data["tictactoe"]["ai_wins"], 1)
        self.assertEqual(self.mgr.data["tictactoe"]["win_streak"], 0)
        self.assertEqual(self.mgr.data["tictactoe"]["best_streak"], 2)

    def test_format_leaderboard_text(self):
        self.mgr.record_snake_score("PlayerOne", 120, 10)
        self.mgr.record_invaders_score("AceDefender", 640, 2, 32)
        self.mgr.record_memory_score("MatrixWiz", 1850, 3, 30, 5)
        self.mgr.record_tictactoe_result("1p", "X", difficulty="hard", rounds_played=3)
        text = self.mgr.format_leaderboard_text()
        self.assertIn("RETRO TURTLE ARCADE - HALL OF FAME", text)
        self.assertIn("PlayerOne", text)
        self.assertIn("AceDefender", text)
        self.assertIn("MatrixWiz", text)
        self.assertIn("CYBER INVADERS TOP SCORES", text)
        self.assertIn("NEON MEMORY MATRIX TOP SCORES", text)
        self.assertIn("NEON TIC-TAC-TOE ARENA", text)


if __name__ == "__main__":
    unittest.main()

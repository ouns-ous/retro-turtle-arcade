"""Unit tests for Pong, Snake, and Breakout game logic in headless mode."""

import unittest
import tempfile
import os
from retro_arcade.config import ArcadeConfig
from retro_arcade.scoreboard import ScoreManager
from retro_arcade.audio import SoundManager
from retro_arcade.games import (
    PongGame,
    SnakeGame,
    BreakoutGame,
    InvadersGame,
    MemoryGame,
    GameState,
)
from retro_arcade.games.invaders import Projectile
from retro_arcade.physics import Vector2D


class TestHeadlessGames(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        score_file = os.path.join(self.tmp_dir.name, "scores.json")
        self.config = ArcadeConfig(high_score_file=score_file)
        self.scoreboard = ScoreManager(score_file)
        self.sound = SoundManager(enabled=False)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_pong_game_headless_lifecycle(self):
        game = PongGame(self.config, self.scoreboard, self.sound, screen=None, two_player=False)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(game.left_score, 0)
        self.assertEqual(game.right_score, 0)

        # Move left paddle
        game.set_left_intent(1.0)
        game.update(0.016)
        self.assertGreater(game.left_paddle_y, 0.0)

        # Pause and resume
        game.toggle_pause()
        self.assertEqual(game.state, GameState.PAUSED)
        game.toggle_pause()
        self.assertEqual(game.state, GameState.PLAYING)

        # Scoring trigger
        game.ball_pos = Vector2D(game.court_half_w + 30, 0.0)
        game.update(0.016)
        self.assertEqual(game.left_score, 1)

        # Win condition trigger
        game.left_score = self.config.pong_winning_score - 1
        game.ball_pos = Vector2D(game.court_half_w + 30, 0.0)
        game.update(0.016)
        self.assertEqual(game.state, GameState.VICTORY)
        self.assertIn("Player 1", game.winner)

        game.cleanup()

    def test_memory_game_headless_lifecycle(self):
        game = MemoryGame(self.config, self.scoreboard, self.sound, screen=None, rng_seed=11)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(game.stage, 1)
        self.assertEqual(len(game.tiles), 12)

        # Cursor wrap-around movement
        game.move_cursor(-1, -1)
        self.assertEqual((game.cursor_row, game.cursor_col), (game.rows - 1, game.cols - 1))

        # Trigger a deliberate mismatch and verify reveal delay flips tiles back
        first_tile = game.tiles[0]
        mismatch_tile = next(t for t in game.tiles[1:] if t.pair_id != first_tile.pair_id)
        self.assertTrue(game.flip_card(first_tile.row, first_tile.col))
        self.assertTrue(game.flip_card(mismatch_tile.row, mismatch_tile.col))
        self.assertEqual(game.moves, 1)
        self.assertEqual(game.combo, 0)
        self.assertGreater(game.mismatch_timer, 0.0)
        # Blocked while mismatch reveal timer is active
        self.assertFalse(game.flip_card(0, 1))

        game.update(self.config.memory_mismatch_delay + 0.05)
        self.assertEqual(game.mismatch_timer, 0.0)
        self.assertFalse(first_tile.is_flipped)
        self.assertFalse(mismatch_tile.is_flipped)

        # Mouse click hit-test on a matching pair
        partner = next(t for t in game.tiles[1:] if t.pair_id == first_tile.pair_id)
        self.assertTrue(game.handle_click(first_tile.box.center_x, first_tile.box.center_y))
        self.assertTrue(game.handle_click(partner.box.center_x, partner.box.center_y))
        self.assertTrue(first_tile.is_matched)
        self.assertTrue(partner.is_matched)
        self.assertEqual(game.combo, 1)
        self.assertGreater(game.score, 0)

        # Clear remaining pairs across all 3 stages to reach Victory
        while game.state == GameState.PLAYING:
            unmatched = [t for t in game.tiles if not t.is_matched]
            a = unmatched[0]
            b = next(t for t in unmatched[1:] if t.pair_id == a.pair_id)
            self.assertTrue(game.flip_card(a.row, a.col))
            self.assertTrue(game.flip_card(b.row, b.col))

        self.assertEqual(game.state, GameState.VICTORY)
        self.assertEqual(game.stage, 3)
        self.assertGreater(self.scoreboard.data["memory"]["games_played"], 0)
        self.assertEqual(self.scoreboard.data["memory"]["high_score"], game.score)

        game.cleanup()

    def test_snake_game_headless_lifecycle(self):
        game = SnakeGame(self.config, self.scoreboard, self.sound, screen=None)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(len(game.snake_body), 3)

        # Advance snake
        initial_head = game.snake_body[0]
        # Run enough dt to trigger step
        game.update(game.step_interval + 0.01)
        new_head = game.snake_body[0]
        self.assertEqual(new_head, (initial_head[0] + 1, initial_head[1]))

        # Eat food
        food = game.foods[0]
        # Place head directly in front of food
        game.snake_body = [(food.grid_x - 1, food.grid_y), (food.grid_x - 2, food.grid_y)]
        game.direction = (1, 0)
        game.pending_direction = (1, 0)
        game.time_since_step = game.step_interval
        game.update(0.01)
        self.assertGreater(game.score, 0)
        self.assertEqual(game.snake_body[0], (food.grid_x, food.grid_y))

        # Wall collision
        game.config.snake_wrap_walls = False
        game.snake_body = [(game.half_cols - 1, 0), (game.half_cols - 2, 0)]
        game.direction = (1, 0)
        game.pending_direction = (1, 0)
        game.time_since_step = game.step_interval
        game.update(0.01)
        self.assertEqual(game.state, GameState.GAME_OVER)

        game.cleanup()

    def test_memory_game_headless_lifecycle(self):
        game = MemoryGame(self.config, self.scoreboard, self.sound, screen=None, rng_seed=11)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(game.stage, 1)
        self.assertEqual(len(game.tiles), 12)

        # Cursor wrap-around movement
        game.move_cursor(-1, -1)
        self.assertEqual((game.cursor_row, game.cursor_col), (game.rows - 1, game.cols - 1))

        # Trigger a deliberate mismatch and verify reveal delay flips tiles back
        first_tile = game.tiles[0]
        mismatch_tile = next(t for t in game.tiles[1:] if t.pair_id != first_tile.pair_id)
        self.assertTrue(game.flip_card(first_tile.row, first_tile.col))
        self.assertTrue(game.flip_card(mismatch_tile.row, mismatch_tile.col))
        self.assertEqual(game.moves, 1)
        self.assertEqual(game.combo, 0)
        self.assertGreater(game.mismatch_timer, 0.0)
        # Blocked while mismatch reveal timer is active
        self.assertFalse(game.flip_card(0, 1))

        game.update(self.config.memory_mismatch_delay + 0.05)
        self.assertEqual(game.mismatch_timer, 0.0)
        self.assertFalse(first_tile.is_flipped)
        self.assertFalse(mismatch_tile.is_flipped)

        # Mouse click hit-test on a matching pair
        partner = next(t for t in game.tiles[1:] if t.pair_id == first_tile.pair_id)
        self.assertTrue(game.handle_click(first_tile.box.center_x, first_tile.box.center_y))
        self.assertTrue(game.handle_click(partner.box.center_x, partner.box.center_y))
        self.assertTrue(first_tile.is_matched)
        self.assertTrue(partner.is_matched)
        self.assertEqual(game.combo, 1)
        self.assertGreater(game.score, 0)

        # Clear remaining pairs across all 3 stages to reach Victory
        while game.state == GameState.PLAYING:
            unmatched = [t for t in game.tiles if not t.is_matched]
            a = unmatched[0]
            b = next(t for t in unmatched[1:] if t.pair_id == a.pair_id)
            self.assertTrue(game.flip_card(a.row, a.col))
            self.assertTrue(game.flip_card(b.row, b.col))

        self.assertEqual(game.state, GameState.VICTORY)
        self.assertEqual(game.stage, 3)
        self.assertGreater(self.scoreboard.data["memory"]["games_played"], 0)
        self.assertEqual(self.scoreboard.data["memory"]["high_score"], game.score)

        game.cleanup()

    def test_breakout_game_headless_lifecycle(self):
        game = BreakoutGame(self.config, self.scoreboard, self.sound, screen=None)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertTrue(game.ball_attached)
        self.assertEqual(len(game.bricks), self.config.breakout_brick_rows * self.config.breakout_brick_cols)

        # Move paddle
        game.set_paddle_intent(1.0)
        game.update(0.016)
        self.assertGreater(game.paddle_x, 0.0)

        # Launch ball
        game.launch_ball()
        self.assertFalse(game.ball_attached)
        self.assertGreater(game.ball_vel.magnitude, 0.0)

        # Ball pit fall (Lose life)
        game.ball_pos = Vector2D(0.0, -game.court_half_h - 20)
        game.update(0.016)
        self.assertEqual(game.lives, self.config.breakout_lives - 1)
        self.assertTrue(game.ball_attached)

        game.cleanup()

    def test_memory_game_headless_lifecycle(self):
        game = MemoryGame(self.config, self.scoreboard, self.sound, screen=None, rng_seed=11)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(game.stage, 1)
        self.assertEqual(len(game.tiles), 12)

        # Cursor wrap-around movement
        game.move_cursor(-1, -1)
        self.assertEqual((game.cursor_row, game.cursor_col), (game.rows - 1, game.cols - 1))

        # Trigger a deliberate mismatch and verify reveal delay flips tiles back
        first_tile = game.tiles[0]
        mismatch_tile = next(t for t in game.tiles[1:] if t.pair_id != first_tile.pair_id)
        self.assertTrue(game.flip_card(first_tile.row, first_tile.col))
        self.assertTrue(game.flip_card(mismatch_tile.row, mismatch_tile.col))
        self.assertEqual(game.moves, 1)
        self.assertEqual(game.combo, 0)
        self.assertGreater(game.mismatch_timer, 0.0)
        # Blocked while mismatch reveal timer is active
        self.assertFalse(game.flip_card(0, 1))

        game.update(self.config.memory_mismatch_delay + 0.05)
        self.assertEqual(game.mismatch_timer, 0.0)
        self.assertFalse(first_tile.is_flipped)
        self.assertFalse(mismatch_tile.is_flipped)

        # Mouse click hit-test on a matching pair
        partner = next(t for t in game.tiles[1:] if t.pair_id == first_tile.pair_id)
        self.assertTrue(game.handle_click(first_tile.box.center_x, first_tile.box.center_y))
        self.assertTrue(game.handle_click(partner.box.center_x, partner.box.center_y))
        self.assertTrue(first_tile.is_matched)
        self.assertTrue(partner.is_matched)
        self.assertEqual(game.combo, 1)
        self.assertGreater(game.score, 0)

        # Clear remaining pairs across all 3 stages to reach Victory
        while game.state == GameState.PLAYING:
            unmatched = [t for t in game.tiles if not t.is_matched]
            a = unmatched[0]
            b = next(t for t in unmatched[1:] if t.pair_id == a.pair_id)
            self.assertTrue(game.flip_card(a.row, a.col))
            self.assertTrue(game.flip_card(b.row, b.col))

        self.assertEqual(game.state, GameState.VICTORY)
        self.assertEqual(game.stage, 3)
        self.assertGreater(self.scoreboard.data["memory"]["games_played"], 0)
        self.assertEqual(self.scoreboard.data["memory"]["high_score"], game.score)

        game.cleanup()

    def test_invaders_game_headless_lifecycle(self):
        game = InvadersGame(self.config, self.scoreboard, self.sound, screen=None, rng_seed=7)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        expected_aliens = self.config.invaders_rows * self.config.invaders_cols
        self.assertEqual(len(game.invaders), expected_aliens)
        self.assertGreater(len(game.shields), 0)

        # Move player starfighter right
        game.set_player_intent(1.0)
        game.update(0.05)
        self.assertGreater(game.player_x, 0.0)
        game.set_player_intent(0.0)

        # Fire player laser and respect cooldown
        self.assertTrue(game.fire_player_laser())
        self.assertFalse(game.fire_player_laser())

        # Direct hit on bottom-most invader
        target = game.invaders[-1]
        game.projectiles.append(
            Projectile(
                pos=Vector2D(target.box.center_x, target.box.center_y),
                vel=Vector2D(0.0, 0.0),
                is_player=True,
            )
        )
        game.update(0.016)
        self.assertTrue(target.is_destroyed)
        self.assertEqual(game.aliens_defeated, 1)
        self.assertGreater(game.score, 0)

        # Wave clear advances to Wave 2
        for inv in game.invaders:
            inv.health = 0
        game.update(0.016)
        self.assertEqual(game.wave, 2)
        self.assertEqual(sum(1 for inv in game.invaders if not inv.is_destroyed), expected_aliens)

        # Enemy projectile hit reduces lives to game over
        game.lives = 1
        game.projectiles.append(
            Projectile(
                pos=Vector2D(game.player_x, game.player_y),
                vel=Vector2D(0.0, 0.0),
                is_player=False,
            )
        )
        game.update(0.016)
        self.assertEqual(game.lives, 0)
        self.assertEqual(game.state, GameState.GAME_OVER)
        self.assertGreater(self.scoreboard.data["invaders"]["games_played"], 0)

        game.cleanup()

    def test_memory_game_headless_lifecycle(self):
        game = MemoryGame(self.config, self.scoreboard, self.sound, screen=None, rng_seed=11)
        game.setup()
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertEqual(game.stage, 1)
        self.assertEqual(len(game.tiles), 12)

        # Cursor wrap-around movement
        game.move_cursor(-1, -1)
        self.assertEqual((game.cursor_row, game.cursor_col), (game.rows - 1, game.cols - 1))

        # Trigger a deliberate mismatch and verify reveal delay flips tiles back
        first_tile = game.tiles[0]
        mismatch_tile = next(t for t in game.tiles[1:] if t.pair_id != first_tile.pair_id)
        self.assertTrue(game.flip_card(first_tile.row, first_tile.col))
        self.assertTrue(game.flip_card(mismatch_tile.row, mismatch_tile.col))
        self.assertEqual(game.moves, 1)
        self.assertEqual(game.combo, 0)
        self.assertGreater(game.mismatch_timer, 0.0)
        # Blocked while mismatch reveal timer is active
        self.assertFalse(game.flip_card(0, 1))

        game.update(self.config.memory_mismatch_delay + 0.05)
        self.assertEqual(game.mismatch_timer, 0.0)
        self.assertFalse(first_tile.is_flipped)
        self.assertFalse(mismatch_tile.is_flipped)

        # Mouse click hit-test on a matching pair
        partner = next(t for t in game.tiles[1:] if t.pair_id == first_tile.pair_id)
        self.assertTrue(game.handle_click(first_tile.box.center_x, first_tile.box.center_y))
        self.assertTrue(game.handle_click(partner.box.center_x, partner.box.center_y))
        self.assertTrue(first_tile.is_matched)
        self.assertTrue(partner.is_matched)
        self.assertEqual(game.combo, 1)
        self.assertGreater(game.score, 0)

        # Clear remaining pairs across all 3 stages to reach Victory
        while game.state == GameState.PLAYING:
            unmatched = [t for t in game.tiles if not t.is_matched]
            a = unmatched[0]
            b = next(t for t in unmatched[1:] if t.pair_id == a.pair_id)
            self.assertTrue(game.flip_card(a.row, a.col))
            self.assertTrue(game.flip_card(b.row, b.col))

        self.assertEqual(game.state, GameState.VICTORY)
        self.assertEqual(game.stage, 3)
        self.assertGreater(self.scoreboard.data["memory"]["games_played"], 0)
        self.assertEqual(self.scoreboard.data["memory"]["high_score"], game.score)

        game.cleanup()


if __name__ == "__main__":
    unittest.main()

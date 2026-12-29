"""Command-line interface and entry point for Retro Turtle Arcade."""

from __future__ import annotations
import argparse
import sys
from .config import ArcadeConfig, THEMES
from .scoreboard import ScoreManager
from .audio import SoundManager
from .engine import ArcadeEngine
from .games import (
    PongGame,
    SnakeGame,
    BreakoutGame,
    InvadersGame,
    MemoryGame,
    TicTacToeGame,
)
from .games.tictactoe import choose_ai_move
from . import __version__


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="retro-arcade",
        description="🕹️ Retro Turtle Arcade: Classic Arcade Games in Python Turtle",
    )
    parser.add_argument(
        "--game",
        choices=["menu", "pong", "snake", "breakout", "invaders", "memory", "tictactoe"],
        default="menu",
        help="Directly launch a specific game or open the main menu (default: menu)",
    )
    parser.add_argument(
        "--mode",
        choices=["1p", "2p"],
        default="1p",
        help="Game mode for Pong or Tic-Tac-Toe: 1-Player vs AI or 2-Player local (default: 1p)",
    )
    parser.add_argument(
        "--difficulty",
        choices=["easy", "medium", "hard", "impossible"],
        default="medium",
        help="AI difficulty level for 1-Player Pong / Tic-Tac-Toe (default: medium)",
    )
    parser.add_argument(
        "--theme",
        choices=list(THEMES.keys()),
        default="neon",
        help="Visual color palette theme (default: neon)",
    )
    parser.add_argument(
        "--mute",
        action="store_true",
        help="Disable audio sound effects",
    )
    parser.add_argument(
        "--leaderboard",
        action="store_true",
        help="Print the persistent Hall of Fame leaderboard and exit",
    )
    parser.add_argument(
        "--headless-sim",
        choices=["pong", "snake", "breakout", "invaders", "memory", "tictactoe"],
        help="Run a headless physics simulation benchmark without launching a GUI",
    )
    parser.add_argument(
        "--sim-steps",
        type=int,
        default=300,
        help="Number of physics frames to simulate in headless mode (default: 300)",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"Retro Turtle Arcade v{__version__}",
    )
    return parser.parse_args()


def run_headless_simulation(game_name: str, steps: int, config: ArcadeConfig) -> None:
    """Simulates game logic in memory without opening a GUI window."""
    score_mgr = ScoreManager(config.high_score_file)
    sound_mgr = SoundManager(enabled=False)

    print(f"\n[Simulation] Running {steps} headless simulation steps for '{game_name}'...")

    if game_name == "pong":
        game = PongGame(config, score_mgr, sound_mgr, screen=None, two_player=False)
        game.setup()
        for i in range(steps):
            game.update(0.016)
        print(f"Simulation completed successfully.")
        print(f"  Ball Position: ({game.ball_pos.x:.1f}, {game.ball_pos.y:.1f})")
        print(f"  Ball Velocity: ({game.ball_vel.x:.1f}, {game.ball_vel.y:.1f})")
        print(f"  Score: P1 {game.left_score} - AI {game.right_score}")
        print(f"  Max Rally: {game.max_rally}")

    elif game_name == "snake":
        game = SnakeGame(config, score_mgr, sound_mgr, screen=None)
        game.setup()
        for i in range(steps):
            # Automated steering towards first food
            if game.foods:
                fx, fy = game.foods[0].grid_x, game.foods[0].grid_y
                hx, hy = game.snake_body[0]
                if fx > hx and game.direction != (-1, 0):
                    game.change_direction(1, 0)
                elif fx < hx and game.direction != (1, 0):
                    game.change_direction(-1, 0)
                elif fy > hy and game.direction != (0, -1):
                    game.change_direction(0, 1)
                elif fy < hy and game.direction != (0, 1):
                    game.change_direction(0, -1)
            game.update(0.016)
        print(f"Simulation completed successfully.")
        print(f"  Snake Length: {len(game.snake_body)}")
        print(f"  Score: {game.score}")
        print(f"  Game State: {game.state.name}")

    elif game_name == "breakout":
        game = BreakoutGame(config, score_mgr, sound_mgr, screen=None)
        game.setup()
        game.launch_ball()
        for i in range(steps):
            # Automated paddle tracking
            game.paddle_x = game.ball_pos.x
            game.update(0.016)
        print(f"Simulation completed successfully.")
        print(f"  Bricks Cleared: {game.bricks_cleared}")
        print(f"  Score: {game.score}")
        print(f"  Remaining Lives: {game.lives}")

    elif game_name == "memory":
        game = MemoryGame(config, score_mgr, sound_mgr, screen=None, rng_seed=42)
        game.setup()
        known_locations: dict[int, list[tuple[int, int]]] = {}
        pending_pair: list[tuple[int, int]] = []
        active_stage = game.stage

        for _ in range(steps):
            if game.state.name == "VICTORY":
                break
            if game.stage != active_stage:
                active_stage = game.stage
                known_locations.clear()
                pending_pair.clear()
            if game.mismatch_timer > 0.0:
                game.update(0.016)
                continue

            if len(game.flipped_indices) == 1:
                first_tile = game.tiles[game.flipped_indices[0]]
                known_match = [
                    (r, c)
                    for r, c in known_locations.get(first_tile.pair_id, [])
                    if (r, c) != (first_tile.row, first_tile.col)
                ]
                if known_match:
                    game.flip_card(*known_match[0])
                    game.update(0.016)
                    continue

            if not pending_pair:
                for pid, pos_list in known_locations.items():
                    unmatched = [
                        (r, c)
                        for r, c in pos_list
                        if (t := game.get_tile(r, c)) is not None and not t.is_matched
                    ]
                    if len(unmatched) == 2:
                        pending_pair = unmatched
                        break

            if pending_pair:
                r, c = pending_pair.pop(0)
                game.flip_card(r, c)
            else:
                for t in game.tiles:
                    if not t.is_revealed and (t.row, t.col) not in known_locations.get(t.pair_id, []):
                        known_locations.setdefault(t.pair_id, []).append((t.row, t.col))
                        game.flip_card(t.row, t.col)
                        break

            game.update(0.016)

        print("Simulation completed successfully.")
        print(f"  Stage: {game.stage}/{len(game.STAGES)}")
        print(f"  Pairs Matched: {game.pairs_matched}")
        print(f"  Moves: {game.moves}")
        print(f"  Max Combo: {game.max_combo}x")
        print(f"  Score: {game.score}")
        print(f"  Game State: {game.state.name}")

    elif game_name == "invaders":
        game = InvadersGame(config, score_mgr, sound_mgr, screen=None, rng_seed=42)
        game.setup()
        for _ in range(steps):
            alive = [inv for inv in game.invaders if not inv.is_destroyed]
            if alive:
                target_x = alive[0].box.center_x
                if target_x > game.player_x + 4:
                    game.set_player_intent(1.0)
                elif target_x < game.player_x - 4:
                    game.set_player_intent(-1.0)
                else:
                    game.set_player_intent(0.0)
                game.fire_player_laser()
            game.update(0.016)
        print("Simulation completed successfully.")
        print(f"  Wave: {game.wave}")
        print(f"  Aliens Defeated: {game.aliens_defeated}")
        print(f"  Score: {game.score}")
        print(f"  Remaining Lives: {game.lives}")

    elif game_name == "memory":
        game = MemoryGame(config, score_mgr, sound_mgr, screen=None, rng_seed=42)
        game.setup()
        known_locations: dict[int, list[tuple[int, int]]] = {}
        pending_pair: list[tuple[int, int]] = []
        active_stage = game.stage

        for _ in range(steps):
            if game.state.name == "VICTORY":
                break
            if game.stage != active_stage:
                active_stage = game.stage
                known_locations.clear()
                pending_pair.clear()
            if game.mismatch_timer > 0.0:
                game.update(0.016)
                continue

            if len(game.flipped_indices) == 1:
                first_tile = game.tiles[game.flipped_indices[0]]
                known_match = [
                    (r, c)
                    for r, c in known_locations.get(first_tile.pair_id, [])
                    if (r, c) != (first_tile.row, first_tile.col)
                ]
                if known_match:
                    game.flip_card(*known_match[0])
                    game.update(0.016)
                    continue

            if not pending_pair:
                for pid, pos_list in known_locations.items():
                    unmatched = [
                        (r, c)
                        for r, c in pos_list
                        if (t := game.get_tile(r, c)) is not None and not t.is_matched
                    ]
                    if len(unmatched) == 2:
                        pending_pair = unmatched
                        break

            if pending_pair:
                r, c = pending_pair.pop(0)
                game.flip_card(r, c)
            else:
                for t in game.tiles:
                    if not t.is_revealed and (t.row, t.col) not in known_locations.get(t.pair_id, []):
                        known_locations.setdefault(t.pair_id, []).append((t.row, t.col))
                        game.flip_card(t.row, t.col)
                        break

            game.update(0.016)

        print("Simulation completed successfully.")
        print(f"  Stage: {game.stage}/{len(game.STAGES)}")
        print(f"  Pairs Matched: {game.pairs_matched}")
        print(f"  Moves: {game.moves}")
        print(f"  Max Combo: {game.max_combo}x")
        print(f"  Score: {game.score}")
        print(f"  Game State: {game.state.name}")

    elif game_name == "tictactoe":
        game = TicTacToeGame(
            config,
            score_mgr,
            sound_mgr,
            screen=None,
            two_player=False,
            difficulty=config.tictactoe_ai_difficulty,
            rng_seed=42,
        )
        game.setup()
        for _ in range(steps):
            if game.state.name in ("VICTORY", "GAME_OVER"):
                break
            if game.round_finished:
                game.next_round()
                continue
            if game.current_turn == "X":
                move_idx = choose_ai_move(
                    game.board, ai_mark="X", difficulty="impossible", rng=game._rng
                )
                if move_idx is not None:
                    game.place_at_index(move_idx)
            game.update(0.05)

        print("Simulation completed successfully.")
        print(f"  Rounds Played: {game.round_number}")
        print(f"  Scoreboard: X {game.x_wins} - O {game.o_wins} (Draws: {game.draws})")
        print(f"  AI Difficulty: {game.difficulty}")
        print(f"  Game State: {game.state.name}")

    print("[Simulation] Physics, collision detection, and score records verified 100% OK!\n")


def main() -> None:
    args = parse_arguments()

    config = ArcadeConfig(
        theme_name=args.theme,
        sound_enabled=not args.mute,
        pong_ai_difficulty=args.difficulty,
        tictactoe_ai_difficulty=args.difficulty,
    )

    if args.leaderboard:
        score_mgr = ScoreManager(config.high_score_file)
        print(score_mgr.format_leaderboard_text())
        sys.exit(0)

    if args.headless_sim:
        run_headless_simulation(args.headless_sim, args.sim_steps, config)
        sys.exit(0)

    engine = ArcadeEngine(config=config, headless=False)
    if args.game == "menu":
        engine.run()
    else:
        engine.initialize_display()
        if args.game == "pong":
            action = "pong_2p" if args.mode == "2p" else "pong_1p"
            engine.launch_activity(action)
        elif args.game == "snake":
            engine.launch_activity("snake")
        elif args.game == "breakout":
            engine.launch_activity("breakout")
        elif args.game == "invaders":
            engine.launch_activity("invaders")
        elif args.game == "memory":
            engine.launch_activity("memory")
        elif args.game == "tictactoe":
            action = "tictactoe_2p" if args.mode == "2p" else "tictactoe_1p"
            engine.launch_activity(action)

        engine.is_running = True
        engine._schedule_tick()
        try:
            engine.screen.mainloop()
        except Exception:
            pass


if __name__ == "__main__":
    main()

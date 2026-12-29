"""Neon Tic-Tac-Toe Arena: Interactive 3x3 board with Minimax AI and 2P mode."""

from __future__ import annotations
import math
import random
from typing import Optional, List, Any, Tuple
from .base import BaseGame, GameState
from ..config import ArcadeConfig
from ..scoreboard import ScoreManager
from ..audio import SoundManager
from ..physics import AABB, Vector2D


WIN_LINES: Tuple[Tuple[int, int, int], ...] = (
    (0, 1, 2),  # Top row
    (3, 4, 5),  # Middle row
    (6, 7, 8),  # Bottom row
    (0, 3, 6),  # Left col
    (1, 4, 7),  # Middle col
    (2, 5, 8),  # Right col
    (0, 4, 8),  # Main diagonal
    (2, 4, 6),  # Anti-diagonal
)

DIFFICULTIES: Tuple[str, ...] = ("easy", "medium", "hard", "impossible")


def check_board_winner(board: List[str]) -> Tuple[Optional[str], Optional[Tuple[int, int, int]]]:
    """Return (winner_mark, winning_line) if a 3-in-a-row exists, else (None, None)."""
    for line in WIN_LINES:
        a, b, c = line
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], line
    return None, None


def is_board_full(board: List[str]) -> bool:
    """Return True when all 9 board cells are occupied."""
    return all(cell != "" for cell in board)


def _minimax(
    board: List[str],
    depth: int,
    is_maximizing: bool,
    ai_mark: str,
    human_mark: str,
    alpha: int,
    beta: int,
) -> int:
    winner, _ = check_board_winner(board)
    if winner == ai_mark:
        return 10 - depth
    if winner == human_mark:
        return depth - 10
    if is_board_full(board):
        return 0

    if is_maximizing:
        best = -100
        for idx in range(9):
            if board[idx] == "":
                board[idx] = ai_mark
                score = _minimax(board, depth + 1, False, ai_mark, human_mark, alpha, beta)
                board[idx] = ""
                if score > best:
                    best = score
                if best > alpha:
                    alpha = best
                if beta <= alpha:
                    break
        return best

    best = 100
    for idx in range(9):
        if board[idx] == "":
            board[idx] = human_mark
            score = _minimax(board, depth + 1, True, ai_mark, human_mark, alpha, beta)
            board[idx] = ""
            if score < best:
                best = score
            if best < beta:
                beta = best
            if beta <= alpha:
                break
    return best


def choose_ai_move(
    board: List[str],
    ai_mark: str,
    difficulty: str = "impossible",
    rng: Optional[random.Random] = None,
) -> Optional[int]:
    """Select an AI cell index (0-8) for the given difficulty tier."""
    empty_cells = [idx for idx, cell in enumerate(board) if cell == ""]
    if not empty_cells:
        return None

    rng = rng or random
    diff = difficulty.lower()
    human_mark = "X" if ai_mark == "O" else "O"

    if diff == "easy":
        return rng.choice(empty_cells)

    # Check immediate winning or blocking move for medium/hard tactical play
    def _find_tactical_move(mark: str) -> Optional[int]:
        for idx in empty_cells:
            board[idx] = mark
            win, _ = check_board_winner(board)
            board[idx] = ""
            if win == mark:
                return idx
        return None

    if diff == "medium":
        win_idx = _find_tactical_move(ai_mark)
        if win_idx is not None:
            return win_idx
        block_idx = _find_tactical_move(human_mark)
        if block_idx is not None and rng.random() < 0.70:
            return block_idx
        if 4 in empty_cells and rng.random() < 0.60:
            return 4
        return rng.choice(empty_cells)

    if diff == "hard" and rng.random() < 0.20:
        win_idx = _find_tactical_move(ai_mark)
        if win_idx is not None:
            return win_idx
        block_idx = _find_tactical_move(human_mark)
        if block_idx is not None:
            return block_idx
        return rng.choice(empty_cells)

    # Impossible (or 80% of Hard): optimal alpha-beta Minimax
    if len(empty_cells) == 9:
        return 4  # Optimal opening center saves full-tree search

    best_score = -100
    best_moves: List[int] = []
    work = list(board)
    for idx in empty_cells:
        work[idx] = ai_mark
        score = _minimax(work, 0, False, ai_mark, human_mark, -100, 100)
        work[idx] = ""
        if score > best_score:
            best_score = score
            best_moves = [idx]
        elif score == best_score:
            best_moves.append(idx)

    return rng.choice(best_moves)


class TicTacToeGame(BaseGame):
    """Interactive 3x3 Neon Tic-Tac-Toe Arena supporting 1P vs Minimax AI and 2P local."""

    def __init__(
        self,
        config: ArcadeConfig,
        scoreboard: ScoreManager,
        sound: SoundManager,
        screen: Optional[Any] = None,
        two_player: bool = False,
        difficulty: Optional[str] = None,
        rng_seed: Optional[int] = None,
    ):
        super().__init__(config, scoreboard, sound, screen)
        self.two_player = two_player
        self.difficulty = (difficulty or config.tictactoe_ai_difficulty).lower()
        if self.difficulty not in DIFFICULTIES:
            self.difficulty = "hard"

        self._rng_seed = rng_seed
        self._rng = random.Random(rng_seed)

        self.court_half_w = (config.window_width - 80) / 2
        self.court_half_h = (config.window_height - 100) / 2
        self.cell_size = 112.0
        self.board_offset_y = -10.0

        self.board: List[str] = [""] * 9
        self.cell_boxes: List[AABB] = self._build_cell_boxes()
        self.cursor_row = 1
        self.cursor_col = 1

        self.current_turn = "X"
        self.starting_mark = "X"
        self.round_number = 1
        self.x_wins = 0
        self.o_wins = 0
        self.draws = 0

        self.round_finished = False
        self.round_winner: Optional[str] = None
        self.winning_line: Optional[Tuple[int, int, int]] = None
        self.match_winner: Optional[str] = None
        self.ai_think_timer = 0.0
        self._needs_render = True

        self.t_border = None
        self.t_board = None
        self.t_hud = None

    def _build_cell_boxes(self) -> List[AABB]:
        boxes: List[AABB] = []
        half = self.cell_size / 2
        for row in range(3):
            cy = self.board_offset_y + (1 - row) * self.cell_size
            for col in range(3):
                cx = (col - 1) * self.cell_size
                boxes.append(AABB(cx, cy, half, half))
        return boxes

    def setup(self) -> None:
        self.reset()
        if not self.is_headless:
            import turtle

            self.t_border = self._create_turtle(turtle)
            self._draw_border()
            self.t_board = self._create_turtle(turtle)
            self.t_hud = self._create_turtle(turtle)

            self.bind_keys()
            self._needs_render = True
            self.render()

    def _create_turtle(self, turtle_mod: Any) -> Any:
        t = turtle_mod.RawTurtle(self.screen)
        t.speed(0)
        t.penup()
        t.hideturtle()
        return t

    def _draw_border(self) -> None:
        if self.is_headless or not self.t_border:
            return
        theme = self.config.theme
        self.t_border.clear()
        self.t_border.penup()
        self.t_border.color(theme.border_color)
        self.t_border.width(3)

        x0, y0 = -self.court_half_w, -self.court_half_h
        x1, y1 = self.court_half_w, self.court_half_h
        self.t_border.goto(x0, y0)
        self.t_border.pendown()
        for x, y in [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]:
            self.t_border.goto(x, y)
        self.t_border.penup()

    def bind_keys(self) -> None:
        if self.is_headless or not self.screen:
            return
        self.screen.listen()
        self.screen.onkeypress(lambda: self.move_cursor(-1, 0), "Up")
        self.screen.onkeypress(lambda: self.move_cursor(-1, 0), "w")
        self.screen.onkeypress(lambda: self.move_cursor(-1, 0), "W")

        self.screen.onkeypress(lambda: self.move_cursor(1, 0), "Down")
        self.screen.onkeypress(lambda: self.move_cursor(1, 0), "s")
        self.screen.onkeypress(lambda: self.move_cursor(1, 0), "S")

        self.screen.onkeypress(lambda: self.move_cursor(0, -1), "Left")
        self.screen.onkeypress(lambda: self.move_cursor(0, -1), "a")
        self.screen.onkeypress(lambda: self.move_cursor(0, -1), "A")

        self.screen.onkeypress(lambda: self.move_cursor(0, 1), "Right")
        self.screen.onkeypress(lambda: self.move_cursor(0, 1), "d")
        self.screen.onkeypress(lambda: self.move_cursor(0, 1), "D")

        self.screen.onkeypress(self._activate_primary_key, "space")
        self.screen.onkeypress(self._activate_primary_key, "Return")
        self.screen.onkeypress(self.next_round, "n")
        self.screen.onkeypress(self.next_round, "N")
        self.screen.onkeypress(self.toggle_mode, "m")
        self.screen.onkeypress(self.toggle_mode, "M")
        self.screen.onkeypress(self.cycle_difficulty, "c")
        self.screen.onkeypress(self.cycle_difficulty, "C")
        self.screen.onkeypress(self.toggle_pause, "p")
        self.screen.onkeypress(self.toggle_pause, "P")
        self.screen.onkeypress(self.reset, "r")
        self.screen.onkeypress(self.reset, "R")

        for key_idx in range(1, 10):
            self.screen.onkeypress(lambda idx=key_idx - 1: self.place_at_index(idx), str(key_idx))

        self.screen.onclick(self.handle_click)

    def _activate_primary_key(self) -> None:
        if self.round_finished and self.state == GameState.PLAYING:
            self.next_round()
        else:
            self.place_selected()

    def reset(self) -> None:
        """Reset the entire Tic-Tac-Toe match series back to Round 1."""
        if self._rng_seed is not None:
            self._rng = random.Random(self._rng_seed)
        self.x_wins = 0
        self.o_wins = 0
        self.draws = 0
        self.round_number = 1
        self.starting_mark = "X"
        self.match_winner = None
        self._start_round()
        self.state = GameState.PLAYING
        self._needs_render = True

    def _start_round(self) -> None:
        self.board = [""] * 9
        self.cursor_row = 1
        self.cursor_col = 1
        self.current_turn = self.starting_mark
        self.round_finished = False
        self.round_winner = None
        self.winning_line = None
        self.ai_think_timer = (
            self.config.tictactoe_ai_delay
            if (not self.two_player and self.current_turn == "O")
            else 0.0
        )
        self._needs_render = True

    def next_round(self) -> bool:
        """Advance to the next round if the current round ended and the match continues."""
        if self.state != GameState.PLAYING or not self.round_finished:
            return False
        self.round_number += 1
        self.starting_mark = "O" if self.starting_mark == "X" else "X"
        self._start_round()
        self.sound.play("menu_select")
        return True

    def toggle_mode(self) -> None:
        """Switch between 1P vs AI and 2P Local mode and restart the match."""
        self.two_player = not self.two_player
        self.sound.play("menu_select")
        self.reset()

    def cycle_difficulty(self) -> None:
        """Cycle Minimax AI difficulty tier in 1P mode and restart the match."""
        if self.two_player:
            return
        idx = DIFFICULTIES.index(self.difficulty)
        self.difficulty = DIFFICULTIES[(idx + 1) % len(DIFFICULTIES)]
        self.sound.play("menu_select")
        self.reset()

    def move_cursor(self, drow: int, dcol: int) -> None:
        """Move keyboard selection cursor across the 3x3 grid with wrap-around."""
        if self.state != GameState.PLAYING or self.round_finished:
            return
        self.cursor_row = (self.cursor_row + drow) % 3
        self.cursor_col = (self.cursor_col + dcol) % 3
        self.sound.play("menu_select")
        self._needs_render = True

    def place_selected(self) -> bool:
        """Place the current player's mark at the keyboard cursor cell."""
        return self.place_mark(self.cursor_row, self.cursor_col)

    def place_at_index(self, idx: int) -> bool:
        """Place mark directly by linear cell index (0-8)."""
        if not (0 <= idx < 9):
            return False
        row, col = divmod(idx, 3)
        self.cursor_row = row
        self.cursor_col = col
        return self.place_mark(row, col)

    def handle_click(self, x: float, y: float) -> bool:
        """Handle mouse click on a board cell (or advance round if round ended)."""
        if self.state != GameState.PLAYING:
            return False
        if self.round_finished:
            return self.next_round()
        if not self.two_player and self.current_turn == "O":
            return False
        for idx, box in enumerate(self.cell_boxes):
            if box.contains_point(Vector2D(x, y)):
                return self.place_at_index(idx)
        return False

    def place_mark(self, row: int, col: int, _is_ai: bool = False) -> bool:
        """Attempt to place the active mark at (row, col) and resolve round outcomes."""
        if self.state != GameState.PLAYING or self.round_finished:
            return False
        if not self.two_player and self.current_turn == "O" and not _is_ai:
            return False
        if not (0 <= row < 3 and 0 <= col < 3):
            return False

        idx = row * 3 + col
        if self.board[idx] != "":
            return False

        self.board[idx] = self.current_turn
        self.sound.play("flip" if self.current_turn == "X" else "hit")
        self._needs_render = True

        winner, line = check_board_winner(self.board)
        if winner is not None:
            self._finish_round(winner, line)
            return True

        if is_board_full(self.board):
            self._finish_round("DRAW", None)
            return True

        self.current_turn = "O" if self.current_turn == "X" else "X"
        if not self.two_player and self.current_turn == "O":
            self.ai_think_timer = self.config.tictactoe_ai_delay
        return True

    def _finish_round(self, outcome: str, line: Optional[Tuple[int, int, int]]) -> None:
        self.round_finished = True
        self.round_winner = outcome
        self.winning_line = line
        self.ai_think_timer = 0.0

        if outcome == "X":
            self.x_wins += 1
        elif outcome == "O":
            self.o_wins += 1
        else:
            self.draws += 1

        target_wins = max(1, self.config.tictactoe_match_wins)
        mode_label = "2p" if self.two_player else "1p"

        if self.x_wins >= target_wins:
            self.match_winner = "X"
            self.state = GameState.VICTORY
            self.sound.play("score")
            self.scoreboard.record_tictactoe_result(
                mode=mode_label,
                winner="X",
                difficulty=self.difficulty,
                rounds_played=self.round_number,
            )
        elif self.o_wins >= target_wins:
            self.match_winner = "O"
            self.state = GameState.VICTORY if self.two_player else GameState.GAME_OVER
            self.sound.play("score" if self.two_player else "game_over")
            self.scoreboard.record_tictactoe_result(
                mode=mode_label,
                winner="O" if self.two_player else "AI",
                difficulty=self.difficulty,
                rounds_played=self.round_number,
            )
        else:
            self.sound.play("match" if outcome != "DRAW" else "mismatch")
            self.scoreboard.record_tictactoe_result(
                mode=mode_label,
                winner=outcome if (outcome != "O" or self.two_player) else "AI",
                difficulty=self.difficulty,
                rounds_played=1,
                match_complete=False,
            )

        self._needs_render = True

    def update(self, dt: float) -> None:
        """Advance AI turn timer when waiting for the AI opponent."""
        if self.state != GameState.PLAYING or self.round_finished:
            return
        if not self.two_player and self.current_turn == "O":
            self.ai_think_timer -= dt
            if self.ai_think_timer <= 0.0:
                move_idx = choose_ai_move(
                    self.board,
                    ai_mark="O",
                    difficulty=self.difficulty,
                    rng=self._rng,
                )
                if move_idx is not None:
                    r, c = divmod(move_idx, 3)
                    self.place_mark(r, c, _is_ai=True)

    def render(self) -> None:
        if self.is_headless or not self.t_board or not self.t_hud or not self.screen:
            return
        if not self._needs_render:
            return
        self._needs_render = False

        theme = self.config.theme
        self.t_board.clear()
        self.t_hud.clear()

        # Draw 3x3 neon grid lines
        grid_half = self.cell_size * 1.5
        offset_line = self.cell_size * 0.5
        self.t_board.color(theme.border_color)
        self.t_board.width(4)

        for x in (-offset_line, offset_line):
            self.t_board.penup()
            self.t_board.goto(x, self.board_offset_y - grid_half)
            self.t_board.pendown()
            self.t_board.goto(x, self.board_offset_y + grid_half)

        for y_rel in (-offset_line, offset_line):
            y = self.board_offset_y + y_rel
            self.t_board.penup()
            self.t_board.goto(-grid_half, y)
            self.t_board.pendown()
            self.t_board.goto(grid_half, y)
        self.t_board.penup()

        # Draw cell marks and cursor
        for idx, box in enumerate(self.cell_boxes):
            row, col = divmod(idx, 3)
            mark = self.board[idx]
            cx, cy = box.center_x, box.center_y

            if mark == "X":
                self._draw_x(cx, cy, theme.primary)
            elif mark == "O":
                self._draw_o(cx, cy, theme.secondary)
            else:
                # Subtle cell index hint (1-9)
                self.t_board.goto(cx + box.half_width - 14, cy - box.half_height + 6)
                self.t_board.color(theme.border_color)
                self.t_board.write(str(idx + 1), align="center", font=("Courier", 9, "normal"))

            if (
                self.state == GameState.PLAYING
                and not self.round_finished
                and row == self.cursor_row
                and col == self.cursor_col
            ):
                self._draw_cursor(box, theme.accent)

        # Winning strike-through laser line
        if self.winning_line is not None:
            start_box = self.cell_boxes[self.winning_line[0]]
            end_box = self.cell_boxes[self.winning_line[2]]
            self.t_board.penup()
            self.t_board.color(theme.accent)
            self.t_board.width(6)
            self.t_board.goto(start_box.center_x, start_box.center_y)
            self.t_board.pendown()
            self.t_board.goto(end_box.center_x, end_box.center_y)
            self.t_board.penup()

        # HUD header
        mode_tag = "2P LOCAL" if self.two_player else f"1P VS AI ({self.difficulty.upper()})"
        o_label = "P2 (O)" if self.two_player else "AI (O)"
        self.t_hud.color(theme.text_color)
        self.t_hud.goto(0, self.court_half_h + 15)
        self.t_hud.write(
            f"Round {self.round_number} (First to {self.config.tictactoe_match_wins})  |  "
            f"X: {self.x_wins}  -  {o_label}: {self.o_wins}  -  Draws: {self.draws}  |  {mode_tag}",
            align="center",
            font=("Courier", 11, "bold"),
        )

        # Turn / Status banner
        self.t_hud.goto(0, self.court_half_h - 24)
        if self.state == GameState.PLAYING and not self.round_finished:
            turn_text = (
                "AI THINKING..."
                if (not self.two_player and self.current_turn == "O")
                else f"TURN: PLAYER {self.current_turn}"
            )
            self.t_hud.color(theme.primary if self.current_turn == "X" else theme.secondary)
            self.t_hud.write(turn_text, align="center", font=("Courier", 13, "bold"))
        elif self.round_finished and self.state == GameState.PLAYING:
            if self.round_winner == "DRAW":
                msg = "ROUND DRAW! Press [SPACE / N / Click] for Next Round"
            elif self.round_winner == "O" and not self.two_player:
                msg = "AI WINS ROUND! Press [SPACE / N / Click] for Next Round"
            else:
                msg = f"PLAYER {self.round_winner} WINS ROUND! Press [SPACE / N / Click] for Next Round"
            self.t_hud.color(theme.accent)
            self.t_hud.write(msg, align="center", font=("Courier", 12, "bold"))

        # Controls footer
        self.t_hud.goto(0, -self.court_half_h - 24)
        self.t_hud.color(theme.secondary)
        self.t_hud.write(
            "[Arrows/1-9/Click] Mark  [M] Mode  [C] AI Tier  [R] Reset  [ESC] Menu",
            align="center",
            font=("Courier", 10, "normal"),
        )

        if self.state == GameState.PAUSED:
            self.t_hud.goto(0, 0)
            self.t_hud.color(theme.warning_color)
            self.t_hud.write(
                "PAUSED\nPress [P] to Resume",
                align="center",
                font=("Courier", 22, "bold"),
            )
        elif self.state in (GameState.VICTORY, GameState.GAME_OVER):
            self.t_hud.goto(0, -self.court_half_h + 18)
            if self.state == GameState.VICTORY:
                winner_label = f"PLAYER {self.match_winner} WINS THE MATCH!"
                self.t_hud.color(theme.accent)
            else:
                winner_label = "AI WINS THE MATCH!"
                self.t_hud.color(theme.warning_color)
            self.t_hud.write(
                f"{winner_label}  Press [R] to Rematch or [ESC] for Menu",
                align="center",
                font=("Courier", 13, "bold"),
            )

        self.screen.update()

    def _draw_x(self, cx: float, cy: float, color: str) -> None:
        r = self.cell_size * 0.28
        self.t_board.color(color)
        self.t_board.width(5)
        for dx, dy in ((r, r), (-r, r)):
            self.t_board.penup()
            self.t_board.goto(cx - dx, cy - dy)
            self.t_board.pendown()
            self.t_board.goto(cx + dx, cy + dy)
        self.t_board.penup()

    def _draw_o(self, cx: float, cy: float, color: str) -> None:
        r = self.cell_size * 0.29
        self.t_board.color(color)
        self.t_board.width(5)
        self.t_board.penup()
        self.t_board.goto(cx + r, cy)
        self.t_board.pendown()
        steps = 28
        for step in range(1, steps + 1):
            angle = (2 * math.pi * step) / steps
            self.t_board.goto(cx + r * math.cos(angle), cy + r * math.sin(angle))
        self.t_board.penup()

    def _draw_cursor(self, box: AABB, color: str) -> None:
        pad = box.half_width - 8
        self.t_board.color(color)
        self.t_board.width(2)
        self.t_board.penup()
        self.t_board.goto(box.center_x - pad, box.center_y - pad)
        self.t_board.pendown()
        for x, y in (
            (box.center_x + pad, box.center_y - pad),
            (box.center_x + pad, box.center_y + pad),
            (box.center_x - pad, box.center_y + pad),
            (box.center_x - pad, box.center_y - pad),
        ):
            self.t_board.goto(x, y)
        self.t_board.penup()

    def cleanup(self) -> None:
        if self.is_headless or not self.screen:
            return
        try:
            self.screen.onclick(None)
        except Exception:
            pass
        for t in (self.t_board, self.t_hud, self.t_border):
            if t:
                t.clear()
                t.hideturtle()

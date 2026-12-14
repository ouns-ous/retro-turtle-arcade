"""Neon Memory Matrix: Multi-stage retro tile-flipping memory game in Python Turtle."""

from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Optional, List, Any, Tuple
from .base import BaseGame, GameState
from ..config import ArcadeConfig
from ..scoreboard import ScoreManager
from ..audio import SoundManager
from ..physics import AABB, Vector2D


GLYPH_TYPES: Tuple[str, ...] = (
    "diamond",
    "star",
    "triangle",
    "cross",
    "hexagon",
    "bowtie",
    "ring",
    "bolt",
    "crown",
    "shield",
    "orbit",
    "plus",
)


@dataclass
class MemoryTile:
    """Represents a single flippable card tile on the memory grid."""

    row: int
    col: int
    pair_id: int
    glyph: str
    box: AABB
    is_flipped: bool = False
    is_matched: bool = False

    @property
    def is_revealed(self) -> bool:
        return self.is_flipped or self.is_matched


class MemoryGame(BaseGame):
    """Multi-stage Neon Memory Matrix supporting keyboard and mouse input."""

    STAGES: Tuple[Tuple[int, int], ...] = (
        (3, 4),  # Stage 1: 12 tiles (6 pairs)
        (4, 4),  # Stage 2: 16 tiles (8 pairs)
        (4, 6),  # Stage 3: 24 tiles (12 pairs)
    )

    def __init__(
        self,
        config: ArcadeConfig,
        scoreboard: ScoreManager,
        sound: SoundManager,
        screen: Optional[Any] = None,
        player_name: str = "Player 1",
        rng_seed: Optional[int] = None,
    ):
        super().__init__(config, scoreboard, sound, screen)
        self.player_name = player_name
        self._rng_seed = rng_seed
        self._rng = random.Random(rng_seed)

        self.court_half_w = (config.window_width - 80) / 2
        self.court_half_h = (config.window_height - 100) / 2

        self.stage = 1
        self.rows = 3
        self.cols = 4
        self.tiles: List[MemoryTile] = []
        self.cursor_row = 0
        self.cursor_col = 0
        self.flipped_indices: List[int] = []

        self.score = 0
        self.moves = 0
        self.stage_moves = 0
        self.combo = 0
        self.max_combo = 0
        self.pairs_matched = 0
        self.elapsed_time = 0.0

        self.mismatch_timer = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self._hud_refresh_accum = 0.0
        self._needs_render = True
        self.is_new_high = False

        self.t_border = None
        self.t_board = None
        self.t_hud = None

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

        self.screen.onkeypress(self.flip_selected, "space")
        self.screen.onkeypress(self.flip_selected, "Return")
        self.screen.onkeypress(self.toggle_pause, "p")
        self.screen.onkeypress(self.toggle_pause, "P")
        self.screen.onkeypress(self.reset, "r")
        self.screen.onkeypress(self.reset, "R")
        self.screen.onclick(self.handle_click)

    def reset(self) -> None:
        if self._rng_seed is not None:
            self._rng = random.Random(self._rng_seed)
        self.stage = max(1, min(len(self.STAGES), self.config.memory_start_stage))
        self.score = 0
        self.moves = 0
        self.combo = 0
        self.max_combo = 0
        self.pairs_matched = 0
        self.elapsed_time = 0.0
        self.mismatch_timer = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self._hud_refresh_accum = 0.0
        self.is_new_high = False
        self._build_board()
        self.state = GameState.PLAYING
        self._needs_render = True

    def _build_board(self) -> None:
        """Create and shuffle a fresh card grid for the active stage."""
        self.rows, self.cols = self.STAGES[self.stage - 1]
        total_cards = self.rows * self.cols
        pair_count = total_cards // 2

        pair_ids: List[int] = []
        for pid in range(pair_count):
            pair_ids.extend([pid, pid])
        self._rng.shuffle(pair_ids)

        usable_w = (self.court_half_w * 2) - 60.0
        usable_h = (self.court_half_h * 2) - 50.0
        gap_x = 16.0
        gap_y = 16.0
        card_w = min(92.0, (usable_w - (self.cols - 1) * gap_x) / self.cols)
        card_h = min(92.0, (usable_h - (self.rows - 1) * gap_y) / self.rows)

        total_grid_w = self.cols * card_w + (self.cols - 1) * gap_x
        total_grid_h = self.rows * card_h + (self.rows - 1) * gap_y
        start_x = -total_grid_w / 2 + card_w / 2
        start_y = total_grid_h / 2 - card_h / 2 - 4.0

        self.tiles = []
        idx = 0
        for r in range(self.rows):
            cy = start_y - r * (card_h + gap_y)
            for c in range(self.cols):
                cx = start_x + c * (card_w + gap_x)
                pid = pair_ids[idx]
                glyph = GLYPH_TYPES[pid % len(GLYPH_TYPES)]
                box = AABB(cx, cy, card_w / 2, card_h / 2)
                self.tiles.append(
                    MemoryTile(row=r, col=c, pair_id=pid, glyph=glyph, box=box)
                )
                idx += 1

        self.cursor_row = 0
        self.cursor_col = 0
        self.flipped_indices.clear()
        self.mismatch_timer = 0.0
        self.stage_moves = 0
        self._needs_render = True

    def get_tile(self, row: int, col: int) -> Optional[MemoryTile]:
        """Return the tile at (row, col), or None if out of bounds."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.tiles[row * self.cols + col]
        return None

    def move_cursor(self, drow: int, dcol: int) -> None:
        """Move selection cursor across the grid with wrap-around."""
        if self.state != GameState.PLAYING:
            return
        self.cursor_row = (self.cursor_row + drow) % self.rows
        self.cursor_col = (self.cursor_col + dcol) % self.cols
        self.sound.play("menu_select")
        self._needs_render = True

    def flip_selected(self) -> bool:
        """Flip the tile currently under the keyboard cursor."""
        return self.flip_card(self.cursor_row, self.cursor_col)

    def handle_click(self, x: float, y: float) -> bool:
        """Select and flip a tile clicked by the mouse."""
        if self.state != GameState.PLAYING:
            return False
        for tile in self.tiles:
            if tile.box.contains_point(Vector2D(x, y)):
                self.cursor_row = tile.row
                self.cursor_col = tile.col
                return self.flip_card(tile.row, tile.col)
        return False

    def flip_card(self, row: int, col: int) -> bool:
        """Flip a tile at (row, col) and resolve pair matching."""
        if self.state != GameState.PLAYING or self.mismatch_timer > 0.0:
            return False

        tile = self.get_tile(row, col)
        if tile is None or tile.is_revealed:
            return False

        tile_idx = row * self.cols + col
        tile.is_flipped = True
        self.flipped_indices.append(tile_idx)
        self.sound.play("flip")
        self._needs_render = True

        if len(self.flipped_indices) == 2:
            self.moves += 1
            self.stage_moves += 1
            t1 = self.tiles[self.flipped_indices[0]]
            t2 = self.tiles[self.flipped_indices[1]]

            if t1.pair_id == t2.pair_id:
                t1.is_matched = True
                t2.is_matched = True
                self.flipped_indices.clear()
                self.combo += 1
                self.max_combo = max(self.max_combo, self.combo)
                self.pairs_matched += 1

                multiplier = min(self.combo, 5)
                self.score += 100 * self.stage * multiplier
                self.sound.play("match")

                if all(t.is_matched for t in self.tiles):
                    self._handle_stage_cleared()
            else:
                self.combo = 0
                self.mismatch_timer = self.config.memory_mismatch_delay
                self.sound.play("mismatch")

        return True

    def _handle_stage_cleared(self) -> None:
        """Award stage clear bonus and advance to the next stage or victory."""
        stage_bonus = max(50, 300 * self.stage - self.stage_moves * 10)
        self.score += stage_bonus

        if self.stage < len(self.STAGES):
            self.stage += 1
            self._build_board()
            self.sound.play("powerup")
            self.banner_text = f"STAGE {self.stage} UNLOCKED! (+{stage_bonus} BONUS)"
            self.banner_timer = 1.6
        else:
            time_bonus = max(0, int(400 - self.elapsed_time * 2))
            self.score += time_bonus
            self.state = GameState.VICTORY
            self.sound.play("score")
            self.is_new_high = self.scoreboard.record_memory_score(
                player=self.player_name,
                score=self.score,
                stage=self.stage,
                moves=self.moves,
                max_combo=self.max_combo,
            )
        self._needs_render = True

    def toggle_pause(self) -> None:
        super().toggle_pause()
        self._needs_render = True

    def update(self, dt: float) -> None:
        if self.state != GameState.PLAYING:
            return

        self.elapsed_time += dt

        if self.banner_timer > 0.0:
            self.banner_timer -= dt
            if self.banner_timer <= 0.0:
                self.banner_timer = 0.0
                self.banner_text = ""
                self._needs_render = True

        if self.mismatch_timer > 0.0:
            self.mismatch_timer -= dt
            if self.mismatch_timer <= 0.0:
                self.mismatch_timer = 0.0
                for idx in self.flipped_indices:
                    self.tiles[idx].is_flipped = False
                self.flipped_indices.clear()
                self._needs_render = True

        self._hud_refresh_accum += dt
        if self._hud_refresh_accum >= 0.25:
            self._hud_refresh_accum = 0.0
            self._needs_render = True

    def _draw_rect(
        self,
        t: Any,
        cx: float,
        cy: float,
        hw: float,
        hh: float,
        fill: Optional[str] = None,
        outline: Optional[str] = None,
        pen_width: int = 2,
    ) -> None:
        t.penup()
        t.goto(cx - hw, cy - hh)
        if outline:
            t.pencolor(outline)
            t.width(pen_width)
            t.pendown()
        if fill:
            t.fillcolor(fill)
            t.begin_fill()
        for x, y in [
            (cx + hw, cy - hh),
            (cx + hw, cy + hh),
            (cx - hw, cy + hh),
            (cx - hw, cy - hh),
        ]:
            t.goto(x, y)
        if fill:
            t.end_fill()
        t.penup()

    def _glyph_color(self, pair_id: int) -> str:
        theme = self.config.theme
        palette = (
            theme.primary,
            theme.secondary,
            theme.accent,
            theme.text_color,
            theme.warning_color,
        )
        return palette[pair_id % len(palette)]

    def _draw_glyph(self, t: Any, tile: MemoryTile) -> None:
        cx, cy = tile.box.center_x, tile.box.center_y
        r = min(tile.box.half_width, tile.box.half_height) * 0.54
        color = self._glyph_color(tile.pair_id)
        t.pencolor(color)
        t.fillcolor(color)
        t.width(2.5)
        t.penup()

        g = tile.glyph
        if g == "diamond":
            pts = [(cx, cy + r), (cx + r, cy), (cx, cy - r), (cx - r, cy)]
            self._draw_polygon(t, pts, filled=True)
        elif g == "triangle":
            pts = [(cx, cy + r), (cx + r * 0.9, cy - r * 0.75), (cx - r * 0.9, cy - r * 0.75)]
            self._draw_polygon(t, pts, filled=True)
        elif g == "hexagon":
            pts = [
                (cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i)))
                for i in range(6)
            ]
            self._draw_polygon(t, pts, filled=True)
        elif g == "star":
            pts = []
            for i in range(10):
                ang = math.radians(90 + i * 36)
                rad = r if i % 2 == 0 else r * 0.45
                pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
            self._draw_polygon(t, pts, filled=True)
        elif g == "cross":
            t.goto(cx - r * 0.75, cy - r * 0.75)
            t.pendown()
            t.goto(cx + r * 0.75, cy + r * 0.75)
            t.penup()
            t.goto(cx - r * 0.75, cy + r * 0.75)
            t.pendown()
            t.goto(cx + r * 0.75, cy - r * 0.75)
            t.penup()
        elif g == "plus":
            t.goto(cx - r * 0.8, cy)
            t.pendown()
            t.goto(cx + r * 0.8, cy)
            t.penup()
            t.goto(cx, cy - r * 0.8)
            t.pendown()
            t.goto(cx, cy + r * 0.8)
            t.penup()
        elif g == "bowtie":
            pts = [
                (cx - r, cy + r * 0.75),
                (cx - r, cy - r * 0.75),
                (cx + r, cy + r * 0.75),
                (cx + r, cy - r * 0.75),
            ]
            self._draw_polygon(t, pts, filled=True)
        elif g == "ring":
            t.goto(cx, cy - r * 0.78)
            t.setheading(0)
            t.pendown()
            t.circle(r * 0.78)
            t.penup()
            t.goto(cx, cy - r * 0.32)
            t.pendown()
            t.circle(r * 0.32)
            t.penup()
        elif g == "bolt":
            pts = [
                (cx + r * 0.2, cy + r),
                (cx - r * 0.5, cy + r * 0.05),
                (cx + r * 0.05, cy + r * 0.05),
                (cx - r * 0.2, cy - r),
                (cx + r * 0.55, cy - r * 0.05),
                (cx - r * 0.02, cy - r * 0.05),
            ]
            self._draw_polygon(t, pts, filled=True)
        elif g == "crown":
            pts = [
                (cx - r * 0.85, cy - r * 0.55),
                (cx - r * 0.85, cy + r * 0.55),
                (cx - r * 0.35, cy),
                (cx, cy + r * 0.75),
                (cx + r * 0.35, cy),
                (cx + r * 0.85, cy + r * 0.55),
                (cx + r * 0.85, cy - r * 0.55),
            ]
            self._draw_polygon(t, pts, filled=True)
        elif g == "shield":
            pts = [
                (cx - r * 0.75, cy + r * 0.75),
                (cx + r * 0.75, cy + r * 0.75),
                (cx + r * 0.75, cy - r * 0.1),
                (cx, cy - r * 0.9),
                (cx - r * 0.75, cy - r * 0.1),
            ]
            self._draw_polygon(t, pts, filled=True)
        else:  # orbit
            t.goto(cx, cy - r * 0.85)
            t.setheading(0)
            t.pendown()
            t.circle(r * 0.85)
            t.penup()
            t.goto(cx, cy - r * 0.22)
            t.begin_fill()
            t.circle(r * 0.22)
            t.end_fill()

    def _draw_polygon(
        self, t: Any, points: List[Tuple[float, float]], filled: bool = True
    ) -> None:
        if not points:
            return
        t.penup()
        t.goto(points[0][0], points[0][1])
        t.pendown()
        if filled:
            t.begin_fill()
        for px, py in points[1:]:
            t.goto(px, py)
        t.goto(points[0][0], points[0][1])
        if filled:
            t.end_fill()
        t.penup()

    def render(self) -> None:
        if self.is_headless or not self._needs_render:
            return
        self._needs_render = False
        theme = self.config.theme

        self.t_board.clear()
        for tile in self.tiles:
            is_selected = (
                tile.row == self.cursor_row and tile.col == self.cursor_col
            )
            cx, cy = tile.box.center_x, tile.box.center_y
            hw, hh = tile.box.half_width, tile.box.half_height

            if tile.is_matched:
                fill_color = theme.bg_color
                outline_color = theme.primary
                pen_w = 3
            elif tile.is_flipped:
                fill_color = theme.bg_color
                outline_color = theme.secondary
                pen_w = 3
            else:
                fill_color = theme.border_color
                outline_color = theme.primary if is_selected else theme.border_color
                pen_w = 2

            self._draw_rect(
                self.t_board,
                cx,
                cy,
                hw,
                hh,
                fill=fill_color,
                outline=outline_color,
                pen_width=pen_w,
            )

            if tile.is_revealed:
                self._draw_glyph(self.t_board, tile)
            else:
                # Subtle retro inner frame on card back
                self._draw_rect(
                    self.t_board,
                    cx,
                    cy,
                    hw * 0.65,
                    hh * 0.65,
                    fill=None,
                    outline=theme.bg_color,
                    pen_width=1,
                )

            if is_selected and self.state == GameState.PLAYING:
                self._draw_rect(
                    self.t_board,
                    cx,
                    cy,
                    hw + 4,
                    hh + 4,
                    fill=None,
                    outline=theme.accent,
                    pen_width=2,
                )

        # HUD
        self.t_hud.clear()
        self.t_hud.color(theme.text_color)
        hud_y = self.court_half_h + 15
        self.t_hud.goto(0, hud_y)
        matched_pairs = sum(1 for t in self.tiles if t.is_matched) // 2
        total_pairs = len(self.tiles) // 2
        self.t_hud.write(
            f"Score: {self.score}  |  Stage: {self.stage}/{len(self.STAGES)} ({matched_pairs}/{total_pairs})  |  Moves: {self.moves}  |  Combo: {self.combo}x  |  Time: {self.elapsed_time:.1f}s",
            align="center",
            font=("Courier", 11, "bold"),
        )

        # Controls hint at bottom
        self.t_hud.goto(0, -self.court_half_h - 24)
        self.t_hud.color(theme.secondary)
        self.t_hud.write(
            "[Arrows/WASD] Move  [Space/Click] Flip  [P] Pause  [R] Reset  [ESC] Menu",
            align="center",
            font=("Courier", 10, "normal"),
        )

        if self.banner_text and self.state == GameState.PLAYING:
            self.t_hud.goto(0, self.court_half_h - 24)
            self.t_hud.color(theme.accent)
            self.t_hud.write(
                self.banner_text, align="center", font=("Courier", 14, "bold")
            )

        if self.state == GameState.PAUSED:
            self.t_hud.goto(0, 0)
            self.t_hud.color(theme.warning_color)
            self.t_hud.write(
                "PAUSED\nPress [P] to Resume",
                align="center",
                font=("Courier", 22, "bold"),
            )
        elif self.state == GameState.VICTORY:
            self.t_hud.goto(0, 10)
            self.t_hud.color(theme.accent)
            high_tag = "\n★ NEW HIGH SCORE! ★" if self.is_new_high else ""
            self.t_hud.write(
                f"MATRIX CLEARED! Score: {self.score} | Moves: {self.moves} | Max Combo: {self.max_combo}x{high_tag}\nPress [R] to Play Again or [ESC] for Menu",
                align="center",
                font=("Courier", 14, "bold"),
            )

        self.screen.update()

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

"""Cyber Invaders: Classic wave-based arcade space shooter in Python Turtle."""

from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Optional, List, Any, Dict
from .base import BaseGame, GameState
from ..config import ArcadeConfig
from ..scoreboard import ScoreManager
from ..audio import SoundManager
from ..physics import Vector2D, AABB, check_aabb_collision, clamp


@dataclass
class Invader:
    """Represents an alien invader unit in the formation."""

    box: AABB
    row: int
    col: int
    health: int
    max_health: int
    points: int
    color_code: str

    @property
    def is_destroyed(self) -> bool:
        return self.health <= 0


@dataclass
class ShieldBlock:
    """Destructible defense bunker segment protecting the player."""

    box: AABB
    health: int = 3
    max_health: int = 3

    @property
    def is_destroyed(self) -> bool:
        return self.health <= 0


@dataclass
class Projectile:
    """Laser or plasma bolt fired by the player or an alien invader."""

    pos: Vector2D
    vel: Vector2D
    is_player: bool
    half_w: float = 2.5
    half_h: float = 7.0
    active: bool = True

    @property
    def box(self) -> AABB:
        return AABB(self.pos.x, self.pos.y, self.half_w, self.half_h)


class InvadersGame(BaseGame):
    """Cyber Invaders with escalating waves, destructible bunkers, and enemy fire."""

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
        self._rng = random.Random(rng_seed)

        self.court_half_w = (config.window_width - 80) / 2
        self.court_half_h = (config.window_height - 100) / 2

        # Player starfighter
        self.player_y = -self.court_half_h + 28
        self.player_x = 0.0
        self.player_half_w = 20.0
        self.player_half_h = 10.0
        self.player_move_intent = 0.0
        self.defense_line_y = self.player_y + 22

        # Combat & wave state
        self.lives = config.invaders_lives
        self.score = 0
        self.wave = 1
        self.aliens_defeated = 0
        self.fire_cooldown_timer = 0.0
        self.enemy_fire_timer = 1.0
        self.invader_dir = 1

        self.invaders: List[Invader] = []
        self.shields: List[ShieldBlock] = []
        self.projectiles: List[Projectile] = []

        # Turtles
        self.t_border = None
        self.t_invaders = None
        self.t_shields = None
        self.t_projectiles = None
        self.t_player = None
        self.t_hud = None

    @property
    def player_box(self) -> AABB:
        return AABB(self.player_x, self.player_y, self.player_half_w, self.player_half_h)

    def setup(self) -> None:
        self.reset()
        if not self.is_headless:
            import turtle

            self.t_border = self._create_turtle(turtle, hidden=True)
            self._draw_border()

            self.t_shields = self._create_turtle(turtle, hidden=True)
            self.t_invaders = self._create_turtle(turtle, hidden=True)
            self.t_projectiles = self._create_turtle(turtle, hidden=True)
            self.t_hud = self._create_turtle(turtle, hidden=True)

            self.t_player = self._create_turtle(turtle, hidden=False)
            self.t_player.shape("triangle")
            self.t_player.setheading(90)
            self.t_player.color(self.config.theme.primary)
            self.t_player.shapesize(stretch_wid=1.4, stretch_len=1.2)

            self.bind_keys()
            self.render()

    def _create_turtle(self, turtle_mod: Any, hidden: bool = True) -> Any:
        t = turtle_mod.RawTurtle(self.screen)
        t.speed(0)
        t.penup()
        if hidden:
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
        for key in ("Left", "a", "A"):
            self.screen.onkeypress(lambda: self.set_player_intent(-1.0), key)
            self.screen.onkeyrelease(lambda: self.set_player_intent(0.0), key)
        for key in ("Right", "d", "D"):
            self.screen.onkeypress(lambda: self.set_player_intent(1.0), key)
            self.screen.onkeyrelease(lambda: self.set_player_intent(0.0), key)

        self.screen.onkeypress(self.fire_player_laser, "space")
        self.screen.onkeypress(self.toggle_pause, "p")
        self.screen.onkeypress(self.toggle_pause, "P")
        self.screen.onkeypress(self.reset, "r")
        self.screen.onkeypress(self.reset, "R")

    def set_player_intent(self, val: float) -> None:
        self.player_move_intent = val

    def reset(self) -> None:
        self.lives = self.config.invaders_lives
        self.score = 0
        self.wave = 1
        self.aliens_defeated = 0
        self.player_x = 0.0
        self.player_move_intent = 0.0
        self.fire_cooldown_timer = 0.0
        self.enemy_fire_timer = 1.0
        self.invader_dir = 1
        self.projectiles.clear()
        self._build_shields()
        self._build_wave()
        self.state = GameState.PLAYING

    def _build_shields(self) -> None:
        """Create 4 destructible defense bunkers evenly spaced above the player."""
        self.shields.clear()
        bunker_xs = [-210.0, -70.0, 70.0, 210.0]
        base_y = self.player_y + 58.0
        block_w, block_h = 14.0, 10.0

        for bx in bunker_xs:
            for row in range(2):
                for col in range(-1, 2):
                    cx = bx + col * block_w
                    cy = base_y + row * block_h
                    box = AABB(cx, cy, block_w / 2 - 1, block_h / 2 - 1)
                    self.shields.append(ShieldBlock(box=box, health=3, max_health=3))

    def _build_wave(self) -> None:
        """Spawn an alien formation scaled to current wave."""
        self.invaders.clear()
        theme = self.config.theme
        rows = self.config.invaders_rows
        cols = self.config.invaders_cols

        spacing_x = 58.0
        spacing_y = 34.0
        start_x = -((cols - 1) * spacing_x) / 2
        start_y = self.court_half_h - 45.0

        row_palette = [
            (theme.warning_color, 40, 2),
            (theme.secondary, 30, 1),
            (theme.accent, 20, 1),
            (theme.primary, 10, 1),
        ]

        for r in range(rows):
            color, pts, base_hp = row_palette[r % len(row_palette)]
            hp = base_hp + (1 if self.wave >= 3 and r == 0 else 0)
            y = start_y - r * spacing_y
            for c in range(cols):
                x = start_x + c * spacing_x
                box = AABB(x, y, 16.0, 10.0)
                self.invaders.append(
                    Invader(
                        box=box,
                        row=r,
                        col=c,
                        health=hp,
                        max_health=hp,
                        points=pts,
                        color_code=color,
                    )
                )
        self.invader_dir = 1
        self.enemy_fire_timer = max(0.45, 1.2 - self.wave * 0.1)

    def fire_player_laser(self) -> bool:
        """Fire a player laser bolt if cooldown allows. Returns True if fired."""
        if self.state != GameState.PLAYING or self.fire_cooldown_timer > 0.0:
            return False
        spawn = Vector2D(self.player_x, self.player_y + self.player_half_h + 8)
        self.projectiles.append(
            Projectile(pos=spawn, vel=Vector2D(0.0, 440.0), is_player=True)
        )
        self.fire_cooldown_timer = self.config.invaders_fire_cooldown
        self.sound.play("laser")
        return True

    def _spawn_enemy_shot(self) -> None:
        """Select a bottom-most living invader from a random column to fire."""
        bottom_by_col: Dict[int, Invader] = {}
        for inv in self.invaders:
            if inv.is_destroyed:
                continue
            existing = bottom_by_col.get(inv.col)
            if existing is None or inv.row > existing.row:
                bottom_by_col[inv.col] = inv

        if not bottom_by_col:
            return

        shooter = self._rng.choice(list(bottom_by_col.values()))
        spawn = Vector2D(shooter.box.center_x, shooter.box.min_y - 8)
        speed_y = -(195.0 + min(self.wave * 15.0, 120.0))
        self.projectiles.append(
            Projectile(pos=spawn, vel=Vector2D(0.0, speed_y), is_player=False)
        )

    def _trigger_game_over(self) -> None:
        self.state = GameState.GAME_OVER
        self.sound.play("game_over")
        self.scoreboard.record_invaders_score(
            self.player_name, self.score, self.wave, self.aliens_defeated
        )

    def _advance_invaders(self, dt: float) -> bool:
        """Move formation horizontally and drop down on edge contact. Returns True if breached."""
        alive = [inv for inv in self.invaders if not inv.is_destroyed]
        if not alive:
            return False

        total_count = max(1, len(self.invaders))
        ratio_destroyed = 1.0 - (len(alive) / total_count)
        march_speed = (45.0 + (self.wave - 1) * 12.0) * (1.0 + 1.8 * ratio_destroyed)
        dx = self.invader_dir * march_speed * dt

        for inv in alive:
            inv.box.center_x += dx

        min_edge = min(inv.box.min_x for inv in alive)
        max_edge = max(inv.box.max_x for inv in alive)
        margin = self.court_half_w - 14.0

        hit_wall = (self.invader_dir > 0 and max_edge >= margin) or (
            self.invader_dir < 0 and min_edge <= -margin
        )
        if hit_wall:
            overshoot = (max_edge - margin) if self.invader_dir > 0 else (-margin - min_edge)
            for inv in alive:
                inv.box.center_x -= self.invader_dir * overshoot
                inv.box.center_y -= 16.0
            self.invader_dir *= -1

        return any(inv.box.min_y <= self.defense_line_y for inv in alive)

    def _resolve_projectile_collisions(self) -> None:
        """Handle bullet-bullet, bullet-shield, bullet-invader, and bullet-player hits."""
        player_shots = [p for p in self.projectiles if p.active and p.is_player]
        enemy_shots = [p for p in self.projectiles if p.active and not p.is_player]

        # Mid-air projectile interception
        for ps in player_shots:
            for es in enemy_shots:
                if ps.active and es.active and check_aabb_collision(ps.box, es.box):
                    ps.active = False
                    es.active = False
                    self.score += 5

        for proj in self.projectiles:
            if not proj.active:
                continue
            p_box = proj.box

            # Shield blocks
            for block in self.shields:
                if not block.is_destroyed and check_aabb_collision(p_box, block.box):
                    block.health -= 1
                    proj.active = False
                    self.sound.play("bounce")
                    break
            if not proj.active:
                continue

            if proj.is_player:
                for inv in self.invaders:
                    if not inv.is_destroyed and check_aabb_collision(p_box, inv.box):
                        inv.health -= 1
                        proj.active = False
                        if inv.is_destroyed:
                            self.score += inv.points
                            self.aliens_defeated += 1
                            self.sound.play("brick_break")
                        else:
                            self.score += 5
                            self.sound.play("hit")
                        break
            else:
                if check_aabb_collision(p_box, self.player_box):
                    proj.active = False
                    self.lives -= 1
                    self.sound.play("explosion")
                    if self.lives <= 0:
                        self._trigger_game_over()
                        return

        self.projectiles = [p for p in self.projectiles if p.active]

    def update(self, dt: float) -> None:
        if self.state != GameState.PLAYING:
            return

        self.fire_cooldown_timer = max(0.0, self.fire_cooldown_timer - dt)

        # 1. Player movement
        self.player_x += self.player_move_intent * self.config.invaders_player_speed * dt
        max_px = self.court_half_w - self.player_half_w - 6
        self.player_x = clamp(self.player_x, -max_px, max_px)

        # 2. Invader formation march
        if self._advance_invaders(dt):
            self._trigger_game_over()
            return

        # 3. Enemy firing cadence
        self.enemy_fire_timer -= dt
        if self.enemy_fire_timer <= 0.0:
            self._spawn_enemy_shot()
            self.enemy_fire_timer = max(0.42, 1.35 - self.wave * 0.12)

        # 4. Move projectiles & prune out-of-bounds
        for proj in self.projectiles:
            proj.pos = proj.pos + proj.vel * dt
            if abs(proj.pos.y) > self.court_half_h - 6:
                proj.active = False

        # 5. Collisions
        self._resolve_projectile_collisions()
        if self.state != GameState.PLAYING:
            return

        # 6. Wave completion check
        if all(inv.is_destroyed for inv in self.invaders):
            self.score += 100 * self.wave
            self.wave += 1
            self.projectiles.clear()
            self.sound.play("powerup")
            self._build_wave()

    @staticmethod
    def _draw_filled_box(t: Any, box: AABB, color: str) -> None:
        t.color(color)
        t.goto(box.min_x, box.min_y)
        t.begin_fill()
        t.goto(box.max_x, box.min_y)
        t.goto(box.max_x, box.max_y)
        t.goto(box.min_x, box.max_y)
        t.goto(box.min_x, box.min_y)
        t.end_fill()

    def render(self) -> None:
        if self.is_headless:
            return

        theme = self.config.theme

        # Player ship
        self.t_player.goto(self.player_x, self.player_y)

        # Shields
        self.t_shields.clear()
        for block in self.shields:
            if not block.is_destroyed:
                shade = theme.primary if block.health == 3 else (
                    theme.accent if block.health == 2 else theme.warning_color
                )
                self._draw_filled_box(self.t_shields, block.box, shade)

        # Invaders
        self.t_invaders.clear()
        for inv in self.invaders:
            if not inv.is_destroyed:
                self._draw_filled_box(self.t_invaders, inv.box, inv.color_code)

        # Projectiles
        self.t_projectiles.clear()
        for proj in self.projectiles:
            color = theme.accent if proj.is_player else theme.warning_color
            self._draw_filled_box(self.t_projectiles, proj.box, color)

        # HUD
        self.t_hud.clear()
        self.t_hud.color(theme.text_color)
        hud_y = self.court_half_h + 15
        self.t_hud.goto(0, hud_y)
        alive_count = sum(1 for inv in self.invaders if not inv.is_destroyed)
        hearts = "▲ " * max(0, self.lives)
        self.t_hud.write(
            f"Score: {self.score}  |  Wave: {self.wave}  |  Lives: {hearts} |  Aliens: {alive_count}",
            align="center",
            font=("Courier", 12, "bold"),
        )

        if self.state == GameState.PAUSED:
            self.t_hud.goto(0, 0)
            self.t_hud.color(theme.warning_color)
            self.t_hud.write(
                "PAUSED\nPress [P] to Resume",
                align="center",
                font=("Courier", 22, "bold"),
            )
        elif self.state == GameState.GAME_OVER:
            self.t_hud.goto(0, 15)
            self.t_hud.color(theme.warning_color)
            self.t_hud.write(
                f"EARTH BREACHED! Final Score: {self.score} (Wave {self.wave})\nPress [R] to Retry",
                align="center",
                font=("Courier", 17, "bold"),
            )

        self.screen.update()

    def cleanup(self) -> None:
        if self.is_headless or not self.screen:
            return
        for t in (
            self.t_player,
            self.t_invaders,
            self.t_shields,
            self.t_projectiles,
            self.t_hud,
            self.t_border,
        ):
            if t:
                t.clear()
                t.hideturtle()

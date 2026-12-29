# 🕹️ Retro Turtle Arcade

[![Version](https://img.shields.io/badge/version-1.3.0-blue.svg)](https://github.com/ouns-ous/retro-turtle-arcade)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776ab.svg?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-Zero%20(Stdlib)-success.svg)](requirements.txt)
[![Tests](https://img.shields.io/badge/tests-Passing%20(100%25)-brightgreen.svg)](tests/)

A modular, feature-packed retro arcade suite and 2D physics engine built entirely using **Python's standard library** (`turtle` & `tkinter`). No external packages or heavyweight game engines needed!

---

## 🌟 Highlights

- **6 Complete Classic Arcade Games**:
  - **Retro Pong Arena**: 1-Player vs predictive AI (4 difficulty tiers) or 2-Player local co-op/versus, dynamic ball speed curves, angle reflections based on paddle impact offsets, and dynamic power-ups (Paddle Expand, Speed Burst, Slow-Mo).
  - **Neon Cyber Snake**: Direction-buffered responsive input (no accidental self-kills), special fruits (Golden Apple, Speed Berry), dynamic combo multipliers, and wall wrap-around toggle.
  - **Quantum Breakout**: Multi-row colored bricks with armor hit points, paddle deflection physics, falling lives system, and victory sequence.
  - **Cyber Invaders**: Wave-based alien formation shooter with escalating march speed, armored commanders, 4 destructible defense bunkers, mid-air laser interception, and multi-wave progression.
  - **Neon Memory Matrix**: Multi-stage tile-flipping memory puzzle (`3x4` -> `4x4` -> `4x6`) with 12 custom vector geometric glyphs, streak combo multipliers, non-blocking mismatch reveal delay, and dual keyboard + mouse click controls.
  - **Neon Tic-Tac-Toe Arena (New in v1.3.0)**: Interactive 3x3 Turtle board with 1-Player vs alpha-beta Minimax AI (4 difficulty tiers: `easy`, `medium`, `hard`, `impossible`) or 2-Player local versus, alternating round starters, winning laser strike-through line, and keyboard (`Arrows/WASD`, `1-9`) + mouse click controls.
- **Interactive Arcade Cabinet Hub**:
  - Animated neon menu launcher with keyboard navigation (`Up/Down`, `W/S`, `Enter`) and live theme cycling (`T`).
  - Seamless in-game return to menu (`ESC`) without restarting Python.
- **Custom 2D Physics & Collision Engine**:
  - 2D Vector mathematics (`Vector2D`), Axis-Aligned Bounding Boxes (`AABB`), circle-box intersection detection, and reflection physics.
  - Predictive raycasting AI with boundary folding calculation for impossible bounce anticipation.
- **Persistent High Scores & Hall of Fame**:
  - Automatically records statistics and scores in `scores.json`.
  - Formatted CLI ASCII leaderboard viewer (`--leaderboard`).
- **Threaded Non-Blocking Audio**:
  - Retro sound effects (hit, bounce, score, pickup, brick break) powered by `winsound` in background threads.
- **Zero External Dependencies**:
  - Pure standard library. Clones and runs instantly on any machine with Python 3.10+.
- **Headless Simulation Harness**:
  - Run benchmarks and tests headlessly without opening any GUI window.

---

## 📐 Architecture Overview

```
retro-turtle-arcade/
├── main.py                     # Root executable script
├── requirements.txt            # Zero external dependencies (Stdlib only)
├── LICENSE                     # MIT License
├── README.md                   # Complete documentation
├── retro_arcade/               # Core game engine package
│   ├── __init__.py             # Exports and version info
│   ├── config.py               # Themes, window settings, and game constants
│   ├── physics.py              # Vector2D, AABB, raycasting, reflection math
│   ├── ai.py                   # Multi-tier paddle AI (Easy, Med, Hard, Impossible)
│   ├── scoreboard.py           # Persistent JSON high scores & statistics
│   ├── audio.py                # Non-blocking threaded audio synthesizer
│   ├── engine.py               # Master screen manager and 60 FPS tick loop
│   ├── menu.py                 # Interactive retro arcade cabinet menu
│   ├── cli.py                  # CLI argument parser and headless runner
│   └── games/                  # Game implementations
│       ├── __init__.py
│       ├── base.py             # Abstract BaseGame and GameState lifecycle
│       ├── pong.py             # Retro Pong game
│       ├── snake.py            # Neon Cyber Snake game
│       ├── breakout.py         # Quantum Breakout game
│       ├── invaders.py         # Cyber Invaders wave shooter
│       ├── memory.py           # Neon Memory Matrix tile game (v1.2.0)
│       └── tictactoe.py        # Neon Tic-Tac-Toe Arena + Minimax AI (v1.3.0)
└── tests/                      # Comprehensive unit test suite
    ├── __init__.py
    ├── test_physics.py         # Math and collision unit tests
    ├── test_ai.py              # AI controller and raycast tests
    ├── test_scoreboard.py      # Score persistence and formatting tests
    ├── test_games.py           # Headless Pong, Snake, Breakout lifecycle tests
    └── test_cli.py             # Argument parsing tests
```

---

## 🎮 Controls

### Global Controls
| Action | Keybinding |
| :--- | :--- |
| **Pause / Resume** | `P` |
| **Restart Game** | `R` |
| **Return to Menu** | `ESC` |
| **Cycle Theme (Menu)** | `T` |

### Retro Pong
| Player | Up | Down |
| :--- | :--- | :--- |
| **Player 1 (Left)** | `W` | `S` |
| **Player 2 (Right)** | `Up Arrow` | `Down Arrow` |

### Neon Cyber Snake
| Action | Keybinding |
| :--- | :--- |
| **Directional Movement** | `Arrow Keys` or `W, A, S, D` |

### Quantum Breakout
| Action | Keybinding |
| :--- | :--- |
| **Paddle Movement** | `Left / Right Arrows` or `A / D` |
| **Launch Ball** | `Spacebar` |

### Cyber Invaders
| Action | Keybinding |
| :--- | :--- |
| **Starfighter Movement** | `Left / Right Arrows` or `A / D` |
| **Fire Laser** | `Spacebar` |

### Neon Memory Matrix
| Action | Keybinding / Input |
| :--- | :--- |
| **Move Tile Cursor** | `Arrow Keys` or `W, A, S, D` |
| **Flip Tile** | `Spacebar`, `Enter`, or `Left Mouse Click` |

### Neon Tic-Tac-Toe Arena
| Action | Keybinding / Input |
| :--- | :--- |
| **Move Cell Cursor** | `Arrow Keys` or `W, A, S, D` |
| **Place X / O Mark** | `Spacebar`, `Enter`, `1-9`, or `Left Mouse Click` |
| **Next Round** | `N`, `Spacebar`, `Enter`, or `Left Mouse Click` |
| **Toggle 1P / 2P Mode** | `M` |
| **Cycle AI Difficulty** | `C` |

---

## 🚀 Quick Start

### 1. Launch the Arcade Cabinet Menu
```bash
python main.py
```

### 2. Directly Launch Specific Games
```bash
# Launch Pong in 1-Player mode vs Hard AI
python main.py --game pong --mode 1p --difficulty hard

# Launch Pong in 2-Player local versus
python main.py --game pong --mode 2p

# Launch Neon Cyber Snake
python main.py --game snake

# Launch Quantum Breakout
python main.py --game breakout

# Launch Cyber Invaders
python main.py --game invaders

# Launch Neon Memory Matrix
python main.py --game memory

# Launch Neon Tic-Tac-Toe Arena (1P vs Impossible Minimax AI or 2P Local)
python main.py --game tictactoe --mode 1p --difficulty impossible
python main.py --game tictactoe --mode 2p
```

### 3. Customize Themes & Audio
```bash
# Launch Synthwave 80s theme without audio
python main.py --theme synthwave --mute

# Available themes: neon, synthwave, matrix, retro
python main.py --theme matrix
```

### 4. View Hall of Fame Leaderboard
```bash
python main.py --leaderboard
```

### 5. Headless Simulation & Benchmark
Verify physics and game rules headlessly without opening a GUI window:
```bash
python main.py --headless-sim pong --sim-steps 500
python main.py --headless-sim snake --sim-steps 300
python main.py --headless-sim breakout --sim-steps 400
python main.py --headless-sim invaders --sim-steps 400
python main.py --headless-sim memory --sim-steps 600
python main.py --headless-sim tictactoe --difficulty impossible --sim-steps 120
```

---

## 🧪 Testing

Run the full automated test suite using Python's built-in `unittest`:

```bash
python -m unittest discover tests
```

All tests execute in headless mode, making them ideal for continuous integration (CI) pipelines.

---

## 📜 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.

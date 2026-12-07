"""Seeded connected maps; only this environment reads hidden treasure positions."""
import random
from collections import deque

from bayesian.inference import SensorModel
from grid import EMPTY, START, STATIC_WALLS, TRAP, TREASURE

CONFIGURATIONS = {
    "open": dict(wall_ratio=0.08, treasures=2, traps=2),
    "mixed": dict(wall_ratio=0.15, treasures=3, traps=2),
    "dense": dict(wall_ratio=0.23, treasures=4, traps=3),
}
NOISE_LEVELS = {
    "low": SensorModel(0.05, 0.05),
    "medium": SensorModel(0.1, 0.2),
    "high": SensorModel(0.2, 0.3),
}
DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def neighbors(cell, size):
    row, col = cell
    for row_delta, col_delta in DIRECTIONS:
        target = row + row_delta, col + col_delta
        if 0 <= target[0] < size and 0 <= target[1] < size:
            yield target


def generate_map(seed, configuration="mixed", size=20):
    if size < 20:
        raise ValueError("Bayesian maps must be at least 20x20")
    settings = CONFIGURATIONS[configuration]
    rng = random.Random(seed)
    cells = [(row, col) for row in range(size) for col in range(size)]
    wall_count = round(size * size * settings["wall_ratio"])
    for _ in range(1000):
        walls = set(rng.sample(cells, wall_count))
        available = [cell for cell in cells if cell not in walls]
        start = available[0]
        reachable, queue = {start}, deque([start])
        while queue:
            for cell in neighbors(queue.popleft(), size):
                if cell not in walls and cell not in reachable:
                    reachable.add(cell)
                    queue.append(cell)
        if len(reachable) != len(available):
            continue
        rng.shuffle(available)
        grid = [[EMPTY for _ in range(size)] for _ in range(size)]
        for row, col in walls:
            grid[row][col] = STATIC_WALLS
        for symbol, count in ((START, 1), (TRAP, settings["traps"]),
                              (TREASURE, settings["treasures"])):
            for _ in range(count):
                row, col = available.pop()
                grid[row][col] = symbol
        return grid
    raise ValueError("could not generate a connected map in 1000 attempts")


class Environment:
    def __init__(self, seed=0, configuration="mixed", sensor=None):
        self.grid = generate_map(seed, configuration)
        self.sensor = sensor if sensor is not None else NOISE_LEVELS["medium"]
        self.rng = random.Random(seed + 1_000_003)
        self.size = len(self.grid)
        # Ground truth for scoring the plots; the agent must never read this.
        self.treasure_positions = frozenset((row, col) for row in range(self.size) for col in range(self.size)
                                            if self.grid[row][col] == TREASURE)
        self.position = next((row, col) for row in range(self.size) for col in range(self.size)
                             if self.grid[row][col] == START)
        self.total_treasures = CONFIGURATIONS[configuration]["treasures"]
        self.collected = 0
        self.triggered = 0

    def public_map(self):
        return [[EMPTY if value == TREASURE else value for value in row] for row in self.grid]

    def scan(self, cells):
        readings = []
        for cell in cells:
            row, col = cell
            if (not 0 <= row < self.size or not 0 <= col < self.size
                    or abs(row - self.position[0]) + abs(col - self.position[1]) > 2
                    or self.grid[row][col] in (STATIC_WALLS, TRAP)):
                raise ValueError("scan must target a candidate within Manhattan radius 2")
            readings.append((cell, self.sensor.simulate_observation(
                self.grid[row][col] == TREASURE, self.rng)))
        return readings

    def move(self, destination):
        if destination not in neighbors(self.position, self.size):
            raise ValueError("moves must be to an adjacent cell")
        row, col = destination
        symbol = self.grid[row][col]
        if symbol == STATIC_WALLS:
            raise ValueError("cannot move through walls")
        self.position = destination
        treasure = symbol == TREASURE
        self.collected += int(treasure)
        self.triggered += int(symbol == TRAP)
        if treasure:
            self.grid[row][col] = EMPTY
        return treasure

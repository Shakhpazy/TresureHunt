"""Incremental scan/move controller shared by the GUI and experiments."""
import time

from bayesian.environment import Environment
from bayesian.inference import Belief
from bayesian.search import astar, distance
from grid import START, STATIC_WALLS, TRAP


class BayesianSession:
    def __init__(self, seed=0, configuration="mixed", sensor=None, max_moves=800):
        if max_moves < 1:
            raise ValueError("max_moves must be positive")
        self.seed, self.configuration, self.sensor = seed, configuration, sensor
        self.max_moves = max_moves
        self.reset()

    def reset(self, seed=None, sensor=None, configuration=None):
        if seed is not None:
            self.seed = seed
        if sensor is not None:
            self.sensor = sensor
        if configuration is not None:
            self.configuration = configuration
        self.environment = Environment(self.seed, self.configuration, self.sensor)
        self.sensor = self.environment.sensor
        self.grid = self.environment.public_map()
        candidates = [(row, col) for row, values in enumerate(self.grid)
                      for col, value in enumerate(values) if value not in (STATIC_WALLS, TRAP, START)]
        self.belief = Belief(candidates, self.environment.total_treasures)
        self.reading_counts = {cell: 0 for cell in candidates}
        self.moves = self.scans = self.readings = 0
        self.elapsed = 0.0
        self.path = [self.environment.position]
        self.events = []
        self.entropy_history = []
        self._log_entropy()
        self.snapshots = {"initial": self.belief.posterior()}
        self.snapshot_moves = {"initial": 0}
        self.first_detection = None
        self.last_action = "Ready - treasures are hidden"
        self.scan_next = True
        self.target = None

    def _log_entropy(self):
        self.entropy_history.append(dict(scan=self.scans, moves=self.moves, entropy=self.belief.entropy()))

    def finished(self):
        return self.environment.collected == self.environment.total_treasures or self.moves >= self.max_moves

    def step(self):
        if self.finished():
            return False
        started = time.perf_counter()
        try:
            if self.scan_next:
                cells = [cell for cell in self.belief.evidence
                         if distance(cell, self.environment.position) <= 2 and self.reading_counts[cell] < 3]
                self.scan_next = False
                if cells:
                    observations = self.environment.scan(cells)
                    self.belief.update(observations, self.sensor)
                    for cell in cells:
                        self.reading_counts[cell] += 1
                    self.scans += 1
                    self.readings += len(cells)
                    self._log_entropy()
                    if self.scans == 10:
                        self.snapshots["after_10_scans"] = self.belief.posterior()
                        self.snapshot_moves["after_10_scans"] = self.moves
                    self.events.append(dict(action="scan", observations=observations))
                    self.last_action = f"Scan {self.scans}: {sum(reading for _, reading in observations)} positive / {len(cells)}"
                    return True
            probabilities = self.belief.marginals()
            if self.target not in probabilities:
                self.target = min(probabilities, key=lambda cell: (
                    -probabilities[cell] / (distance(self.environment.position, cell) + 1), cell))
            route = astar(self.grid, self.environment.position, self.target)
            if len(route) < 2:
                raise RuntimeError("no route to a candidate on a connected map")
            destination = route[1]
            before = self.belief.posterior()
            before_entropy = self.belief.entropy()
            treasure = self.environment.move(destination)
            if destination in self.belief.evidence:
                self.belief.confirm(destination, treasure)
            self.moves += 1
            self.path.append(destination)
            self.events.append(dict(action="move", destination=destination, treasure=treasure))
            self.last_action = f"Move {self.moves}: {destination}" + (" + treasure" if treasure else "")
            if treasure and self.first_detection is None:
                self.first_detection = dict(moves=self.moves, scans=self.scans,
                                            entropy=before_entropy,
                                            entropy_after_confirmation=self.belief.entropy())
                self.snapshots["first_detection_before_confirmation"] = before
                self.snapshot_moves["first_detection_before_confirmation"] = self.moves - 1
            # A pickup changes the belief without a scan, and the last move has no scan after it.
            if treasure or self.finished():
                self._log_entropy()
            self.scan_next = True
            return True
        finally:
            self.elapsed += time.perf_counter() - started

    def result(self):
        environment = self.environment
        return dict(seed=self.seed, configuration=self.configuration,
                    false_positive=self.sensor.false_positive, false_negative=self.sensor.false_negative,
                    moves=self.moves, scans=self.scans, readings=self.readings,
                    treasures=environment.collected, total_treasures=environment.total_treasures,
                    traps=environment.triggered, seconds=self.elapsed,
                    score=10 * environment.collected - 5 * environment.triggered - self.moves / 2 - self.elapsed / 2,
                    accuracy=environment.collected / environment.total_treasures,
                    success=environment.collected == environment.total_treasures,
                    capped=self.moves >= self.max_moves and environment.collected < environment.total_treasures,
                    initial_entropy=self.entropy_history[0]["entropy"], final_entropy=self.belief.entropy(),
                    first_detection=self.first_detection)

    def run(self):
        while self.step():
            pass
        return self.result()

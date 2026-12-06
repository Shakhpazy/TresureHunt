"""Exact inference over equally likely sets of a known number of treasures."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SensorModel:
    false_positive: float = 0.1
    false_negative: float = 0.2

    def __post_init__(self):
        if not all(math.isfinite(value) and 0 <= value <= 1 for value in
                   (self.false_positive, self.false_negative)):
            raise ValueError("sensor probabilities must be between 0 and 1")

    def likelihood(self, observation, actual):
        positive = 1 - self.false_negative if actual else self.false_positive
        return positive if observation else 1 - positive

    def simulate_observation(self, actual, rng):
        return rng.random() < self.likelihood(True, actual)


def _log(value):
    return math.log(value) if value else -math.inf


def _add(first, second):
    if first == -math.inf:
        return second
    if second == -math.inf:
        return first
    upper, lower = max(first, second), min(first, second)
    return upper + math.log1p(math.exp(lower - upper))


class Belief:
    def __init__(self, cells, treasures):
        cells = list(cells)
        if len(set(cells)) != len(cells):
            raise ValueError("candidate cells must be unique")
        if not isinstance(treasures, int) or not 0 <= treasures <= len(cells):
            raise ValueError("treasure count must fit the candidate cells")
        self.remaining = treasures
        self.evidence = {cell: (0.0, 0.0) for cell in cells}
        self._cache = None

    def update(self, observations, sensor):
        """Condition on a batch of (cell, Boolean reading) pairs, atomically."""
        previous = self.evidence.copy()
        try:
            for cell, reading in observations:
                absent, present = self.evidence[cell]
                self.evidence[cell] = (
                    absent + _log(sensor.likelihood(reading, False)),
                    present + _log(sensor.likelihood(reading, True)),
                )
            self._cache = None
            return self.posterior()
        except (ValueError, KeyError):
            self.evidence = previous
            self._cache = None
            raise

    def confirm(self, cell, treasure):
        """An entered cell is observed exactly; remove it and any collected treasure."""
        previous = self.evidence.copy()
        remaining = self.remaining
        try:
            absent, present = self.evidence.pop(cell)
            if (present if treasure else absent) == -math.inf:
                raise ValueError("confirmation contradicts the sensor model")
            self.remaining -= int(treasure)
            self._cache = None
            self.posterior()
        except (ValueError, KeyError):
            self.evidence = previous
            self.remaining = remaining
            self._cache = None
            raise

    def _calculate(self):
        if self._cache is not None:
            return self._cache
        count = self.remaining
        cells = list(self.evidence)
        if not 0 <= count <= len(cells):
            raise ValueError("impossible remaining treasure count")
        values = list(self.evidence.values())

        def advance(previous, evidence):
            absent, present = evidence
            return [_add(previous[index] + absent,
                         previous[index - 1] + present if index else -math.inf)
                    for index in range(count + 1)]

        initial = [0.0] + [-math.inf] * count
        prefix = [initial]
        for value in values:
            prefix.append(advance(prefix[-1], value))
        suffix = [initial]
        for value in reversed(values):
            suffix.append(advance(suffix[-1], value))
        suffix.reverse()
        partition = prefix[-1][count]
        if partition == -math.inf:
            raise ValueError("observations have zero probability under this model")
        marginals = {}
        for index, cell in enumerate(cells):
            numerator = -math.inf
            for left in range(count):
                numerator = _add(numerator, prefix[index][left]
                                 + suffix[index + 1][count - 1 - left])
            probability = math.exp(values[index][1] + numerator - partition) if count else 0.0
            marginals[cell] = min(1.0, max(0.0, probability))
        expected_log = 0.0
        for cell, (absent, present) in self.evidence.items():
            probability = marginals[cell]
            if absent != -math.inf:
                expected_log += (1 - probability) * absent
            if present != -math.inf:
                expected_log += probability * present
        entropy = max(0.0, (partition - expected_log) / math.log(2))
        self._cache = marginals, entropy
        return self._cache

    def marginals(self):
        """P(cell contains a remaining treasure); sums to the remaining count."""
        return self._calculate()[0].copy()

    def posterior(self):
        """Location of a uniformly selected remaining treasure; sums to one, or zero at completion."""
        marginal = self.marginals()
        total = sum(marginal.values())
        return {cell: value / total if total else 0.0 for cell, value in marginal.items()}

    def entropy(self):
        """Joint entropy in bits over possible remaining treasure sets."""
        return self._calculate()[1]

    def high_probability_cells(self, limit=5):
        if limit < 0:
            raise ValueError("limit cannot be negative")
        return sorted(self.posterior().items(), key=lambda item: (-item[1], item[0]))[:limit]

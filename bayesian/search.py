"""A* with a known trap penalty; receives no hidden treasure positions."""
import heapq

from bayesian.environment import neighbors
from grid import STATIC_WALLS, TRAP


def distance(first, second):
    return abs(first[0] - second[0]) + abs(first[1] - second[1])


def astar(grid, start, goal):
    frontier = [(distance(start, goal), 0, start)]
    costs, parents = {start: 0}, {start: None}
    while frontier:
        _, cost, cell = heapq.heappop(frontier)
        if cost != costs[cell]:
            continue
        if cell == goal:
            path = []
            while cell is not None:
                path.append(cell)
                cell = parents[cell]
            return list(reversed(path))
        for target in neighbors(cell, len(grid)):
            symbol = grid[target[0]][target[1]]
            if symbol == STATIC_WALLS:
                continue
            candidate = cost + (11 if symbol == TRAP else 1)
            if candidate < costs.get(target, float("inf")):
                costs[target] = candidate
                parents[target] = cell
                heapq.heappush(frontier, (candidate + distance(target, goal), candidate, target))
    return []

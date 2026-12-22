"""Turn the road lines into a small network and find the shortest way along it."""

import csv
import heapq
import math
from collections import defaultdict
from pathlib import Path


def km(a: tuple, b: tuple) -> float:
    """Distance between two (lon, lat) points. Flat-earth maths is accurate enough across one city."""
    x = (a[0] - b[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(x, (a[1] - b[1]) * 110.57)


def read_lines(path: Path) -> list[tuple[str, list[tuple]]]:
    with open(path, encoding="utf-8") as f:
        return [
            (r["kind"], [tuple(float(v) for v in p.split(" ")) for p in r["line"].split(",")])
            for r in csv.DictReader(f)
        ]


def thin(points: list[tuple], tolerance: float) -> list[tuple]:
    """Drop points that sit almost on a straight line (Douglas-Peucker). Ends always stay."""
    if len(points) < 3:
        return points
    (ax, ay), (bx, by) = points[0], points[-1]
    length = math.hypot(bx - ax, by - ay)
    best, at = 0.0, 0
    for i, (x, y) in enumerate(points[1:-1], 1):
        off = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / length if length else math.hypot(x - ax, y - ay)
        if off > best:
            best, at = off, i
    if best <= tolerance:
        return [points[0], points[-1]]
    return thin(points[: at + 1], tolerance)[:-1] + thin(points[at:], tolerance)


class Network:
    """Junctions joined by stretches of road. Only the largest connected piece is kept.

    One-way streets are ignored, so distances are close estimates, not driving directions.
    """

    def __init__(self, lines: list[tuple[str, list[tuple]]]):
        near = defaultdict(set)
        big = set()
        for kind, pts in lines:
            if kind == "water":
                continue
            for a, b in zip(pts, pts[1:], strict=False):
                if a != b:
                    near[a].add(b)
                    near[b].add(a)
                    if kind == "big":
                        big.add((min(a, b), max(a, b)))
        if not near:
            raise ValueError("no roads")
        keep = max(self._pieces(near), key=len)
        ends = sorted(p for p in keep if len(near[p]) != 2)
        if not ends:
            ends = [min(keep)]
        self.points = ends
        number = {p: i for i, p in enumerate(ends)}
        self.edges = []  # (from, to, km, line, is it a highway)
        for start in ends:
            for step in sorted(near[start]):
                line = [start, step]
                while line[-1] not in number:
                    line.append(next(p for p in near[line[-1]] if p != line[-2]))
                a, b = number[start], number[line[-1]]
                if a < b or (a == b and line[1] <= line[-2]):
                    length = sum(km(p, q) for p, q in zip(line, line[1:], strict=False))
                    self.edges.append((a, b, length, line, (min(line[:2]), max(line[:2])) in big))
        self.next = defaultdict(list)
        for a, b, length, *_ in self.edges:
            self.next[a].append((b, length))
            self.next[b].append((a, length))

    @staticmethod
    def _pieces(near):
        seen = set()
        for start in near:
            if start in seen:
                continue
            seen.add(start)
            piece, todo = {start}, [start]
            while todo:
                for p in near[todo.pop()]:
                    if p not in seen:
                        seen.add(p)
                        piece.add(p)
                        todo.append(p)
            yield piece

    def nearest(self, point: tuple) -> int:
        return min(range(len(self.points)), key=lambda i: km(self.points[i], point))

    def distances(self, start: int) -> dict[int, float]:
        best, queue = {start: 0.0}, [(0.0, start)]
        while queue:
            d, at = heapq.heappop(queue)
            if d > best[at]:
                continue
            for to, length in self.next[at]:
                if d + length < best.get(to, math.inf):
                    best[to] = d + length
                    heapq.heappush(queue, (d + length, to))
        return best

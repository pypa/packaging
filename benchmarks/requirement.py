# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.
from __future__ import annotations

from itertools import pairwise
from pathlib import Path

from packaging.requirements import Requirement

from . import add_attributes

DIR = Path(__file__).parent.resolve()


class TimeRequirementSuite:
    rounds = 4

    def setup(self) -> None:
        with (DIR / "dist_sample.txt").open() as f:
            self.req_strs = [r.strip() for r in f]

    @add_attributes(pretty_name="Requirement constructor")
    def time_constructor(self) -> None:
        for r in self.req_strs:
            Requirement(r)


class TimeRequirementEquality:
    rounds = 4

    def setup(self) -> None:
        with (DIR / "dist_sample.txt").open() as f:
            req_strs = [r.strip() for r in f]
        self.equal = [(Requirement(r), Requirement(r)) for r in req_strs]
        self.adjacent = [
            (Requirement(a), Requirement(b))
            for a, b in pairwise(req_strs + req_strs[:1])
        ]

    @add_attributes(pretty_name="Requirement equality (same input)")
    def time_equal(self) -> None:
        for a, b in self.equal:
            _ = a == b

    @add_attributes(pretty_name="Requirement equality (adjacent inputs)")
    def time_adjacent(self) -> None:
        for a, b in self.adjacent:
            _ = a == b

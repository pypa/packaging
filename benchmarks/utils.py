from __future__ import annotations

from packaging.utils import (
    canonicalize_name,
    parse_sdist_filename,
    parse_wheel_filename,
)

from . import add_attributes

NAMES = [
    "simple",
    "verysimple",
    "moresimple",
    "other",
    "numpy",
    "packaging",
    "requests",
    "a",
    "long_name_with_multiple_parts",
    "snake-name",
    "another-snake-name",
    "name-with-dashes-and_underscores",
    "NAMEWITHUPPERCASELETTERS",
    "name.with.dots.in.it",
    "name--with..multiple---separators__in..a..row",
    "CamelName",
]


class TimeUtils:
    rounds = 4

    @add_attributes(pretty_name="canonicalize_name")
    def time_canonicalize_name(self) -> None:
        for v in NAMES:
            canonicalize_name(v)

    @add_attributes(pretty_name="parse_sdist_filename")
    def time_parse_sdist_filename(self) -> None:
        parse_sdist_filename("example_project-1.2.3.tar.gz")

    @add_attributes(pretty_name="parse_wheel_filename (simple)")
    def time_parse_wheel_filename_simple(self) -> None:
        parse_wheel_filename("example_project-1.2.3-py3-none-any.whl")

    @add_attributes(pretty_name="parse_wheel_filename (complex)")
    def time_parse_wheel_filename_complex(self) -> None:
        parse_wheel_filename(
            "example_project-1.2.3-"
            "cp313.cp314-abi3.none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl"
        )

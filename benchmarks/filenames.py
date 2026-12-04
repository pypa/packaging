from __future__ import annotations

from importlib import import_module

from packaging.tags import parse_tag
from packaging.version import Version

from . import add_attributes


class TimeFilenames:
    rounds = 4
    simple_tags = "py3-none-any"
    complex_tags = "cp313.cp314-abi3.none-manylinux_2_17_x86_64.manylinux2014_x86_64"

    def setup(self) -> None:
        try:
            filenames = import_module("packaging.filenames")
            self.sdist = filenames.SourceDistributionFilename
            self.wheel = filenames.WheelFilename
            self.normalized_sdist = filenames.NormalizedSdistFilename
            self.normalized_wheel = filenames.NormalizedWheelFilename
        except (ModuleNotFoundError, AttributeError) as exc:
            raise NotImplementedError from exc

        self.version = Version("1.2.3")
        self.normalized_simple_tags = parse_tag(self.simple_tags)
        self.normalized_complex_tags = parse_tag(self.complex_tags)

    @add_attributes(pretty_name="SourceDistributionFilename")
    def time_sdist(self) -> None:
        self.sdist("Example_Project", "1.2.3")

    @add_attributes(pretty_name="WheelFilename (simple)")
    def time_wheel_simple(self) -> None:
        self.wheel("Example_Project", "1.2.3", self.simple_tags)

    @add_attributes(pretty_name="WheelFilename (complex)")
    def time_wheel_complex(self) -> None:
        self.wheel("Example_Project", "1.2.3", self.complex_tags)

    @add_attributes(pretty_name="NormalizedSdistFilename")
    def time_normalized_sdist(self) -> None:
        self.normalized_sdist("Example_Project", self.version)

    @add_attributes(pretty_name="NormalizedWheelFilename (simple)")
    def time_normalized_wheel_simple(self) -> None:
        self.normalized_wheel(
            "Example_Project", self.version, self.normalized_simple_tags
        )

    @add_attributes(pretty_name="NormalizedWheelFilename (complex)")
    def time_normalized_wheel_complex(self) -> None:
        self.normalized_wheel(
            "Example_Project", self.version, self.normalized_complex_tags
        )

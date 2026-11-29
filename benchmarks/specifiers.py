from __future__ import annotations

from pathlib import Path

from packaging.specifiers import Specifier, SpecifierSet
from packaging.version import Version

from . import add_attributes

DIR = Path(__file__).parent.resolve()


class TimeSpecSuite:
    rounds = 4

    SIMPLE_SPEC = ">0.5"
    COMPLEX_SPEC = ">=3.8,!=3.9.*,!=3.10.0,!=3.10.1,~=3.10.2,<3.14,!=3.11.0,!=3.12.0"
    COMPATIBLE_SPEC = "~=3.10"

    def setup(self, prereleases: bool | None = None) -> None:
        """Build shared benchmark inputs."""
        with (DIR / "specs_sample.txt").open() as f:
            self.spec_strs = [s.strip() for s in f.readlines()]

        # Build and warm versions
        self.single_version = Version("3.12")
        self.simple_versions = [Version(str(i / 10)) for i in range(1, 11)]
        self.complex_versions = [
            Version(f"3.{minor}.{patch}")
            for minor in range(8, 15)
            for patch in range(15)
        ]
        self.single_version._key  # noqa: B018
        for v in self.simple_versions:
            v._key  # noqa: B018
        for v in self.complex_versions:
            v._key  # noqa: B018

        # Build cold specifiers
        self._cold_specs = [
            SpecifierSet(s, prereleases=prereleases) for s in self.spec_strs
        ]
        self._cold_simple = SpecifierSet(self.SIMPLE_SPEC)
        self._cold_complex = SpecifierSet(self.COMPLEX_SPEC, prereleases=prereleases)

        # Build warm specifiers
        self._warm_specs = [SpecifierSet(s) for s in self.spec_strs]
        self._warm_simple = SpecifierSet(self.SIMPLE_SPEC)
        self._warm_complex = SpecifierSet(self.COMPLEX_SPEC)
        self._warm_compatible = SpecifierSet(self.COMPATIBLE_SPEC)
        for s in self._warm_specs:
            s.contains(self.single_version)
        list(self._warm_simple.filter(self.simple_versions))
        list(self._warm_complex.filter(self.complex_versions))
        list(self._warm_compatible.filter(self.complex_versions))

        self._warm_spec_groups = [s._specs for s in self._warm_specs]
        self._warm_specifiers = [sp for group in self._warm_spec_groups for sp in group]
        others = [Specifier(str(sp)) for sp in self._warm_specifiers]
        for sp in (*self._warm_specifiers, *others):
            hash(sp)
        self._warm_specifier_pairs = list(
            zip(self._warm_specifiers, others, strict=True)
        )
        self._dedup_set = SpecifierSet()

    @add_attributes(pretty_name="SpecifierSet constructor")
    def time_constructor(self) -> None:
        for s in self.spec_strs:
            SpecifierSet(s)

    @add_attributes(
        pretty_name="SpecifierSet is_unsatisfiable (complex, cold)", number=1
    )
    def time_is_unsatisfiable_complex_cold(self) -> None:
        self._cold_complex.is_unsatisfiable()

    @add_attributes(
        pretty_name="SpecifierSet is_subset (cold)",
        number=1,
        params=[None, False, True],
        param_names=["prereleases"],
    )
    def time_is_subset(self, _prereleases: bool | None) -> None:
        for spec in self._cold_specs:
            spec.is_subset(self._cold_complex)

    @add_attributes(pretty_name="SpecifierSet contains (cold)", number=1)
    def time_contains_cold(self) -> None:
        for spec in self._cold_specs:
            spec.contains(self.single_version)

    @add_attributes(pretty_name="SpecifierSet contains (warm)")
    def time_contains_warm(self) -> None:
        for spec in self._warm_specs:
            spec.contains(self.single_version)

    @add_attributes(pretty_name="SpecifierSet contains (complex, warm)")
    def time_contains_complex_warm(self) -> None:
        for v in self.complex_versions:
            self._warm_complex.contains(v)

    @add_attributes(pretty_name="SpecifierSet filter (simple, cold)", number=1)
    def time_filter_simple_cold(self) -> None:
        list(self._cold_simple.filter(self.simple_versions))

    @add_attributes(pretty_name="SpecifierSet filter (simple, warm)")
    def time_filter_simple_warm(self) -> None:
        list(self._warm_simple.filter(self.simple_versions))

    @add_attributes(pretty_name="SpecifierSet filter (complex, cold)", number=1)
    def time_filter_complex_cold(self) -> None:
        list(self._cold_complex.filter(self.complex_versions))

    @add_attributes(pretty_name="SpecifierSet filter (complex, warm)")
    def time_filter_complex_warm(self) -> None:
        list(self._warm_complex.filter(self.complex_versions))

    # Only warm filter for compatible (~=): cold and contains paths are already
    # well covered by the simple/complex specifier benchmarks above.
    @add_attributes(pretty_name="SpecifierSet filter (compatible, warm)")
    def time_filter_compatible_warm(self) -> None:
        list(self._warm_compatible.filter(self.complex_versions))

    @add_attributes(pretty_name="Specifier hash (warm)")
    def time_hash_specifier_warm(self) -> None:
        for sp in self._warm_specifiers:
            hash(sp)

    @add_attributes(pretty_name="Specifier equality (warm)")
    def time_eq_specifier_warm(self) -> None:
        for a, b in self._warm_specifier_pairs:
            _ = a == b

    @add_attributes(pretty_name="SpecifierSet sort + dedup (warm)")
    def time_sort_and_dedup_warm(self) -> None:
        dedup_set = self._dedup_set
        for group in self._warm_spec_groups:
            dedup_set._specs = group
            dedup_set._canonicalized = len(group) <= 1
            dedup_set._canonical_specs()


class TimeManyExclusions:
    rounds = 4

    def setup(self) -> None:
        self.spec = SpecifierSet(",".join(f"!=1.{i}" for i in range(250)))

    @add_attributes(
        pretty_name="SpecifierSet is_unsatisfiable (many exclusions, cold)", number=1
    )
    def time_is_unsatisfiable_many_exclusions_cold(self) -> None:
        self.spec.is_unsatisfiable()

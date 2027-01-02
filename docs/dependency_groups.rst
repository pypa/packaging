Dependency Groups
=================

.. currentmodule:: packaging.dependency_groups

Package data as defined in ``pyproject.toml`` may include lists of dependencies
in named groups. This is described by the
:ref:`dependency groups specification <pypug:dependency-groups>`, which defines
the ``[dependency-groups]`` table.

This module provides tools for resolving group names to lists of requirements,
most notably expanding ``include-group`` directives.

.. versionadded:: 26.1

Usage
-----

Two primary interfaces are offered. An object-based one which caches results and
provides ``Requirements`` as its results:

.. doctest::

    >>> from packaging.dependency_groups import DependencyGroupResolver
    >>> coverage = ["coverage"]
    >>> test = ["pytest", {"include-group": "coverage"}]
    >>> # A resolver is defined on a mapping of group names to group data, as
    >>> # you might get by loading the [dependency-groups] TOML table.
    >>> resolver = DependencyGroupResolver({"test": test, "coverage": coverage})
    >>> # resolvers support expanding group names to Requirements
    >>> resolver.resolve("coverage")
    (<Requirement('coverage')>,)
    >>> resolver.resolve("test")
    (<Requirement('pytest')>, <Requirement('coverage')>)
    >>> # resolvers can also be used to lookup the dependency groups without
    >>> # expanding includes
    >>> resolver.lookup("test")
    (<Requirement('pytest')>, DependencyGroupInclude('coverage'))

And a simpler functional interface which responds with strings:

.. doctest::

    >>> from packaging.dependency_groups import resolve_dependency_groups
    >>> coverage = ["coverage"]
    >>> test = ["pytest", {"include-group": "coverage"}]
    >>> groups = {"test": test, "coverage": coverage}
    >>> resolve_dependency_groups(groups, "test")
    ('pytest', 'coverage')

Group names
-----------

Both interfaces normalize group names for lookup, including names in
``include-group`` directives. They lowercase names and replace each run of
hyphens, underscores, or periods with a single hyphen.

.. doctest::

    >>> from packaging.dependency_groups import resolve_dependency_groups
    >>> groups = {"Doc_Tests": ["pytest"], "ci": [{"include-group": "doc.tests"}]}
    >>> resolve_dependency_groups(groups, "doc-tests")
    ('pytest',)
    >>> resolve_dependency_groups(groups, "ci")
    ('pytest',)

The resolver checks for duplicate names across the entire table after
normalization. For example, defining both ``Doc_Tests`` and ``doc.tests`` produces a
:class:`DuplicateGroupNames` error even when resolving an unrelated group.

Successful resolution does not establish that a group name is valid under the
:ref:`dependency groups specification <pypug:dependency-groups>`. The resolver
currently accepts names containing spaces, so callers that need to check the
syntax should validate the original names before normalization.

Reference
---------

Functional Interface
''''''''''''''''''''

.. autofunction:: resolve_dependency_groups


Object Model Interface
''''''''''''''''''''''

.. autoclass:: DependencyGroupInclude
    :members:

.. autoclass:: DependencyGroupResolver
    :members:

Exceptions
''''''''''

.. autoclass:: DuplicateGroupNames
    :members:

.. autoclass:: CyclicDependencyGroup
    :members:

.. autoclass:: InvalidDependencyGroupObject
    :members:

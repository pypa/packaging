Requirements
============

.. currentmodule:: packaging.requirements

Parse a given requirements line for specifying dependencies of a Python
project, using the :ref:`specification of dependency specifiers
<pypug:dependency-specifiers>`, which defines the scheme that has been
implemented by this module.

Usage
-----

.. doctest::

    >>> from packaging.requirements import Requirement
    >>> simple_req = Requirement("name")
    >>> simple_req
    <Requirement('name')>
    >>> simple_req.name
    'name'
    >>> simple_req.url is None
    True
    >>> simple_req.extras
    set()
    >>> simple_req.specifier
    <SpecifierSet('')>
    >>> simple_req.marker is None
    True
    >>> # Requirements can be specified with extras, specifiers and markers
    >>> req = Requirement('name[foo]>=2,<3; python_version>"2.0"')
    >>> req.name
    'name'
    >>> req.extras
    {'foo'}
    >>> req.specifier
    <SpecifierSet('<3,>=2')>
    >>> req.marker
    <Marker('python_version > "2.0"')>
    >>> # Requirements can also be specified with a URL, but may not specify
    >>> # a version.
    >>> url_req = Requirement('name @ https://github.com/pypa ;os_name=="a"')
    >>> url_req.name
    'name'
    >>> url_req.url
    'https://github.com/pypa'
    >>> url_req.extras
    set()
    >>> url_req.marker
    <Marker('os_name == "a"')>
    >>> # You can do simple comparisons between requirement objects:
    >>> Requirement("packaging") == Requirement("packaging")
    True
    >>> Requirement("my_pkg[foo_bar] == 1.0") == Requirement("my-pkg[foo-bar] == 1.0.0")
    True
    >>> str(Requirement("my_pkg[foo_bar] == 1.0"))
    'my_pkg[foo_bar]==1.0'
    >>> # You can also perform simple comparisons between sets of requirements:
    >>> requirements1 = {Requirement("packaging"), Requirement("pip")}
    >>> requirements2 = {Requirement("pip"), Requirement("packaging")}
    >>> requirements1 == requirements2
    True

.. versionchanged:: 23.2

    When a requirement is specified with a URL, the :class:`Requirement` class
    used to check the URL and reject values containing invalid scheme and
    netloc combinations. This is no longer performed since the specification does
    not have such rules, and the check incorrectly disallows valid requirement
    strings from being parsed.

.. _syntax-error-diagnostics:

Syntax error diagnostics
------------------------

.. versionadded:: 26.4

When parsing fails, :exc:`InvalidRequirement` exposes structured
diagnostics for editors and validation tools. ``str(error)`` includes a
formatted source display for syntax errors, while ``error.message`` holds the
plain error message.

``error.source`` is the original input string, and ``error.span`` is a
zero-based ``(start, end)`` character range with an exclusive end. When the
endpoints are equal, the span marks a position, such as where a token was
expected. Both
``source`` and ``span`` may be ``None`` for errors without a parser location.

.. doctest::

    >>> from packaging.requirements import InvalidRequirement, Requirement
    >>> try:
    ...     Requirement("demo[one,]")
    ... except InvalidRequirement as error:
    ...     print(repr(error.message))
    ...     print(repr(error.source))
    ...     print(repr(error.span))
    'Expected extra name after comma'
    'demo[one,]'
    (9, 9)

Reference
---------

.. automodule:: packaging.requirements
    :members:
    :exclude-members: __init__, __new__

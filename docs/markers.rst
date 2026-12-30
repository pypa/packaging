Markers
=======

.. currentmodule:: packaging.markers

One extra requirement of dealing with dependencies is the ability to specify
if it is required depending on the operating system or Python version in use.
The :ref:`specification of dependency specifiers <pypug:dependency-specifiers>`
defines the scheme which has been implemented by this module.

Usage
-----

.. doctest::

    >>> from packaging.markers import Marker, UndefinedEnvironmentName
    >>> marker = Marker("python_version>'2'")
    >>> marker
    <Marker('python_version > "2"')>
    >>> # We can evaluate the marker to see if it is satisfied
    >>> marker.evaluate()
    True
    >>> # We can also override the environment
    >>> env = {'python_version': '1.5'}
    >>> marker.evaluate(environment=env)
    False
    >>> # Multiple markers can be ANDed
    >>> and_marker = Marker("os_name=='a' and os_name=='b'")
    >>> and_marker
    <Marker('os_name == "a" and os_name == "b"')>
    >>> # Multiple markers can be ORed
    >>> or_marker = Marker("os_name=='a' or os_name=='b'")
    >>> or_marker
    <Marker('os_name == "a" or os_name == "b"')>
    >>> # Markers can be also used with extras, to pull in dependencies if
    >>> # a certain extra is being installed
    >>> extra = Marker('extra == "bar"')
    >>> # You can do simple comparisons between marker objects:
    >>> Marker("python_version > '3.6'") == Marker("python_version > '3.6'")
    True
    >>> # You can also perform simple comparisons between sets of markers:
    >>> markers1 = {Marker("python_version > '3.6'"), Marker('os_name == "unix"')}
    >>> markers2 = {Marker('os_name == "unix"'), Marker("python_version > '3.6'")}
    >>> markers1 == markers2
    True

Combining markers programmatically
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

:class:`Marker` objects support the ``&`` (and) and ``|`` (or) operators for
combining markers without manually constructing marker strings:

.. doctest::

    >>> from packaging.markers import Marker
    >>> py3 = Marker("python_version >= '3'")
    >>> linux = Marker("sys_platform == 'linux'")
    >>> combined = py3 & linux
    >>> str(combined)
    'python_version >= "3" and sys_platform == "linux"'
    >>> either = py3 | linux
    >>> str(either)
    'python_version >= "3" or sys_platform == "linux"'

This is equivalent to writing the combined marker string directly but is useful
when building markers dynamically from separate conditions.

.. versionadded:: 26.1

Evaluating many markers against one environment
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

:func:`prepare_environment` applies the same defaults, context and overrides
as :meth:`Marker.evaluate`. Use it once when evaluating many markers against
one environment:

.. doctest::

    >>> from packaging.markers import Marker, prepare_environment
    >>> environment = prepare_environment({"os_name": "posix"})
    >>> markers = [Marker("os_name == 'posix'"), Marker("os_name == 'nt'")]
    >>> [marker.evaluate_prepared(environment) for marker in markers]
    [True, False]

The returned dict is mutable. If changing ``extra`` between evaluations,
normalize its value with :func:`packaging.utils.canonicalize_name` first:

.. doctest::

    >>> from packaging.utils import canonicalize_name
    >>> marker = Marker('extra == "fancy-feature"')
    >>> environment["extra"] = canonicalize_name("Fancy.Feature")
    >>> marker.evaluate_prepared(environment)
    True

:meth:`Marker.evaluate_prepared` also accepts a caller-built mapping. It does
not fill missing keys from the host, add context defaults, normalize ``extra``
or repair ``python_full_version``. :func:`default_environment` alone does not
perform these preparation steps; use :func:`prepare_environment` to prepare
the detected environment. A referenced key missing from the mapping raises
:class:`UndefinedEnvironmentName`:

.. doctest::

    >>> Marker("sys_platform == 'linux'").evaluate_prepared({"sys_platform": "linux"})
    True

Overrides in :func:`prepare_environment` are independent. When targeting another
interpreter, supply both ``python_version`` and ``python_full_version``.

.. versionadded:: 26.4

Evaluating ``extra`` markers against a set of extras
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Installers usually select several extras at once. Passing a set of extra names
as the ``extra`` environment value evaluates the marker against the whole set.
Logical operators work as you'd expect. The :ref:`dependency specifier
specification <pypug:dependency-specifiers>` says ``extra != "name"`` should
not be used in published metadata but allows arbitrary handling; this is
handled logically if encountered.  Any operator other than ``==`` and ``!=`` on
``extra`` raises :exc:`UndefinedComparison` in this mode.

.. doctest::

    >>> from packaging.markers import Marker
    >>> marker = Marker('extra == "gpu"')
    >>> marker.evaluate(environment={"extra": {"gpu", "docs"}})
    True
    >>> # Both extras must be selected
    >>> both = Marker('extra == "gpu" and extra == "docs"')
    >>> both.evaluate(environment={"extra": {"gpu", "docs"}})
    True
    >>> both.evaluate(environment={"extra": {"gpu"}})
    False
    >>> # An empty set behaves like no selected extra
    >>> marker.evaluate(environment={"extra": set()})
    False

:func:`prepare_environment` accepts a set of extras too. A set given directly
to :meth:`Marker.evaluate_prepared` must hold normalized names.

.. versionadded:: 26.4


Structured marker tree
^^^^^^^^^^^^^^^^^^^^^^

:meth:`Marker.as_ast` returns an immutable tree of :class:`MarkerCompare`,
:class:`MarkerAnd`, and :class:`MarkerOr` nodes (see :class:`MarkerNode`). Each
comparison operand is a :class:`MarkerVariable` or :class:`MarkerLiteral`, so
callers can tell whether a side was written as an environment variable or a
quoted string. The string form preserves PEP 508 ``and`` / ``or`` precedence.

.. doctest::

    >>> from packaging.markers import (
    ...     Marker,
    ...     MarkerAnd,
    ...     MarkerCompare,
    ...     MarkerLiteral,
    ...     MarkerOr,
    ...     MarkerVariable,
    ... )
    >>> py_at_least_310 = Marker('python_version >= "3.10"')
    >>> posix = Marker('os_name == "posix"')
    >>> py_at_least_310 & posix
    <Marker('python_version >= "3.10" and os_name == "posix"')>
    >>> windows = Marker('sys_platform == "win32"')
    >>> macos = Marker('sys_platform == "darwin"')
    >>> windows | macos
    <Marker('sys_platform == "win32" or sys_platform == "darwin"')>
    >>> expr = Marker(
    ...     "python_version > '3.12' or (python_version == '3.12' and os_name == 'unix')"
    ... )
    >>> node = expr.as_ast()
    >>> isinstance(node, MarkerOr)
    True
    >>> len(node.operands)
    2
    >>> isinstance(node.operands[0], MarkerCompare)
    True
    >>> (node.operands[0].left, node.operands[0].op, node.operands[0].right)
    (MarkerVariable(value='python_version'), '>', MarkerLiteral(value='3.12'))
    >>> isinstance(node.operands[1], MarkerAnd)
    True
    >>> [type(p).__name__ for p in node.operands[1].operands]
    ['MarkerCompare', 'MarkerCompare']

.. versionadded:: 26.5
    :meth:`~Marker.as_ast`, :meth:`~Marker.from_ast`, and the
    :class:`MarkerCompare`, :class:`MarkerAnd`, :class:`MarkerOr`,
    :class:`MarkerVariable`, :class:`MarkerLiteral`, :class:`MarkerOperand`, and
    :class:`MarkerNode` types expose the parsed marker as a tree.

Reference
---------

.. automodule:: packaging.markers
    :members:
    :special-members: __and__, __or__
    :exclude-members: __init__

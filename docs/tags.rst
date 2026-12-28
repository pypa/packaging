Tags
====

.. currentmodule:: packaging.tags

Wheels encode the Python interpreter, ABI, and platform that they support in
their filenames using `platform compatibility tags`_. This module provides
support for both parsing these tags as well as discovering what tags the
running Python interpreter supports.

Usage
-----

Use :func:`create_compatible_tags_selector` to rank wheels by their best
matching tag. Pass :func:`sys_tags` for the running interpreter, or supply an
ordered list of tags for a target environment. The example below uses two
supported tags, with the more specific tag first.

.. doctest::

    >>> from packaging.tags import Tag, create_compatible_tags_selector
    >>> from packaging.utils import parse_wheel_filename
    >>> supported_tags = [
    ...     Tag("cp312", "cp312", "manylinux_2_17_x86_64"),
    ...     Tag("py3", "none", "any"),
    ... ]
    >>> select = create_compatible_tags_selector(supported_tags)
    >>> filenames = [
    ...     "example-1.0-py2.py3-none-any.whl",
    ...     "example-1.0-cp311-cp311-win_amd64.whl",
    ...     "example-1.0-cp312-cp312-manylinux_2_17_x86_64.whl",
    ... ]
    >>> wheels = [(name, parse_wheel_filename(name)[-1]) for name in filenames]
    >>> for filename in select(wheels):
    ...     print(filename)
    example-1.0-cp312-cp312-manylinux_2_17_x86_64.whl
    example-1.0-py2.py3-none-any.whl

:func:`~packaging.utils.parse_wheel_filename` expands compressed tag sets such
as ``py2.py3``. The selector leaves out incompatible wheels. Use
``next(select(wheels), None)`` to get just the preferred filename, or
``None`` when there is no compatible wheel.


Reference
---------

High Level Interface
''''''''''''''''''''

The following functions are the main interface to the library, and are typically the only
items that applications should need to reference, in order to parse and check tags.

.. autoclass:: Tag
   :members:

.. autofunction:: parse_tag

.. autofunction:: sys_tags

.. autofunction:: create_compatible_tags_selector

.. autoexception:: TooManyTagsError

.. autoexception:: UnsortedTagsError

.. autoexception:: InvalidTag



Low Level Interface
'''''''''''''''''''

The following functions are low-level implementation details. They should typically not
be needed in application code, unless the application has specialised requirements (for
example, constructing sets of supported tags for environments other than the running
interpreter).

These functions capture the precise details of which environments support which tags. That
information is not defined in the compatibility tag standards but is noted as being up
to the implementation to provide.


.. autodata:: INTERPRETER_SHORT_NAMES


.. autodata:: PythonVersion

.. autodata:: AppleVersion


.. autofunction:: interpreter_name

.. autofunction:: interpreter_version

.. autofunction:: interpreter_abi

.. autofunction:: mac_platforms

.. autofunction:: ios_platforms

.. autofunction:: tvos_platforms

.. autofunction:: watchos_platforms

.. autofunction:: visionos_platforms

.. autofunction:: android_platforms

.. autofunction:: platform_tags

.. autofunction:: compatible_tags

.. autofunction:: pure_python_tags

.. autofunction:: cpython_tags

.. autofunction:: generic_tags


.. _`abbreviation codes`: https://www.python.org/dev/peps/pep-0425/#python-tag
.. _`compressed tag set`: https://www.python.org/dev/peps/pep-0425/#compressed-tag-sets
.. _`platform compatibility tags`: https://packaging.python.org/specifications/platform-compatibility-tags/

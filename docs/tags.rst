Tags
====

.. currentmodule:: packaging.tags

Wheels encode the Python interpreter, ABI, and platform that they support in
their filenames using `platform compatibility tags`_. This module provides
support for both parsing these tags as well as discovering what tags the
running Python interpreter supports.

Usage
-----

.. doctest::

    >>> from packaging.tags import Tag, create_compatible_tags_selector, sys_tags
    >>> import sys
    >>> looking_for = Tag("py{major}".format(major=sys.version_info.major), "none", "any")
    >>> supported_tags = list(sys_tags())
    >>> looking_for in supported_tags
    True

To choose between wheels, rank each one by the most preferred supported tag
that it has. :func:`create_compatible_tags_selector` does this: it drops
wheels that no supported tag matches, puts the best match first, and reads
compressed tag sets such as ``py2.py3``.

.. doctest::

    >>> from packaging.utils import parse_wheel_filename
    >>> preferred_first = [
    ...     Tag("cp312", "cp312", "manylinux_2_17_x86_64"),
    ...     Tag("py3", "none", "any"),
    ... ]
    >>> selector = create_compatible_tags_selector(preferred_first)
    >>> filenames = [
    ...     "foo-1.0-py2.py3-none-any.whl",
    ...     "foo-1.0-cp312-cp312-manylinux_2_17_x86_64.whl",
    ...     "foo-1.0-cp311-cp311-win_amd64.whl",
    ... ]
    >>> wheels = [(name, parse_wheel_filename(name)[-1]) for name in filenames]
    >>> list(selector(wheels))
    ['foo-1.0-cp312-cp312-manylinux_2_17_x86_64.whl', 'foo-1.0-py2.py3-none-any.whl']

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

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

    >>> from packaging.tags import Tag, sys_tags
    >>> import sys
    >>> looking_for = Tag("py{major}".format(major=sys.version_info.major), "none", "any")
    >>> supported_tags = list(sys_tags())
    >>> looking_for in supported_tags
    True

To select the best wheel from a set of candidates, pass the supported tags,
most preferred first, to :func:`create_compatible_tags_selector`. The callable
it returns ranks the candidates by their best matching tag and drops candidates
with no compatible tag. For instance, with these tags supported by a CPython
3.12 Linux target:

.. doctest::

    >>> from packaging.tags import Tag, create_compatible_tags_selector
    >>> from packaging.utils import parse_wheel_filename
    >>> supported_tags = [
    ...     Tag("cp312", "cp312", "manylinux_2_17_x86_64"),
    ...     Tag("cp312", "abi3", "manylinux_2_17_x86_64"),
    ...     Tag("py3", "none", "any"),
    ... ]
    >>> select_wheels = create_compatible_tags_selector(supported_tags)
    >>> filenames = [
    ...     "foo-1.0-py2.py3-none-any.whl",
    ...     "foo-1.0-py3-none-win_amd64.whl",
    ...     "foo-1.0-cp312-cp312-manylinux_2_17_x86_64.whl",
    ... ]
    >>> list(select_wheels(
    ...     (filename, parse_wheel_filename(filename)[-1])
    ...     for filename in filenames
    ... ))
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

.. autofunction:: android_platforms

.. autofunction:: platform_tags

.. autofunction:: compatible_tags

.. autofunction:: pure_python_tags

.. autofunction:: cpython_tags

.. autofunction:: generic_tags


.. _`abbreviation codes`: https://www.python.org/dev/peps/pep-0425/#python-tag
.. _`compressed tag set`: https://www.python.org/dev/peps/pep-0425/#compressed-tag-sets
.. _`platform compatibility tags`: https://packaging.python.org/specifications/platform-compatibility-tags/

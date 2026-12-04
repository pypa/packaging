Filenames
=========

Split, validate, and build wheel and source distribution filenames.

.. versionadded:: 26.4

From string to normalized filename
----------------------------------

.. list-table::
   :header-rows: 1

   * - File
     - Raw class
     - Normalized class
   * - Wheel
     - :class:`~packaging.filenames.WheelFilename`
     - :class:`~packaging.filenames.NormalizedWheelFilename`
   * - Sdist
     - :class:`~packaging.filenames.SourceDistributionFilename`
     - :class:`~packaging.filenames.NormalizedSdistFilename`

Both :class:`~packaging.filenames.WheelFilename` and :class:`~packaging.filenames.NormalizedWheelFilename`
follow the same pattern:

::

    filename string
        │  .from_filename()          — check structure
        ▼
    raw filename
        │  .normalize(strict=False)  — parse and check parts
        ▼
    normalized filename
        │  str()                     — format with the standard extension
        ▼
    normalized filename string


Using it usually looks like this:

.. doctest::

   >>> from packaging.filenames import WheelFilename
   >>> raw = WheelFilename.from_filename("Foo.Bar-01.0-1-py3-none-any.whl")
   >>> raw.name, raw.version
   ('Foo.Bar', '01.0')
   >>> wheel = raw.normalize(strict=False)
   >>> wheel.name, wheel.version
   ('foo-bar', <Version('1.0')>)
   >>> str(wheel)
   'foo_bar-1.0-1-py3-none-any.whl'

If you want to verify that a filename is already normalized, pass ``strict=True`` to normalize.

Parts and operations
--------------------

.. list-table::
   :header-rows: 1

   * - Property
     - Raw
     - Normalized
   * - ``name``
     - String as written
     - :data:`~packaging.utils.NormalizedName`
   * - ``version``
     - String as written
     - :class:`~packaging.version.Version`
   * - ``tags`` (wheel)
     - Compressed tag string
     - Frozenset of :class:`~packaging.tags.Tag`
   * - ``build_tag`` (wheel)
     - String or ``None``
     - ``(number, suffix)`` or ``()``
   * - ``variant`` (wheel)
     - String or ``None``
     - String or ``None``
   * - ``extension`` (sdist)
     - ``.tar.gz`` or legacy ``.zip``
     - — (always ``.tar.gz``)
   * - ``compressed_tags``, ``build_str`` (wheel)
     - —
     - Sorted compressed tags and build tag as strings

* **Construct.** Raw constructors check that the filename splits back into
  the supplied parts. Normalized constructors validate their inputs.
* **Format.** ``str(obj)`` and ``obj.to_filename()`` give the filename. Raw
  objects preserve its spelling.
* **Compare.** Raw objects compare by filename string. Normalized objects
  compare by parts, including version spelling (``1.0`` and ``1.0.0`` differ).
  All four classes are immutable, hashable, and support stable pickling.
* **Replace.** Use :func:`copy.replace` (Python 3.13+) or ``__replace__``.
  When changing wheel tags, use the raw object to preserve the name and
  version used in the wheel's ``.dist-info`` directory. Remember you need
  to change metadata too if you are changing a wheel filename.

.. doctest::

   >>> str(raw.__replace__(tags="py2.py3-none-any"))
   'Foo.Bar-01.0-1-py2.py3-none-any.whl'

Validation
----------

Invalid structure or parts raise
:class:`~packaging.filenames.InvalidWheelFilename` or
:class:`~packaging.filenames.InvalidSdistFilename`. By default,
``.normalize()`` accepts legacy spellings. With ``strict=True``, it groups
normalization problems in an :external:exc:`ExceptionGroup`. The group gives
the normalized filename when the project name is valid.

.. list-table::
   :header-rows: 1

   * - Applies to
     - Exception
     - Problem
   * - Both
     - :class:`~packaging.filenames.InvalidProjectName`
     - Invalid project name
   * - Both
     - :class:`~packaging.filenames.NonNormalizedName`,
       :class:`~packaging.filenames.NonNormalizedVersion`
     - Non-normalized name or version
   * - Sdist
     - :class:`~packaging.filenames.ZipSdistFilename`
     - Legacy ``.zip`` extension
   * - Wheel
     - :class:`~packaging.filenames.NonNormalizedBuildTag`
     - Non-normalized build tag
   * - Wheel
     - :class:`~packaging.filenames.UnsortedWheelTags`,
       :class:`~packaging.filenames.NonNormalizedTags`
     - Unsorted or otherwise non-normalized tags

Use ``except* InvalidFilename`` to match any grouped problem, or catch
specific error types. This example accepts legacy name and version spellings.

.. code-block:: python

   from packaging.filenames import NonNormalizedName, NonNormalizedVersion

   try:
       wheel = raw.normalize(strict=True)
   except* (NonNormalizedName, NonNormalizedVersion):
       wheel = raw.normalize()

The second call reuses the parsed parts from the first call.

On Python 3.10, catch the backported group and inspect ``.exceptions``
(see :doc:`errors`).

Migrating from packaging.utils
------------------------------

.. list-table::
   :header-rows: 1

   * - Function
     - Filename API
   * - :func:`~packaging.utils.parse_wheel_filename`
     - ``WheelFilename.from_filename(filename).normalize()``
   * - :func:`~packaging.utils.parse_sdist_filename`
     - ``SourceDistributionFilename.from_filename(filename).normalize()``

Use the named properties in the parts table to get the values from the old
tuples.

* **Variant support.** The filename API accepts wheel variants (:pep:`825`).
  To keep the legacy behavior, reject wheels with a non-``None`` ``.variant``.
* **Tag order.** The old ``validate_order=True`` checks tag order only.
  To keep that check, call ``.normalize(strict=True)``, raise any grouped
  :class:`~packaging.filenames.UnsortedWheelTags` error, and retry
  ``.normalize()`` if only other errors were raised.

Reference
---------

.. automodule:: packaging.filenames
    :members:
    :inherited-members:

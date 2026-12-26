Direct URLs
===========

.. currentmodule:: packaging.direct_url

Parse and validate `direct_url.json files <https://packaging.python.org/en/latest/specifications/direct-url/>`_.

.. versionadded:: 26.1

Usage
-----

.. code-block:: python

    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from packaging.direct_url import ArchiveInfo, DirectUrl, DirInfo, VcsInfo

    # A VCS direct URL
    vcs_direct_url = DirectUrl(
        url="https://git.example.com/repo.git",
        vcs_info=VcsInfo(
            vcs="git",
            commit_id="2df7bdd8dfef7b879390b9fc4016f02af2f118d4",
            requested_revision="1.1.0",
        ),
    )

    # An archive direct URL
    archive_direct_url = DirectUrl(
        url="https://example.com/archive.tar.gz",
        archive_info=ArchiveInfo(
            hashes={
                "sha256": "dc321a1c18a37b5438424ef3714524229dab5f4f78b297671359426fef51be6c"
            }
        ),
    )

    # A local editable direct URL
    editable_direct_url = DirectUrl(
        url="file:///home/project/example",
        dir_info=DirInfo(
            editable=True,
        ),
    )

    with TemporaryDirectory() as directory:
        metadata_path = Path(directory) / "direct_url.json"
        metadata_path.write_text(
            json.dumps(vcs_direct_url.to_dict()), encoding="utf-8"
        )

        # Loading from JSON validates the metadata against the specification.
        direct_url = DirectUrl.from_dict(
            json.loads(metadata_path.read_text(encoding="utf-8"))
        )

    # You can validate a manually constructed DirectUrl class
    vcs_direct_url.validate()


Reference
---------

.. autoclass:: DirectUrl
    :members: from_dict, to_dict, validate
    :exclude-members: __init__, __new__

.. autoclass:: ArchiveInfo
    :members:
    :undoc-members:
    :exclude-members: __init__, __new__

.. autoclass:: DirInfo
    :members:
    :undoc-members:
    :exclude-members: __init__, __new__

.. autoclass:: VcsInfo
    :members:
    :undoc-members:
    :exclude-members: __init__, __new__

The following exception may be raised by this module:

.. autoexception:: DirectUrlValidationError
    :exclude-members: __init__, __new__

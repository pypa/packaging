from __future__ import annotations

import copy
import dataclasses
import pickle
from typing import Any, cast

import pytest

from packaging.direct_url import (
    ArchiveInfo,
    DirectUrl,
    DirectUrlValidationError,
    DirInfo,
    VcsInfo,
    _strip_url,
)


@pytest.mark.parametrize(
    "direct_url_dict",
    [
        {
            "url": "file:///projects/myproject",
            "dir_info": {},
        },
        {
            "url": "file:///projects/myproject",
            "dir_info": {"editable": True},
        },
        {
            "url": "file:///projects/myproject",
            "dir_info": {"editable": False},
        },
        {
            "url": "https://example.com/archive.zip",
            "archive_info": {
                "hashes": {"sha256": "f" * 40},
            },
        },
        {
            "url": "https://g.c/user/repo.git",
            "vcs_info": {
                "vcs": "git",
                "commit_id": "a" * 40,
                "requested_revision": "main",
            },
        },
    ],
)
def test_direct_url_round_trips(direct_url_dict: dict[str, object]) -> None:
    assert DirectUrl.from_dict(direct_url_dict).to_dict() == direct_url_dict


def test_legacy_hash_populates_hashes() -> None:
    direct_url = DirectUrl.from_dict(
        {
            "url": "https://example.com/archive.zip",
            "archive_info": {
                "hash": "sha256=" + "f" * 40,
            },
        }
    )
    assert direct_url.archive_info
    assert direct_url.archive_info.hashes == {"sha256": "f" * 40}


def test_to_dict_generate_legacy_hash() -> None:
    direct_url = DirectUrl(
        url="https://example.com/archive.zip",
        archive_info=ArchiveInfo(hashes={"sha256": "f" * 40}),
    )
    assert "hash" not in direct_url.to_dict()["archive_info"]
    assert (
        direct_url.to_dict(generate_legacy_hash=True)["archive_info"]["hash"]
        == "sha256=" + "f" * 40
    )


def test_to_dict_generate_legacy_hash_no_hashes() -> None:
    direct_url = DirectUrl(
        url="https://example.com/archive.zip",
        archive_info=ArchiveInfo(),
    )
    assert "hash" not in direct_url.to_dict(generate_legacy_hash=True)["archive_info"]


def test_to_dict_generate_legacy_hash_multiple_hashes() -> None:
    direct_url = DirectUrl(
        url="https://example.com/archive.zip",
        archive_info=ArchiveInfo(hashes={"sha256": "f" * 40, "md5": "1" * 32}),
    )
    assert (
        direct_url.to_dict(generate_legacy_hash=True)["archive_info"]["hash"]
        == "sha256=" + "f" * 40
    )


def test_validate_archive_info_hashes() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"Hash values must be strings in 'archive_info.hashes'",
    ):
        DirectUrl.from_dict(
            {
                "url": "https://example.com/archive.zip",
                "archive_info": {
                    "hashes": {"md5": 12345},
                },
            }
        )


def test_validate_archive_info_hash_invalid_format() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=(
            r"Invalid hash format \(expected '<algorithm>=<hash>'\) "
            r"in 'archive_info.hash'"
        ),
    ):
        DirectUrl.from_dict(
            {
                "url": "https://example.com/archive.zip",
                "archive_info": {
                    "hash": "md5:12345",
                },
            }
        )


def test_validate_archive_info_hash_missing_in_hashes() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"Algorithm 'md5' used in hash field is not present in hashes field",
    ):
        DirectUrl.from_dict(
            {
                "url": "https://example.com/archive.zip",
                "archive_info": {
                    "hashes": {"sha256": "f" * 40},
                    "hash": "md5=12345",
                },
            }
        )


def test_validate_archive_info_hash_different_in_hashes() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=(
            r"Algorithm 'md5' used in hash field has different value in hashes field "
            r"in 'archive_info.hash'"
        ),
    ):
        DirectUrl.from_dict(
            {
                "url": "https://example.com/archive.zip",
                "archive_info": {
                    "hashes": {"md5": "123456"},
                    "hash": "md5=12345",
                },
            }
        )


def test_validate_archive_info_hash_same_in_hashes() -> None:
    DirectUrl.from_dict(
        {
            "url": "https://example.com/archive.zip",
            "archive_info": {
                "hashes": {"md5": "123456"},
                "hash": "md5=123456",
            },
        }
    )


@pytest.mark.parametrize(
    "direct_url_dict",
    [
        {
            "url": "file:///projects/myproject",
        },
        {
            "url": "https://example.com/archive.zip",
            "archive_info": {},
            "dir_info": {},
        },
        {
            "url": "https://g.c/user/repo.git",
            "vcs_info": {
                "vcs": "git",
                "commit_id": "a" * 40,
            },
            "archive_info": {},
        },
    ],
)
def test_one_info_field(direct_url_dict: dict[str, object]) -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"Exactly one of vcs_info, archive_info, dir_info must be present",
    ):
        DirectUrl.from_dict(direct_url_dict)


def test_dir_info_url_scheme_file() -> None:
    DirectUrl.from_dict(
        {
            "url": "file:///home/myproject",
            "dir_info": {},
        }
    )
    with pytest.raises(
        DirectUrlValidationError,
        match=r"URL scheme must be file:// when dir_info is present",
    ):
        DirectUrl.from_dict(
            {
                "url": "https://example.com/projects/myproject",
                "dir_info": {},
            }
        )


@pytest.mark.parametrize(
    "url",
    [
        "FILE:///home/myproject",
        "File:///home/myproject",
        "file:/home/myproject",
        "file://localhost/home/myproject",
    ],
)
def test_dir_info_url_file_absolute_case_insensitive(url: str) -> None:
    """Per RFC 3986 §3.1, URL schemes are case-insensitive; all variants of
    absolute file URLs must be accepted when dir_info is present."""
    DirectUrl.from_dict({"url": url, "dir_info": {}})


@pytest.mark.parametrize(
    "url",
    [
        "file:relative",
        "file:./relative",
        "file:",
        "file://relative",
        "file://localhost",
    ],
)
def test_dir_info_url_requires_absolute_file_url(url: str) -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"File URL must be absolute when dir_info is present",
    ):
        DirectUrl.from_dict({"url": url, "dir_info": {}})


def test_missing_url() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"Missing required value in 'url'",
    ):
        DirectUrl.from_dict(
            {
                "dir_info": {},
            }
        )


def test_commit_id_type() -> None:
    with pytest.raises(
        DirectUrlValidationError,
        match=r"Unexpected type int \(expected str\) in 'vcs_info.commit_id'",
    ):
        DirectUrl.from_dict(
            {
                "url": "https://g.c/user/repo.git",
                "vcs_info": {"vcs": "git", "commit_id": 12345},
            }
        )


def test_validate() -> None:
    direct_url = DirectUrl(url="file:///projects/myproject", dir_info=DirInfo())
    direct_url.validate()


def test_validate_error() -> None:
    direct_url = DirectUrl(url="file:///projects/myproject")
    with pytest.raises(DirectUrlValidationError):
        direct_url.validate()


@pytest.mark.parametrize(
    ("url", "expected_message"),
    [
        (None, "Missing required value in 'url'"),
        (123, "Unexpected type int (expected str) in 'url'"),
    ],
)
def test_validate_invalid_url_type(url: object, expected_message: str) -> None:
    direct_url = DirectUrl(url=cast("str", url), dir_info=DirInfo())
    with pytest.raises(DirectUrlValidationError) as exc_info:
        direct_url.validate()
    assert exc_info.value.context == "url"
    assert str(exc_info.value) == expected_message


def test_dir_info_url_invalid_ipv6_raises_validation_error() -> None:
    malformed_url = "file://[::1/projects/myproject"
    with pytest.raises(DirectUrlValidationError) as exc_info:
        DirectUrl.from_dict({"url": malformed_url, "dir_info": {}})
    assert isinstance(exc_info.value.__cause__, ValueError)
    assert exc_info.value.context == "url"
    assert str(exc_info.value) == f"{exc_info.value.__cause__} in 'url'"

    direct_url = DirectUrl(url=malformed_url, dir_info=DirInfo())
    with pytest.raises(DirectUrlValidationError) as validate_exc_info:
        direct_url.validate()
    assert isinstance(validate_exc_info.value.__cause__, ValueError)
    assert validate_exc_info.value.context == "url"
    assert (
        str(validate_exc_info.value) == f"{validate_exc_info.value.__cause__} in 'url'"
    )


@pytest.mark.parametrize(
    ("url", "safe_user_passwords", "expected_url"),
    [
        ("https://g.c/user/repo.git", ["git"], "https://g.c/user/repo.git"),
        ("https://user:pass@g.c/user/repo.git", ["git"], "https://g.c/user/repo.git"),
        ("https://user:pa@ss@g.c/user/repo.git", ["git"], "https://g.c/user/repo.git"),
        ("ssh://git@g.c/user/repo.git", [], "ssh://g.c/user/repo.git"),
        ("ssh://git@g.c/user/repo.git", ["git"], "ssh://git@g.c/user/repo.git"),
        ("ssh://cvs@g.c/user/repo.git", ["git"], "ssh://g.c/user/repo.git"),
        ("ssh://cvs@g.c/user/repo.git", ["git", "cvs"], "ssh://cvs@g.c/user/repo.git"),
        (
            "https://${USER}:${PASSWORD}@g.c/user/repo.git",
            ["git"],
            "https://${USER}:${PASSWORD}@g.c/user/repo.git",
        ),
        (
            "https://user:${PASSWORD}@g.c/user/repo.git",
            ["git"],
            "https://g.c/user/repo.git",
        ),
        (
            "https://git:${PASSWORD}@g.c/user/repo.git",
            ["git"],
            "https://g.c/user/repo.git",
        ),
        (
            "https://${TOKEN}@g.c/user/repo.git",
            ["git"],
            "https://${TOKEN}@g.c/user/repo.git",
        ),
    ],
)
def test_strip_url(url: str, safe_user_passwords: list[str], expected_url: str) -> None:
    assert _strip_url(url, safe_user_passwords) == expected_url


def test_to_dict_strip_url() -> None:
    direct_url = DirectUrl(
        url="https://user:pass@g.c/user/repo.git",
        vcs_info=VcsInfo(vcs="git", commit_id="a" * 40),
    )
    assert direct_url.to_dict()["url"] == "https://g.c/user/repo.git"


def test_to_dict_strip_url_with_at_in_password() -> None:
    direct_url = DirectUrl(
        url="https://user:pa@ss@g.c/user/repo.git",
        vcs_info=VcsInfo(vcs="git", commit_id="a" * 40),
    )
    assert direct_url.to_dict()["url"] == "https://g.c/user/repo.git"


def test_to_dict_no_strip_url() -> None:
    direct_url = DirectUrl(
        url="https://user:pass@g.c/user/repo.git",
        vcs_info=VcsInfo(vcs="git", commit_id="a" * 40),
    )
    assert (
        direct_url.to_dict(strip_user_password=False)["url"]
        == "https://user:pass@g.c/user/repo.git"
    )


def test_to_dict_strip_url_git_safe_default() -> None:
    direct_url = DirectUrl(
        url="ssh://git@g.c/user/repo.git",
        vcs_info=VcsInfo(vcs="git", commit_id="a" * 40),
    )
    assert direct_url.to_dict()["url"] == "ssh://git@g.c/user/repo.git"


class _OldPickle:
    """Pickle as an instance of ``cls`` with ``state`` as the state."""

    def __init__(self, cls: type, state: dict[str, Any]) -> None:
        self.cls = cls
        self.state = state

    def __reduce__(self) -> tuple[Any, ...]:
        return object.__new__, (self.cls,), self.state


def _dict_state(value: object) -> object:
    """Make dataclasses (also nested ones) pickle like packaging 26.3 did,
    with the instance ``__dict__`` as the state."""
    if dataclasses.is_dataclass(value):
        state = {
            f.name: _dict_state(getattr(value, f.name))
            for f in dataclasses.fields(value)
        }
        return _OldPickle(type(value), state)
    if isinstance(value, (list, tuple)):
        return type(value)(_dict_state(v) for v in value)
    return value


_DIRECT_URLS = [
    DirectUrl(url="file:///p", dir_info=DirInfo(editable=True)),
    DirectUrl(
        url="https://e.com/a.zip",
        archive_info=ArchiveInfo(hashes={"sha256": "f" * 40}),
        subdirectory="sub",
    ),
    DirectUrl(
        url="https://g.c/r.git",
        vcs_info=VcsInfo(vcs="git", commit_id="a" * 40, requested_revision="v1"),
    ),
]


@pytest.mark.parametrize("direct_url", _DIRECT_URLS)
def test_pickle_roundtrip(direct_url: DirectUrl) -> None:
    assert pickle.loads(pickle.dumps(direct_url)) == direct_url
    assert copy.deepcopy(direct_url) == direct_url


@pytest.mark.parametrize("direct_url", _DIRECT_URLS)
def test_pickle_old_dict_state_loads(direct_url: DirectUrl) -> None:
    assert pickle.loads(pickle.dumps(_dict_state(direct_url))) == direct_url


@pytest.mark.parametrize(
    "state",
    [
        {"url": "file:///p"},
        {
            "url": "file:///p",
            "archive_info": None,
            "vcs_info": None,
            "dir_info": None,
            "subdirectory": None,
            "unknown": None,
        },
    ],
)
def test_pickle_old_dict_state_wrong_keys(state: dict[str, Any]) -> None:
    data = pickle.dumps(_OldPickle(DirectUrl, state))
    with pytest.raises(TypeError, match="DirectUrl"):
        pickle.loads(data)

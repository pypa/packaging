from __future__ import annotations

import enum

# Make sure anyone importing this module just for the 'Accept' header values
# doesn't pay an unnecessary import penalty for other code.
__lazy_modules__ = {
    "collections.abc",
    "contextlib",
    "datetime",
    "email.message",
    "hashlib",
    "json",
    "urllib.parse",
    f"{__spec__.parent}",
}
import contextlib
import datetime
import email.message
import functools  # Decorators used on methods.
import hashlib
import html.parser  # HTMLParser used as a base class.
import json
import urllib.parse
from collections.abc import Mapping
from typing import TYPE_CHECKING, TypeVar

from . import specifiers, utils, version

if TYPE_CHECKING:
    from collections.abc import Collection

    from .utils import NormalizedName

__all__ = [
    "ACCEPT",
    "ACCEPT_HTML",
    "ACCEPT_HTML_VALUES",
    "ACCEPT_JSON_V1",
    "IndexServerException",
    "InvalidContentType",
    "InvalidData",
    "InvalidHTMLAttributeValue",
    "InvalidJSON",
    "ProjectDetails",
    "ProjectDetailsFile",
    "ProjectDetailsStatus",
    "ProjectList",
    "ProjectListDetails",
    "ProjectStatus",
    "is_supported_content_type",
    "parse_details",
    "parse_list",
]


def __dir__() -> list[str]:
    return __all__


class IndexServerException(Exception):
    """Base exception for all exceptions related to :mod:`packaging.index`."""


class InvalidContentType(ValueError, IndexServerException):
    """An invalid content type for an index server to respond with.

    Valid content types are encapsulated by :data:`ACCEPT`.
    """

    content_type: str

    def __init__(self, content_type: str) -> None:
        self.content_type = content_type
        super().__init__(f"Invalid content type: {content_type}")


class InvalidJSON(IndexServerException):
    """The structure of the JSON response from an index server was invalid.

    This can be caused by such things as missing keys that are required or the
    wrong types for values. Invalid values raise :exc:`InvalidData`.
    """

    key: str
    """The JSON key which is invalid or missing."""

    def __init__(self, key: str, message: str) -> None:
        self.key = key
        super().__init__(message)


class InvalidData(IndexServerException):
    """Some value was invalid from an index server."""


class InvalidHTMLAttributeValue(ValueError, IndexServerException):
    """Invalid HTML tag value returned from an index server."""

    tag: str
    attr: str
    value: str

    def __init__(self, tag: str, attr: str, value: object) -> None:
        self.tag = tag
        self.attr = attr
        self.value = repr(value)
        super().__init__(f"invalid value for HTML <{tag} {self.attr}>: {self.value}")


ACCEPT_JSON_V1 = "application/vnd.pypi.simple.v1+json"
"""The HTTP ``Accept`` header value for version 1 of the JSON API."""
ACCEPT_HTML_VALUES = ["application/vnd.pypi.simple.v1+html", "text/html"]
"""The HTTP ``Accept`` values for HTML in order of preference."""
ACCEPT_HTML = f"{ACCEPT_HTML_VALUES[0]}, {ACCEPT_HTML_VALUES[1]};q=0.01"
"""The HTTP ``Accept`` header value for the HTML API."""
ACCEPT = ", ".join(
    [
        ACCEPT_JSON_V1,
        f"{ACCEPT_HTML_VALUES[0]};q=0.02",
        f"{ACCEPT_HTML_VALUES[1]};q=0.01",
    ]
)
"""The HTTP ``Accept`` header value for all supported response types with JSON prioritized."""  # noqa: E501


_ValueT = TypeVar("_ValueT", bound=int | str | bool | None)


class _ProjectData:
    _json_data: Mapping[str, object]
    _api_version: str

    def __init__(
        self,
        json_data: Mapping[str, object],
        api_version: str | None = None,
    ) -> None:
        """Store JSON data.

        If **api_version** is not given, it is read from
        ``json_data["meta"]["api-version"]``.
        """
        self._json_data = json_data
        if api_version is None:
            if (meta := json_data.get("meta")) is None:
                raise InvalidJSON("meta", "missing 'meta'")
            if not isinstance(meta, Mapping):
                raise InvalidJSON("meta", "expected 'meta' to be a mapping")
            try:
                api_version = meta["api-version"]
            except KeyError as exc:
                raise InvalidJSON("api-version", "missing 'api-version'") from exc
            if not isinstance(api_version, str):
                raise InvalidJSON("api-version", "expected 'api-version' to be a str")
        if not api_version.startswith("1."):
            raise InvalidData(f"API version {api_version!r} is unsupported")
        self._api_version = api_version

    def _get_value(self, key: str, expect: type[_ValueT]) -> _ValueT | None:
        """Get a key from the JSON data and check its type is what's expected."""
        value = self._json_data.get(key)
        if value is None:
            return None
        elif not isinstance(value, expect):
            raise InvalidJSON(
                key, f"expected type {expect!r}, not {type(value)!r} for {key!r}"
            )
        return value

    def _get_list(self, key: str, expect_values: type[_ValueT]) -> list[_ValueT] | None:
        values = self._json_data.get(key)
        if values is None:
            return None
        elif not isinstance(values, list):
            raise InvalidJSON(key, f"expected a list for {key!r}")
        if not all(isinstance(v, expect_values) for v in values):
            raise InvalidJSON(key, f"expected a list of {expect_values!r} for {key!r}")
        return values

    def _get_mapping(self, key: str) -> Mapping[str, str] | None:
        value = self._json_data.get(key)
        if value is None:
            return None
        elif not isinstance(value, Mapping):
            raise InvalidJSON(key, f"expected a mapping for {key!r}")
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
            raise InvalidJSON(
                key, f"expected a mapping of str keys and values for {key!r}"
            )
        return value

    # 1.0
    @functools.cached_property
    def api_version(self) -> str:
        """The Simple Repository API version advertised by the index."""
        return self._api_version


class ProjectListDetails(_ProjectData):
    """Representation of a project's details as contained in a project list response.

    Data is lazily validated.
    """

    def __init__(self, json_data: Mapping[str, object], api_version: str) -> None:
        """Initialize from entry data and the containing list's API version."""
        super().__init__(json_data, api_version)

    # 1.0
    @functools.cached_property
    def name(self) -> NormalizedName:
        """The normalized name of the project."""
        name = self._get_value("name", str)
        if name is None:
            raise InvalidJSON("name", "missing 'name'")
        return utils.canonicalize_name(name)


class ProjectList(_ProjectData):
    """Representation of an index server's project list response.

    Data is lazily validated.
    """

    def __init__(self, json_data: Mapping[str, object]) -> None:
        """Initialize from list JSON, reading the API version from its metadata."""
        super().__init__(json_data)

    # 1.0
    @functools.cached_property
    def projects(self) -> list[ProjectListDetails]:
        """The list of projects hosted by the index."""
        projects = self._json_data.get("projects")
        if not isinstance(projects, list):
            raise InvalidJSON("projects", "expected a list for 'projects'")
        if not all(isinstance(p, Mapping) for p in projects):
            raise InvalidJSON("projects", "expected mappings in 'projects'")
        return [ProjectListDetails(project, self.api_version) for project in projects]


def _append_url_suffix(url: str, suffix: str) -> str:
    parsed_url = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(
        (
            parsed_url.scheme,
            parsed_url.netloc,
            parsed_url.path + suffix,
            parsed_url.query,
            "",
        )
    )


class ProjectDetailsFile(_ProjectData):
    """Representation of a project detail's file JSON response.

    Data is lazily validated.
    """

    _base_url: str | None

    def __init__(
        self, base_url: str | None, json_data: Mapping[str, object], api_version: str
    ) -> None:
        """Initialize from file data, its base URL, and the project's API version."""
        self._base_url = base_url
        super().__init__(json_data, api_version)

    # 1.0
    @functools.cached_property
    def filename(self) -> str:
        """The filename of the file."""
        if (name := self._get_value("filename", str)) is None:
            raise InvalidJSON("filename", "missing 'filename'")
        return name

    # 1.0
    @functools.cached_property
    def url(self) -> str:
        """The URL for the file, resolved against the base URL if available."""
        if (url := self._get_value("url", str)) is None:
            raise InvalidJSON("url", "missing 'url'")
        if self._base_url and not url.startswith(("http://", "https://", "file://")):
            url = urllib.parse.urljoin(self._base_url, url)
        return url

    # 1.0
    @functools.cached_property
    def hashes(self) -> dict[str, str]:
        """The hashes of the file.

        The keys are for the hash algorithm and are lowercased. The values
        are the hash values.
        """
        raw_hashes = self._get_mapping("hashes")
        if raw_hashes is None:
            raise InvalidJSON("hashes", "missing 'hashes'")
        return {k.lower(): v for k, v in raw_hashes.items()}

    # 1.0
    @functools.cached_property
    def requires_python(self) -> specifiers.SpecifierSet | None:
        """The Python version requirement."""
        if raw := self._get_value("requires-python", str):
            try:
                return specifiers.SpecifierSet(raw)
            except specifiers.InvalidSpecifier as exc:
                raise InvalidData("requires-python is malformed") from exc
        return None

    # 1.0
    @functools.cached_property
    def gpg_sig(self) -> str | None:
        """The URL for the GPG signature."""
        if not self._get_value("gpg-sig", bool):
            return None
        return _append_url_suffix(self.url, ".asc")

    # 1.0
    @functools.cached_property
    def yanked(self) -> tuple[bool, str]:
        """The yanked status of the file.

        Returns two-item tuple of whether the file is yanked and the reason.
        If the file is yanked but there is no given reason, the empty string is used.
        """
        yanked = self._json_data.get("yanked")
        if yanked is None:
            return False, ""
        elif isinstance(yanked, str):
            return True, yanked
        elif isinstance(yanked, bool):
            return yanked, ""
        raise InvalidJSON(
            "yanked", f"Expected 'yanked' to be bool or str, not {type(yanked)!r}"
        )

    # 1.0 as dist-info-metadata; renamed to core-metadata by PEP 714.
    @functools.cached_property
    def core_metadata(self) -> tuple[str | None, dict[str, str]]:
        """The metadata for the file.

        Returns a tuple of the URL for the metadata file and hashes for the
        file. If there is no metadata specified to exist outside of the file,
        the URL will be ``None``. The hashes dictionary has its keys as
        lowercased hash algorithms and values as the hashes.
        """
        metadata_key = "core-metadata"
        metadata = self._json_data.get(metadata_key)
        if metadata is None:
            metadata_key = "dist-info-metadata"
            metadata = self._json_data.get(metadata_key)
            if metadata is None:
                return None, {}

        if not isinstance(metadata, (bool, Mapping)):
            raise InvalidJSON(
                metadata_key,
                f"Expected {metadata_key!r} to be a bool or a mapping of hashes",
            )
        if not metadata:
            return None, {}

        hashes: dict[str, str] = {}
        if isinstance(metadata, Mapping):
            if not all(
                isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
            ):
                raise InvalidJSON(
                    metadata_key,
                    f"Expected a mapping of str keys and values for {metadata_key!r}",
                )
            hashes = {k.lower(): v for k, v in metadata.items()}
        return _append_url_suffix(self.url, ".metadata"), hashes

    # 1.1
    @functools.cached_property
    def size(self) -> int | None:
        """The size of the file.

        Raises :exc:`InvalidData` if the size is negative.
        """
        if (size := self._get_value("size", int)) is None:
            return None
        if size < 0:
            raise InvalidData("Expected 'size' to be non-negative")
        return size

    # 1.1
    @functools.cached_property
    def upload_time(self) -> datetime.datetime | None:
        """The UTC upload time of the file.

        If the format does not match "%Y-%m-%dT%H:%M:%S.%fZ" or
        "%Y-%m-%dT%H:%M:%SZ", :exc:`InvalidData` is raised.
        """
        if (raw_datetime := self._get_value("upload-time", str)) is None:
            return None
        elif len(raw_datetime) < len("yyyy-mm-ddThh:mm:ssZ") or len(raw_datetime) > len(
            "yyyy-mm-ddThh:mm:ss.ffffffZ"
        ):
            raise InvalidData("Invalid upload-time string length")

        if "." in raw_datetime:
            datetime_format = "%Y-%m-%dT%H:%M:%S.%fZ"
        else:
            datetime_format = "%Y-%m-%dT%H:%M:%SZ"
        try:
            return datetime.datetime.strptime(raw_datetime, datetime_format).replace(
                tzinfo=datetime.timezone.utc
            )
        except ValueError as exc:
            raise InvalidData("Invalid upload-time format") from exc

    # 1.3
    @functools.cached_property
    def provenance(self) -> str | None:
        """The URL to provenance information about the file."""
        return self._get_value("provenance", str)


class ProjectStatus(enum.Enum):
    """The status of a project."""

    ACTIVE = "active"
    ARCHIVED = "archived"
    QUARANTINED = "quarantined"
    DEPRECATED = "deprecated"


class ProjectDetailsStatus(_ProjectData):
    """Information about the status of a project.

    Data is lazily validated.
    """

    def __init__(self, json_data: Mapping[str, object], api_version: str) -> None:
        """Initialize from status data and the containing project's API version."""
        super().__init__(json_data, api_version)

    # 1.4
    @functools.cached_property
    def status(self) -> ProjectStatus:
        """The reported status, defaulting to :class:`ProjectStatus`.ACTIVE."""
        if (status := self._get_value("status", str)) is None:
            return ProjectStatus.ACTIVE
        try:
            return ProjectStatus(status)
        except ValueError as exc:
            raise InvalidData("Invalid status") from exc

    # 1.4
    @functools.cached_property
    def reason(self) -> str | None:
        """The reported reason for the status, if provided."""
        return self._get_value("reason", str)


class ProjectDetails(_ProjectData):
    """Representation of a project's details response.

    Data is lazily validated.
    """

    _url: str | None

    def __init__(self, url: str | None, json_data: Mapping[str, object]) -> None:
        """Initialize from project JSON and an optional file URL base.

        The API version is read from the JSON metadata.
        """
        self._url = url
        super().__init__(json_data)

    # 1.0
    @functools.cached_property
    def name(self) -> NormalizedName:
        """The name of the project."""
        if (name := self._get_value("name", str)) is None:
            raise InvalidJSON("name", "Missing 'name'")
        return utils.canonicalize_name(name)

    # 1.0
    @functools.cached_property
    def files(self) -> Collection[ProjectDetailsFile]:
        """The distribution files available for the project."""
        if (files := self._json_data.get("files")) is None:
            raise InvalidJSON("files", "Missing 'files'")
        if not isinstance(files, list):
            raise InvalidJSON("files", "'files' is not a list")
        if not all(isinstance(f, Mapping) for f in files):
            raise InvalidJSON("files", "Expected all values in 'files' to be mappings")
        return [ProjectDetailsFile(self._url, f, self.api_version) for f in files]

    # 1.1
    @functools.cached_property
    def versions(self) -> frozenset[version.Version]:
        """Available versions for the project.

        If the response does not contain a precalculated list, it will be
        inferred from the filenames in :attr:`files`.
        """
        if (raw_versions := self._get_list("versions", str)) is not None:
            try:
                return frozenset(map(version.Version, raw_versions))
            except version.InvalidVersion as exc:
                raise InvalidData("Invalid version from 'versions'") from exc

        versions: set[version.Version] = set()
        for file_details in self.files:
            filename = file_details.filename
            stem, _, suffix = filename.rpartition(".")
            match suffix:
                case "whl":
                    _, file_version, _ = stem.split("-", maxsplit=2)
                case "gz":
                    stem = stem.removesuffix(".tar")
                    _, _, file_version = stem.rpartition("-")
                case "zip":
                    _, _, file_version = stem.rpartition("-")
                case _:
                    raise InvalidData(f"Unknown file suffix {suffix!r}")
            try:
                versions.add(version.Version(file_version))
            except version.InvalidVersion as exc:
                raise InvalidData(f"Invalid version from filename {filename}") from exc
        return frozenset(versions)

    # 1.4
    @functools.cached_property
    def project_status(self) -> ProjectDetailsStatus:
        """Information about the current status of the project."""
        raw_project_status = self._json_data.get("project-status")
        if raw_project_status is None:
            raw_project_status = {}
        if not isinstance(raw_project_status, Mapping):
            raise InvalidJSON(
                "project-status", "expected a mapping for 'project-status'"
            )
        return ProjectDetailsStatus(raw_project_status, self.api_version)


class _ProjectMetaHTMLParser(html.parser.HTMLParser):
    api_version: str = "1.0"
    data: str

    def __init__(self) -> None:
        super().__init__()
        self.data = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.data = ""
        elif tag == "meta":
            attributes = dict(attrs)
            if (name := attributes.get("name")) and name.startswith("pypi:"):
                self._handle_pypi_meta(name, attributes.get("content"))

    def _handle_pypi_meta(self, name: str, content: str | None) -> None:
        if name == "pypi:repository-version":
            if content is None:
                raise InvalidHTMLAttributeValue("meta", "content", content)
            self.api_version = content

    def handle_data(self, data: str) -> None:
        self.data += data


class _ProjectListHTMLParser(_ProjectMetaHTMLParser):
    names: list[str]

    def __init__(self) -> None:
        super().__init__()
        self.names = []
        self._has_href = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        if tag == "a":
            self._has_href = any(attr == "href" and value for attr, value in attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            if self._has_href and (data := self.data.strip()):
                self.names.append(data)
            self.data = ""
            self._has_href = False


def _parse_content_type(content_type: str) -> email.message.EmailMessage:
    """Parse the content type without discarding parameters such as charset."""
    message = email.message.EmailMessage()
    message["Content-Type"] = content_type
    return message


def is_supported_content_type(content_type: str) -> bool:
    """Check if the content type is valid for an index server response."""
    cleaned = _parse_content_type(content_type).get_content_type()
    return cleaned == ACCEPT_JSON_V1 or cleaned in ACCEPT_HTML_VALUES


def _load_json(data: str | bytes) -> dict[str, object]:
    result: object = json.loads(data)
    if not isinstance(result, dict):
        raise InvalidJSON("", f"expected a dict from JSON, got {type(result).__name__}")
    return result


def _decode_html(data: str | bytes, content_type: email.message.EmailMessage) -> str:
    if isinstance(data, bytes):
        return data.decode(content_type.get_content_charset() or "utf-8")
    return data


def parse_list(content_type: str, data: str | bytes) -> ProjectList:
    """Parse the project list based on the specified content type.

    If the content type is :data:`ACCEPT_JSON_V1` then the data is deserialized
    as JSON. If the content type is from :data:`ACCEPT_HTML` then the HTML is
    parsed into the same representation. All other content types raise
    :exc:`InvalidContentType`.

    *data* can be text or bytes. HTML bytes are decoded using the charset
    in *content_type*, or UTF-8 if no charset is specified.

    The API version is checked when parsing. Project names are validated and
    normalized when accessed on individual :class:`ProjectListDetails` objects.
    """
    header = _parse_content_type(content_type)
    cleaned_content_type = header.get_content_type()
    if cleaned_content_type == ACCEPT_JSON_V1:
        return ProjectList(_load_json(data))
    if cleaned_content_type not in ACCEPT_HTML_VALUES:
        raise InvalidContentType(content_type)
    with contextlib.closing(_ProjectListHTMLParser()) as parser:
        parser.feed(_decode_html(data, header))
    return ProjectList(
        {
            "meta": {"api-version": parser.api_version},
            "projects": [{"name": name} for name in parser.names],
        }
    )


class _ProjectDetailsHTMLParser(_ProjectMetaHTMLParser):
    files: list[dict[str, object]]
    current_file: dict[str, object]
    project_status: dict[str, str]
    base_url: str | None = None

    def __init__(self) -> None:
        super().__init__()
        self.files = []
        self.current_file = self._new_file()
        self.project_status = {}

    @staticmethod
    def _new_file() -> dict[str, object]:
        return {"url": "", "hashes": {}}

    def _handle_pypi_meta(self, name: str, content: str | None) -> None:
        match name:
            case "pypi:project-status":
                if content is None:
                    raise InvalidHTMLAttributeValue("meta", "content", content)
                self.project_status["status"] = content.lower()
            case "pypi:project-status-reason":
                if content is None:
                    raise InvalidHTMLAttributeValue("meta", "content", content)
                self.project_status["reason"] = content
            case _:
                super()._handle_pypi_meta(name, content)

    @staticmethod
    def _parse_hashes(href: str) -> dict[str, str]:
        _, fragment = urllib.parse.urldefrag(href)
        hashes: dict[str, str] = {}
        for item in fragment.split("&"):
            key, _, value = item.partition("=")
            if not (key and value) or "=" in value:
                continue
            hash_algo = key.lower()
            if hash_algo in hashlib.algorithms_available:
                hashes[hash_algo] = value
        return hashes

    @staticmethod
    def _parse_metadata(attr: str, value: str | None) -> dict[str, str] | bool:
        if not value or value == "true":
            return True
        hash_algo, _, hash_value = value.partition("=")
        if not hash_algo or not hash_value:
            raise InvalidHTMLAttributeValue("a", attr, value)
        return {hash_algo: hash_value}

    @staticmethod
    def _parse_gpg_sig(value: str | None) -> bool:
        match value:
            case "true":
                return True
            case "false":
                return False
            case _:
                raise InvalidHTMLAttributeValue("a", "data-gpg-sig", value)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        if tag == "a":
            self.current_file = self._new_file()
            for attr, value in attrs:
                match attr:
                    case "href" if value:
                        self.current_file["url"] = value
                        self.current_file["hashes"] = self._parse_hashes(value)
                    case "data-requires-python":
                        self.current_file["requires-python"] = value or ""
                    case "data-yanked":
                        self.current_file["yanked"] = value or True
                    case "data-core-metadata" | "data-dist-info-metadata":
                        self.current_file[attr.removeprefix("data-")] = (
                            self._parse_metadata(attr, value)
                        )
                    case "data-gpg-sig":
                        self.current_file["gpg-sig"] = self._parse_gpg_sig(value)
                    case "data-provenance":
                        if value is None:
                            raise InvalidHTMLAttributeValue("a", attr, value)
                        self.current_file["provenance"] = value
        elif tag == "base" and self.base_url is None:
            for attr, value in attrs:
                if attr == "href":
                    self.base_url = value or ""
                    break

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            if self.current_file["url"]:
                self.current_file["filename"] = self.data.strip()
                self.files.append(self.current_file)
            self.data = ""
            self.current_file = self._new_file()


def _project_name_from_url(url: str) -> str:
    path = urllib.parse.urlsplit(url).path
    return path.removesuffix("/").rpartition("/")[-1]


def parse_details(
    content_type: str,
    data: str | bytes,
    *,
    name: str | None = None,
    request_url: str | None = None,
) -> ProjectDetails:
    """Parse the project details response from an index server based on *content_type*.

    Either *name* or *request_url* must be provided in order to have the
    project name for an HTML response. If only *request_url* is provided, the
    last portion of the URL is used for the project name. JSON responses
    supply their own name, so neither argument is required for JSON.

    If the content type is :data:`ACCEPT_JSON_V1` then the data is deserialized
    as JSON. If the content type is from :data:`ACCEPT_HTML` then the HTML is
    parsed into the same representation. All other content types raise
    :exc:`InvalidContentType`.

    *data* can be text or bytes. HTML bytes are decoded using the charset
    in *content_type*, or UTF-8 if no charset is specified.

    HTML attributes are converted during parsing; malformed attributes may
    raise :exc:`InvalidHTMLAttributeValue`. Non-standard but unambiguous
    values, such as a bare ``data-core-metadata`` attribute, are accepted.
    The API version is checked upfront. The returned :class:`ProjectDetails`
    validates field types and normalizes values when accessed.
    Relative file URLs are resolved against the HTML ``<base>`` URL if present,
    or *request_url* otherwise. A relative HTML ``<base>`` URL is itself
    resolved against *request_url* when provided.
    """
    header = _parse_content_type(content_type)
    cleaned_content_type = header.get_content_type()
    if cleaned_content_type == ACCEPT_JSON_V1:
        return ProjectDetails(request_url, _load_json(data))
    if cleaned_content_type not in ACCEPT_HTML_VALUES:
        raise InvalidContentType(content_type)
    if not name and not request_url:
        raise TypeError("expected either 'name' or 'request_url' for an HTML response")
    with contextlib.closing(_ProjectDetailsHTMLParser()) as parser:
        parser.feed(_decode_html(data, header))
    if not name:
        assert request_url is not None
        name = _project_name_from_url(request_url)

    base_url = request_url
    if parser.base_url:
        base_url = parser.base_url
        if request_url:
            base_url = urllib.parse.urljoin(request_url, base_url)

    return ProjectDetails(
        base_url,
        {
            "meta": {"api-version": parser.api_version},
            "name": name,
            "files": parser.files,
            "project-status": parser.project_status,
        },
    )

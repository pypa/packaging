import datetime
import json

import pytest

import packaging.index as index
from packaging import specifiers, utils, version

HTML_CONTENT_TYPE = index.ACCEPT_HTML_VALUES[0]


def _first_file(details: index.ProjectDetails) -> index.ProjectDetailsFile:
    return next(iter(details.files))


class TestProjectList:
    def test_api_version_and_projects(self) -> None:
        project_list = index.ProjectList(
            {
                "meta": {"api-version": "1.4"},
                "projects": [{"name": "Frob"}, {"name": "Spam_Spam"}],
            }
        )

        assert project_list.api_version == "1.4"
        assert all(
            isinstance(p, index.ProjectListDetails) for p in project_list.projects
        )
        assert [project.name for project in project_list.projects] == [
            utils.canonicalize_name("Frob"),
            utils.canonicalize_name("Spam_Spam"),
        ]

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            ({}, "missing 'meta'"),
            ({"meta": []}, "expected 'meta' to be a mapping"),
            ({"meta": {}}, "missing 'api-version'"),
            ({"meta": {"api-version": 1}}, "expected 'api-version' to be a str"),
        ],
    )
    def test_invalid_api_version_data(
        self, data: dict[str, object], message: str
    ) -> None:
        with pytest.raises(index.InvalidJSON, match=message):
            index.ProjectList(data)

    def test_unsupported_api_version(self) -> None:
        with pytest.raises(index.InvalidData, match="unsupported"):
            index.ProjectList({"meta": {"api-version": "2.0"}})

    @pytest.mark.parametrize("projects", [None, "not a list", ["not a mapping"]])
    def test_invalid_projects(self, projects: object) -> None:
        project_list = index.ProjectList(
            {"meta": {"api-version": "1.0"}, "projects": projects}
        )
        with pytest.raises(index.InvalidJSON, match="projects"):
            _ = project_list.projects

    def test_missing_projects(self) -> None:
        project_list = index.ProjectList({"meta": {"api-version": "1.0"}})
        with pytest.raises(index.InvalidJSON, match="projects"):
            _ = project_list.projects


class TestProjectListDetails:
    def test_name_is_normalized(self) -> None:
        detail = index.ProjectListDetails({"name": "Spam_Spam"}, "1.0")
        assert detail.api_version == "1.0"
        assert detail.name == utils.canonicalize_name("Spam_Spam")

    @pytest.mark.parametrize("data", [{}, {"name": 42}])
    def test_invalid_name(self, data: dict[str, object]) -> None:
        detail = index.ProjectListDetails(data, "1.0")
        with pytest.raises(index.InvalidJSON, match="name"):
            _ = detail.name


class TestProjectDetailsFile:
    def test_basic_fields(self) -> None:
        file_detail = index.ProjectDetailsFile(
            "https://example.com/simple/spam/",
            {
                "filename": "spam-1.0.tar.gz",
                "url": "spam-1.0.tar.gz",
                "hashes": {"SHA256": "abcd"},
                "requires-python": ">=3.10",
                "provenance": "https://example.com/provenance",
            },
            "1.4",
        )

        assert file_detail.api_version == "1.4"
        assert file_detail.filename == "spam-1.0.tar.gz"
        assert file_detail.url == "https://example.com/simple/spam/spam-1.0.tar.gz"
        assert file_detail.hashes == {"sha256": "abcd"}
        assert file_detail.requires_python == specifiers.SpecifierSet(">=3.10")
        assert file_detail.provenance == "https://example.com/provenance"

    @pytest.mark.parametrize(
        ("key", "value"),
        [("filename", None), ("filename", 1), ("url", None), ("url", 1)],
    )
    def test_invalid_required_string(self, key: str, value: object) -> None:
        file_detail = index.ProjectDetailsFile(None, {key: value}, "1.0")
        with pytest.raises(index.InvalidJSON, match=key):
            getattr(file_detail, key)

    def test_url_schemes_and_relative_urls(self) -> None:
        def file_url(url: str, base_url: str | None) -> str:
            detail = index.ProjectDetailsFile(
                base_url, {"filename": "file", "url": url}, "1.0"
            )
            return detail.url

        assert file_url("https://example.com/file", "https://ignored/") == (
            "https://example.com/file"
        )
        assert file_url("file:///tmp/file", "https://ignored/") == "file:///tmp/file"
        assert file_url("relative.whl", None) == "relative.whl"
        assert file_url("relative.whl", "https://example.com/simple/") == (
            "https://example.com/simple/relative.whl"
        )

    @pytest.mark.parametrize("hashes", [None, [], {"sha256": 123}, {1: "abcd"}])
    def test_invalid_hashes(self, hashes: object) -> None:
        file_detail = index.ProjectDetailsFile(None, {"hashes": hashes}, "1.0")
        with pytest.raises(index.InvalidJSON, match="hashes"):
            _ = file_detail.hashes

    def test_missing_hashes(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {}, "1.0")
        with pytest.raises(index.InvalidJSON, match="hashes"):
            _ = file_detail.hashes

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(None, None), ("", None), (">=3.10", specifiers.SpecifierSet(">=3.10"))],
    )
    def test_requires_python(self, raw: str | None, expected: object) -> None:
        file_detail = index.ProjectDetailsFile(None, {"requires-python": raw}, "1.0")
        assert file_detail.requires_python == expected

    @pytest.mark.parametrize("raw", [12, "invalid"])
    def test_invalid_requires_python_type_or_value(self, raw: object) -> None:
        file_detail = index.ProjectDetailsFile(None, {"requires-python": raw}, "1.0")
        exception = index.InvalidJSON if isinstance(raw, int) else index.InvalidData
        with pytest.raises(exception):
            _ = file_detail.requires_python

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (None, None),
            (False, None),
            (True, "https://example.com/file.whl.asc?download=1"),
        ],
    )
    def test_gpg_signature(self, raw: bool | None, expected: str | None) -> None:
        file_detail = index.ProjectDetailsFile(
            None,
            {
                "filename": "file.whl",
                "url": "https://example.com/file.whl?download=1#fragment",
                "gpg-sig": raw,
            },
            "1.0",
        )
        assert file_detail.gpg_sig == expected

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (None, (False, "")),
            (False, (False, "")),
            (True, (True, "")),
            ("bad", (True, "bad")),
        ],
    )
    def test_yanked(self, raw: object, expected: tuple[bool, str]) -> None:
        file_detail = index.ProjectDetailsFile(None, {"yanked": raw}, "1.0")
        assert file_detail.yanked == expected

    def test_invalid_yanked(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {"yanked": 1}, "1.0")
        with pytest.raises(index.InvalidJSON, match="yanked"):
            _ = file_detail.yanked

    @pytest.mark.parametrize(
        ("fields", "expected"),
        [
            ({}, (None, {})),
            ({"core-metadata": False}, (None, {})),
            (
                {"core-metadata": True},
                ("https://example.com/file.whl.metadata?download=1", {}),
            ),
            (
                {"dist-info-metadata": {"SHA256": "abcd"}},
                (
                    "https://example.com/file.whl.metadata?download=1",
                    {"sha256": "abcd"},
                ),
            ),
            (
                {"core-metadata": True, "dist-info-metadata": False},
                ("https://example.com/file.whl.metadata?download=1", {}),
            ),
        ],
    )
    def test_core_metadata(
        self, fields: dict[str, object], expected: tuple[str | None, dict[str, str]]
    ) -> None:
        file_detail = index.ProjectDetailsFile(
            None,
            {
                "filename": "file.whl",
                "url": "https://example.com/file.whl?download=1#fragment",
                **fields,
            },
            "1.0",
        )
        assert file_detail.core_metadata == expected

    @pytest.mark.parametrize("metadata", ["invalid", {"sha256": 1}, {1: "abcd"}])
    def test_invalid_core_metadata(self, metadata: object) -> None:
        file_detail = index.ProjectDetailsFile(None, {"core-metadata": metadata}, "1.0")
        with pytest.raises(index.InvalidJSON, match="core-metadata"):
            _ = file_detail.core_metadata

    @pytest.mark.parametrize(("raw", "expected"), [(None, None), (0, 0), (12, 12)])
    def test_size(self, raw: int | None, expected: int | None) -> None:
        file_detail = index.ProjectDetailsFile(None, {"size": raw}, "1.1")
        assert file_detail.size == expected

    def test_negative_size(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {"size": -1}, "1.1")
        with pytest.raises(index.InvalidData, match="non-negative"):
            _ = file_detail.size

    def test_invalid_size_type(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {"size": "12"}, "1.1")
        with pytest.raises(index.InvalidJSON, match="size"):
            _ = file_detail.size

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (None, None),
            (
                "2026-12-18T12:34:56Z",
                datetime.datetime(
                    2026, 12, 18, 12, 34, 56, tzinfo=datetime.timezone.utc
                ),
            ),
            (
                "2026-12-18T12:34:56.123456Z",
                datetime.datetime(
                    2026, 12, 18, 12, 34, 56, 123456, tzinfo=datetime.timezone.utc
                ),
            ),
        ],
    )
    def test_upload_time(
        self, raw: str | None, expected: datetime.datetime | None
    ) -> None:
        file_detail = index.ProjectDetailsFile(None, {"upload-time": raw}, "1.1")
        assert file_detail.upload_time == expected

    def test_upload_time_available_on_api_1_0(self) -> None:
        file_detail = index.ProjectDetailsFile(
            None, {"upload-time": "2026-12-18T12:34:56Z"}, "1.0"
        )
        assert file_detail.upload_time == datetime.datetime(
            2026, 12, 18, 12, 34, 56, tzinfo=datetime.timezone.utc
        )

    @pytest.mark.parametrize("raw", ["short", "2026-12-18T12:34:56.1234567Z"])
    def test_invalid_upload_time_length(self, raw: str) -> None:
        file_detail = index.ProjectDetailsFile(None, {"upload-time": raw}, "1.1")
        with pytest.raises(index.InvalidData, match="length"):
            _ = file_detail.upload_time

    def test_invalid_upload_time_format(self) -> None:
        file_detail = index.ProjectDetailsFile(
            None, {"upload-time": "2026-99-18T12:34:56Z"}, "1.1"
        )
        with pytest.raises(index.InvalidData, match="format"):
            _ = file_detail.upload_time

    def test_invalid_upload_time_type(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {"upload-time": 1}, "1.1")
        with pytest.raises(index.InvalidJSON, match="upload-time"):
            _ = file_detail.upload_time

    def test_invalid_provenance_type(self) -> None:
        file_detail = index.ProjectDetailsFile(None, {"provenance": 1}, "1.3")
        with pytest.raises(index.InvalidJSON, match="provenance"):
            _ = file_detail.provenance


class TestProjectDetailsStatus:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ({}, index.ProjectStatus.ACTIVE),
            ({"status": "active"}, index.ProjectStatus.ACTIVE),
            ({"status": "archived"}, index.ProjectStatus.ARCHIVED),
            ({"status": "quarantined"}, index.ProjectStatus.QUARANTINED),
            ({"status": "deprecated"}, index.ProjectStatus.DEPRECATED),
        ],
    )
    def test_status(
        self, raw: dict[str, object], expected: index.ProjectStatus
    ) -> None:
        status = index.ProjectDetailsStatus(raw, "1.4")
        assert status.api_version == "1.4"
        assert status.status is expected

    @pytest.mark.parametrize("raw", [{"status": 1}, {"status": "unknown"}])
    def test_invalid_status(self, raw: dict[str, object]) -> None:
        status = index.ProjectDetailsStatus(raw, "1.4")
        exception = (
            index.InvalidJSON if isinstance(raw["status"], int) else index.InvalidData
        )
        with pytest.raises(exception):
            _ = status.status

    @pytest.mark.parametrize(("raw", "expected"), [(None, None), ("reason", "reason")])
    def test_reason(self, raw: str | None, expected: str | None) -> None:
        status = index.ProjectDetailsStatus({"reason": raw}, "1.4")
        assert status.reason == expected

    def test_invalid_reason_type(self) -> None:
        status = index.ProjectDetailsStatus({"reason": 1}, "1.4")
        with pytest.raises(index.InvalidJSON, match="reason"):
            _ = status.reason


class TestProjectDetails:
    def test_name_files_and_status(self) -> None:
        details = index.ProjectDetails(
            None,
            {
                "meta": {"api-version": "1.4"},
                "name": "Spam_Spam",
                "files": [{"filename": "spam-1.0.tar.gz", "url": "file.tar.gz"}],
                "project-status": {"status": "archived", "reason": "old"},
            },
        )

        assert details.name == utils.canonicalize_name("Spam_Spam")
        assert len(details.files) == 1
        assert isinstance(_first_file(details), index.ProjectDetailsFile)
        assert details.project_status.status is index.ProjectStatus.ARCHIVED
        assert details.project_status.reason == "old"

    @pytest.mark.parametrize("data", [{}, {"name": 1}])
    def test_invalid_name(self, data: dict[str, object]) -> None:
        details = index.ProjectDetails(None, {"meta": {"api-version": "1.0"}, **data})
        with pytest.raises(index.InvalidJSON, match="name"):
            _ = details.name

    @pytest.mark.parametrize("files", [None, "not a list", [1]])
    def test_invalid_files(self, files: object) -> None:
        details = index.ProjectDetails(
            None, {"meta": {"api-version": "1.0"}, "files": files}
        )
        with pytest.raises(index.InvalidJSON, match="files"):
            _ = details.files

    @pytest.mark.parametrize(
        ("raw_versions", "expected"),
        [
            (["1.0", "2.0"], {version.Version("1.0"), version.Version("2.0")}),
            ([], set()),
        ],
    )
    def test_explicit_versions(
        self, raw_versions: list[str], expected: set[version.Version]
    ) -> None:
        details = index.ProjectDetails(
            None,
            {"meta": {"api-version": "1.1"}, "files": [], "versions": raw_versions},
        )
        assert details.versions == frozenset(expected)

    @pytest.mark.parametrize("raw_versions", [1, [1]])
    def test_invalid_versions_type(self, raw_versions: object) -> None:
        details = index.ProjectDetails(
            None,
            {"meta": {"api-version": "1.1"}, "files": [], "versions": raw_versions},
        )
        with pytest.raises(index.InvalidJSON, match="versions"):
            _ = details.versions

    def test_invalid_explicit_version(self) -> None:
        details = index.ProjectDetails(
            None,
            {"meta": {"api-version": "1.1"}, "files": [], "versions": ["bad"]},
        )
        with pytest.raises(index.InvalidData, match="versions"):
            _ = details.versions

    @pytest.mark.parametrize(
        ("filename", "expected"),
        [
            ("spam-1.0-py3-none-any.whl", {version.Version("1.0")}),
            ("spam-2.0.tar.gz", {version.Version("2.0")}),
            ("spam-3.0.zip", {version.Version("3.0")}),
        ],
    )
    def test_versions_inferred_from_files(
        self, filename: str, expected: set[version.Version]
    ) -> None:
        details = index.ProjectDetails(
            None,
            {
                "meta": {"api-version": "1.1"},
                "files": [{"filename": filename, "url": "file"}],
            },
        )
        assert details.versions == frozenset(expected)

    @pytest.mark.parametrize(
        "filename", ["spam-1.0.exe", "spam-bad.tar.gz", "spam-bad.zip"]
    )
    def test_invalid_inferred_version(self, filename: str) -> None:
        details = index.ProjectDetails(
            None,
            {
                "meta": {"api-version": "1.1"},
                "files": [{"filename": filename, "url": "file"}],
            },
        )
        with pytest.raises(index.InvalidData):
            _ = details.versions

    def test_invalid_project_status(self) -> None:
        details = index.ProjectDetails(
            None,
            {"meta": {"api-version": "1.4"}, "files": [], "project-status": []},
        )
        with pytest.raises(index.InvalidJSON, match="project-status"):
            _ = details.project_status

    def test_project_status_defaults_when_missing(self) -> None:
        details = index.ProjectDetails(
            None, {"meta": {"api-version": "1.4"}, "files": []}
        )
        assert details.project_status.status is index.ProjectStatus.ACTIVE


class TestParseListJSON:
    @pytest.mark.parametrize(
        "content_type", [index.ACCEPT_JSON_V1, index.ACCEPT_JSON_V1 + ";charset=utf-8"]
    )
    def test_project_list(self, content_type: str) -> None:
        data = {
            "meta": {"api-version": "1.0"},
            "projects": [{"name": "Frob"}, {"name": "Spam_Spam_spam"}],
        }
        result = index.parse_list(content_type, json.dumps(data))

        assert isinstance(result, index.ProjectList)
        assert [project.name for project in result.projects] == [
            utils.canonicalize_name("Frob"),
            utils.canonicalize_name("Spam_Spam_spam"),
        ]

    def test_bytes(self) -> None:
        result = index.parse_list(
            index.ACCEPT_JSON_V1,
            b'{"meta": {"api-version": "1.0"}, "projects": []}',
        )
        assert result.projects == []

    def test_future_minor_api_version(self) -> None:
        result = index.parse_list(
            index.ACCEPT_JSON_V1,
            '{"meta": {"api-version": "1.5"}, "projects": []}',
        )
        assert result.api_version == "1.5"

    @pytest.mark.parametrize("data", ["[]", "null", '"text"'])
    def test_top_level_must_be_object(self, data: str) -> None:
        with pytest.raises(index.InvalidJSON, match="expected a dict"):
            index.parse_list(index.ACCEPT_JSON_V1, data)

    @pytest.mark.parametrize("content_type", ["application/json", "text/plain"])
    def test_invalid_content_type(self, content_type: str) -> None:
        with pytest.raises(index.InvalidContentType):
            index.parse_list(content_type, "{}")


class TestParseListHTML:
    @pytest.mark.parametrize("content_type", index.ACCEPT_HTML_VALUES)
    def test_projects_and_api_version(self, content_type: str) -> None:
        html = """
            <html><head><meta name="pypi:repository-version" content="1.4"></head>
            <body><a href="/Frob/">Frob</a><a href="/Spam_Spam/">Spam_Spam</a></body>
            </html>
        """
        result = index.parse_list(content_type, html)

        assert result.api_version == "1.4"
        assert [project.name for project in result.projects] == [
            utils.canonicalize_name("Frob"),
            utils.canonicalize_name("Spam_Spam"),
        ]

    def test_charset_decoding(self) -> None:
        project_name = "café"
        html = f'<a href="/{project_name}/">{project_name}</a>'
        result = index.parse_list(
            "text/html; charset=iso-8859-1", html.encode("iso-8859-1")
        )
        assert result.projects[0].name == utils.canonicalize_name(project_name)

    def test_anchors_without_nonempty_href_are_ignored(self) -> None:
        result = index.parse_list(
            HTML_CONTENT_TYPE,
            'Outside</a><a name="top">Top</a><a href="">Empty</a>'
            '<a href="/project/">project</a>',
        )
        assert [project.name for project in result.projects] == [
            utils.canonicalize_name("project")
        ]

    def test_data_whitespace_comments_and_extra_tags(self) -> None:
        html = """
            <a href="/frob/">
                <!-- ignored -->
                frob
            </a><br />
            <a href="/spam/">spam<!-- ignored -->spam</a>
            <a href="/empty/"></a>
        """
        result = index.parse_list(HTML_CONTENT_TYPE, html)
        assert [project.name for project in result.projects] == [
            utils.canonicalize_name("frob"),
            utils.canonicalize_name("spamspam"),
        ]

    @pytest.mark.parametrize(
        "meta",
        [
            '<meta name="pypi:not-real" content="boo">',
            '<meta name="pypi:not-real">',
        ],
    )
    def test_unknown_meta_is_ignored(self, meta: str) -> None:
        result = index.parse_list(
            HTML_CONTENT_TYPE,
            f'{meta}<a href="/frob/">frob</a>',
        )
        assert result.api_version == "1.0"
        assert result.projects[0].name == utils.canonicalize_name("frob")

    def test_meta_missing_content_is_invalid(self) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_list(
                HTML_CONTENT_TYPE, '<meta name="pypi:repository-version"><a>frob</a>'
            )

    def test_unsupported_api_version(self) -> None:
        with pytest.raises(index.InvalidData, match="unsupported"):
            index.parse_list(
                HTML_CONTENT_TYPE,
                '<meta name="pypi:repository-version" content="2.0">',
            )


class TestParseDetailsJSON:
    def test_project_details_and_request_url(self) -> None:
        data = {
            "meta": {"api-version": "1.4"},
            "name": "Spam_Spam",
            "files": [
                {
                    "filename": "spam-1.0.tar.gz",
                    "url": "spam-1.0.tar.gz",
                    "hashes": {"SHA256": "abcd"},
                }
            ],
        }
        result = index.parse_details(
            index.ACCEPT_JSON_V1,
            json.dumps(data),
            request_url="https://example.com/simple/Spam_Spam/",
        )

        assert isinstance(result, index.ProjectDetails)
        assert result.name == utils.canonicalize_name("Spam_Spam")
        file_detail = _first_file(result)
        assert file_detail.url == (
            "https://example.com/simple/Spam_Spam/spam-1.0.tar.gz"
        )
        assert file_detail.hashes == {"sha256": "abcd"}

    def test_bytes_without_optional_name(self) -> None:
        result = index.parse_details(
            index.ACCEPT_JSON_V1,
            b'{"meta": {"api-version": "1.0"}, "name": "spam", "files": []}',
        )
        assert result.name == utils.canonicalize_name("spam")
        assert result.files == []

    def test_future_minor_api_version_and_null_requires_python(self) -> None:
        result = index.parse_details(
            index.ACCEPT_JSON_V1,
            json.dumps(
                {
                    "meta": {"api-version": "1.5"},
                    "name": "spam",
                    "files": [
                        {
                            "filename": "spam.whl",
                            "url": "https://example.com/spam.whl",
                            "requires-python": None,
                        }
                    ],
                }
            ),
        )
        assert result.api_version == "1.5"
        assert _first_file(result).requires_python is None

    @pytest.mark.parametrize("data", ["[]", "null"])
    def test_top_level_must_be_object(self, data: str) -> None:
        with pytest.raises(index.InvalidJSON, match="expected a dict"):
            index.parse_details(index.ACCEPT_JSON_V1, data)

    def test_invalid_content_type(self) -> None:
        with pytest.raises(index.InvalidContentType):
            index.parse_details("application/json", "{}")


class TestParseDetailsHTML:
    def test_html_content_types_and_file(self) -> None:
        html = """
            <html><body>
            <a href="https://files.pythonhosted.org/spam/spam-1.0.tar.gz">
                spam-1.0.tar.gz
            </a>
            </body></html>
        """
        for content_type in [*index.ACCEPT_HTML_VALUES, "text/html; charset=utf-8"]:
            result = index.parse_details(content_type, html, name="spam")
            assert result.name == utils.canonicalize_name("spam")
            assert result.api_version == "1.0"
            file_detail = _first_file(result)
            assert file_detail.filename == "spam-1.0.tar.gz"
            assert file_detail.url == (
                "https://files.pythonhosted.org/spam/spam-1.0.tar.gz"
            )

    def test_bytes_and_future_minor_api_version(self) -> None:
        html = (
            b'<meta name="pypi:repository-version" content="1.5">'
            b'<a href="https://example.com/spam.whl">spam.whl</a>'
        )
        result = index.parse_details("text/html; charset=utf-8", html, name="spam")
        assert result.api_version == "1.5"
        assert _first_file(result).filename == "spam.whl"

    @pytest.mark.parametrize(
        "request_url",
        [
            "https://pypi.org/simple/spam-spam/",
            "https://pypi.irg/simple/spam-spam",
            "https://pypi.irg/simple/spAm_Spam",
        ],
    )
    def test_name_inferred_from_request_url(self, request_url: str) -> None:
        result = index.parse_details(HTML_CONTENT_TYPE, "", request_url=request_url)
        assert result.name == utils.canonicalize_name("spam-spam")

    def test_empty_name_uses_request_url(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            "",
            name="",
            request_url="https://example.com/simple/spam/",
        )
        assert result.name == utils.canonicalize_name("spam")

    @pytest.mark.parametrize(
        ("meta", "expected"),
        [
            ("", "1.0"),
            ('<meta name="pypi:repository-version" content="1.4">', "1.4"),
            ('<meta content="1.4">', "1.0"),
        ],
    )
    def test_repository_meta(self, meta: str, expected: str) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE, f"<html>{meta}</html>", name="spam"
        )
        assert result.api_version == expected

    @pytest.mark.parametrize(
        "meta",
        [
            '<meta name="pypi:not-real" content="boo">',
            '<meta name="pypi:not-real">',
        ],
    )
    def test_unknown_meta_is_ignored(self, meta: str) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'{meta}<a href="https://example.com/file.whl">file.whl</a>',
            name="spam",
        )
        assert result.api_version == "1.0"
        assert _first_file(result).filename == "file.whl"

    def test_meta_missing_content_is_invalid(self) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_details(
                HTML_CONTENT_TYPE,
                '<meta name="pypi:repository-version"><a>file.whl</a>',
                name="spam",
            )

    def test_unsupported_api_version(self) -> None:
        with pytest.raises(index.InvalidData, match="unsupported"):
            index.parse_details(
                HTML_CONTENT_TYPE,
                '<meta name="pypi:repository-version" content="2.0">',
                name="spam",
            )

    @pytest.mark.parametrize(
        ("fragment", "hashes"),
        [
            ("sha256=abcd1234", {"sha256": "abcd1234"}),
            ("SHA256=abcd1234", {"sha256": "abcd1234"}),
            ("subdir=spam&sha256=abcd1234", {"sha256": "abcd1234"}),
            ("sha256=abcd1234&subdir=spam", {"sha256": "abcd1234"}),
            ("sha256==abcd1234", {}),
            ("sha256=", {}),
            ("egg=spam", {}),
        ],
    )
    def test_hashes(self, fragment: str, hashes: dict[str, str]) -> None:
        url = f"https://example.com/spam-1.0.tar.gz#{fragment}"
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="{url}">spam-1.0.tar.gz</a>',
            name="spam",
        )
        file_detail = _first_file(result)
        assert file_detail.url == url
        assert file_detail.hashes == hashes

    @pytest.mark.parametrize(
        ("attr", "expected"),
        [
            ("data-core-metadata", ("https://example.com/spam.whl.metadata", {})),
            (
                'data-core-metadata="sha256=abcd"',
                ("https://example.com/spam.whl.metadata", {"sha256": "abcd"}),
            ),
            (
                'data-dist-info-metadata="SHA256=abcd"',
                ("https://example.com/spam.whl.metadata", {"sha256": "abcd"}),
            ),
        ],
    )
    def test_metadata_attributes(
        self, attr: str, expected: tuple[str | None, dict[str, str]]
    ) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="https://example.com/spam.whl" {attr}>spam.whl</a>',
            name="spam",
        )
        assert _first_file(result).core_metadata == expected

    @pytest.mark.parametrize(
        "attr",
        [
            'data-core-metadata="sha256="',
            'data-core-metadata="=abcd"',
            'data-core-metadata="false"',
        ],
    )
    def test_invalid_metadata_attributes(self, attr: str) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_details(
                HTML_CONTENT_TYPE,
                f'<a href="https://example.com/spam.whl" {attr}>spam.whl</a>',
                name="spam",
            )

    @pytest.mark.parametrize(("raw", "expected"), [("true", True), ("false", False)])
    def test_gpg_signature(self, raw: str, expected: bool) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="https://example.com/spam.whl" data-gpg-sig="{raw}">spam.whl</a>',
            name="spam",
        )
        if expected:
            assert _first_file(result).gpg_sig == "https://example.com/spam.whl.asc"
        else:
            assert _first_file(result).gpg_sig is None

    @pytest.mark.parametrize("attr", ["data-gpg-sig", 'data-gpg-sig="maybe"'])
    def test_invalid_gpg_signature(self, attr: str) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_details(
                HTML_CONTENT_TYPE,
                f'<a href="https://example.com/spam.whl" {attr}>spam.whl</a>',
                name="spam",
            )

    @pytest.mark.parametrize(
        ("attribute", "expected"),
        [
            ('data-requires-python="&gt;=3"', specifiers.SpecifierSet(">=3")),
            ("data-requires-python", None),
        ],
    )
    def test_requires_python(self, attribute: str, expected: object) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="https://example.com/spam.whl" {attribute}>spam.whl</a>',
            name="spam",
        )
        assert _first_file(result).requires_python == expected

    @pytest.mark.parametrize(
        ("attribute", "expected"),
        [
            ("data-yanked", (True, "")),
            ('data-yanked=""', (True, "")),
            ('data-yanked="reason"', (True, "reason")),
        ],
    )
    def test_yanked(self, attribute: str, expected: tuple[bool, str]) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="https://example.com/spam.whl" {attribute}>spam.whl</a>',
            name="spam",
        )
        assert _first_file(result).yanked == expected

    def test_provenance(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<a href="https://example.com/spam.whl" '
            'data-provenance="https://example.com/provenance">spam.whl</a>',
            name="spam",
        )
        assert _first_file(result).provenance == "https://example.com/provenance"

    def test_anchors_without_nonempty_href_are_ignored(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            'Outside</a><a name="top">Top</a><a href="">Empty</a>'
            '<a href="https://example.com/spam.whl">spam.whl</a>',
            name="spam",
        )
        files = list(result.files)
        assert len(files) == 1
        assert files[0].filename == "spam.whl"

    def test_unknown_file_attribute_is_ignored(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<a data-unrecognized="ignored" href="https://example.com/spam.whl">'
            "spam.whl</a>",
            name="spam",
        )
        assert _first_file(result).filename == "spam.whl"
        assert _first_file(result).url == "https://example.com/spam.whl"

    def test_provenance_without_value_is_invalid(self) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_details(
                HTML_CONTENT_TYPE,
                '<a href="https://example.com/spam.whl" data-provenance>spam.whl</a>',
                name="spam",
            )

    @pytest.mark.parametrize(
        ("meta", "status", "reason"),
        [
            (
                '<meta name="pypi:project-status" content="Active">',
                index.ProjectStatus.ACTIVE,
                None,
            ),
            (
                '<meta name="pypi:project-status" content="archived">',
                index.ProjectStatus.ARCHIVED,
                None,
            ),
            (
                '<meta name="pypi:project-status" content="quarantined">',
                index.ProjectStatus.QUARANTINED,
                None,
            ),
            (
                '<meta name="pypi:project-status" content="deprecated">',
                index.ProjectStatus.DEPRECATED,
                None,
            ),
            (
                '<meta name="pypi:project-status-reason" content="reason">',
                index.ProjectStatus.ACTIVE,
                "reason",
            ),
        ],
    )
    def test_project_status(
        self, meta: str, status: index.ProjectStatus, reason: str | None
    ) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE, f"<html>{meta}</html>", name="spam"
        )
        assert result.project_status.status is status
        assert result.project_status.reason == reason

    def test_invalid_project_status(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<meta name="pypi:project-status" content="unknown">',
            name="spam",
        )
        with pytest.raises(index.InvalidData, match="status"):
            _ = result.project_status.status

    @pytest.mark.parametrize(
        "name", ["pypi:project-status", "pypi:project-status-reason"]
    )
    def test_project_status_meta_requires_content(self, name: str) -> None:
        with pytest.raises(index.InvalidHTMLAttributeValue):
            index.parse_details(HTML_CONTENT_TYPE, f'<meta name="{name}">', name="spam")

    @pytest.mark.parametrize(
        ("request_url", "href", "expected_url"),
        [
            (
                "https://pypi.org/simple/spam/",
                "spam-1.0.tar.gz",
                "https://pypi.org/simple/spam/spam-1.0.tar.gz",
            ),
            (
                "https://example.com/simple/spam/",
                "https://pypi.org/simple/spam/spam-1.0.tar.gz",
                "https://pypi.org/simple/spam/spam-1.0.tar.gz",
            ),
        ],
    )
    def test_relative_file_urls(
        self, request_url: str, href: str, expected_url: str
    ) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            f'<a href="{href}">spam-1.0.tar.gz</a>',
            request_url=request_url,
        )
        assert _first_file(result).url == expected_url

    def test_base_tag_resolution(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<base><base ignore="me"><base href="../../files/">'
            '<base href="https://ignored.example/">'
            '<a href="spam.whl">spam.whl</a>',
            request_url="https://example.com/simple/spam/",
        )
        assert _first_file(result).url == "https://example.com/files/spam.whl"

    def test_only_first_base_href_is_used(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<base href="https://first.example/files/">'
            '<base href="https://second.example/files/">'
            '<a href="spam.whl">spam.whl</a>',
            request_url="https://example.com/simple/spam/",
        )
        assert _first_file(result).url == "https://first.example/files/spam.whl"

    def test_base_tag_without_request_url(self) -> None:
        result = index.parse_details(
            HTML_CONTENT_TYPE,
            '<base href="https://example.com/files/"><a href="spam.whl">spam.whl</a>',
            name="spam",
        )
        assert _first_file(result).url == "https://example.com/files/spam.whl"

    @pytest.mark.parametrize("bad_value", ["", None])
    def test_name_or_request_url_required(self, bad_value: str | None) -> None:
        with pytest.raises(TypeError):
            index.parse_details(
                HTML_CONTENT_TYPE,
                "",
                name=bad_value,
                request_url=bad_value,
            )

    def test_invalid_content_type(self) -> None:
        with pytest.raises(index.InvalidContentType):
            index.parse_details("application/json", "", name="spam")


class TestIsSupportedContentType:
    @pytest.mark.parametrize(
        ("content_type", "supported"),
        [
            (index.ACCEPT_JSON_V1, True),
            ("application/json", False),
            ("text/html", True),
            ("text/html;charset=utf-8", True),
            ("text/HTML", True),
            ("application/vnd.pypi.simple.v1+html", True),
        ],
    )
    def test_supported(self, content_type: str, supported: bool) -> None:
        assert index.is_supported_content_type(content_type) is supported

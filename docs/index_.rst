Index
=====


.. module:: packaging.index

.. versionadded:: 26.4

Help make requests to and work with responses from index servers implementing
the :ref:`Simple Repository API <simple-repository-api>`.

Usage
-----

.. code-block:: python-console

    >>> from packaging.index import ACCEPT, parse_list
    >>> import requests
    >>> response = requests.get("https://pypi.org/simple/", headers={"ACCEPT": ACCEPT})
    >>> project_list = parse_list(response.headers["content-type"], response.text)
    >>> len(project_list.projects) > 900_000
    True


Reference
---------

Content Types
'''''''''''''

.. autodata:: packaging.index.ACCEPT

.. autodata:: packaging.index.ACCEPT_JSON_V1

.. autodata:: packaging.index.ACCEPT_HTML

.. autodata:: packaging.index.ACCEPT_HTML_VALUES

.. autofunction:: packaging.index.is_supported_content_type

Parsing Responses
'''''''''''''''''

.. autofunction:: packaging.index.parse_list

.. autofunction:: packaging.index.parse_details


Response Objects
''''''''''''''''

.. autoclass:: packaging.index.ProjectList
    :members:
    :inherited-members:

.. autoclass:: packaging.index.ProjectListDetails
    :members:

.. autoclass:: packaging.index.ProjectDetails
    :members:
    :inherited-members:

.. autoclass:: packaging.index.ProjectDetailsFile
    :members:

.. autoclass:: packaging.index.ProjectDetailsStatus
    :members:

.. autoclass:: packaging.index.ProjectStatus
    :members:


Exceptions
''''''''''

.. autoclass:: packaging.index.IndexServerException
    :members:

.. autoclass:: packaging.index.InvalidContentType
    :members:

.. autoclass:: packaging.index.InvalidData
    :members:

.. autoclass:: packaging.index.InvalidHTMLAttributeValue
    :members:

.. autoclass:: packaging.index.InvalidJSON
    :members:

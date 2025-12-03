# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
URL utils
"""
from urllib.parse import urlparse, urlunparse
from posixpath import split as pathsplit, join as pathjoin


def url_sibling(url, sibling):
    """
    Replaces the last path element in an url

    Parameters
    ----------
    url : str
        The url for which the last path element should be replaced
    sibling : str
        The replace value
    """
    parsed = urlparse(url)
    path_parts = pathsplit(parsed.path)
    new_path = pathjoin(path_parts[0], sibling)
    return urlunparse(parsed._replace(path=new_path))

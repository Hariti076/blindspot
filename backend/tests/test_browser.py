from importlib.metadata import version as pkg_version

from app.browser import chromium_args, in_container
from app.browsercheck import last_error, playwright_status


def test_chromium_args_include_dev_shm():
    assert "--disable-dev-shm-usage" in chromium_args()


def test_chromium_args_add_sandbox_flags_in_container(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    args = chromium_args()
    assert "--no-sandbox" in args
    assert "--disable-setuid-sandbox" in args
    assert "--single-process" in args
    assert in_container() is True


def test_playwright_package_version_is_readable():
    # playwright.__version__ does not exist; health must not depend on it.
    import playwright

    assert not hasattr(playwright, "__version__")
    assert pkg_version("playwright")


def test_playwright_status_reports_boolean_and_version():
    ready, version = playwright_status()
    assert isinstance(ready, bool)
    assert isinstance(version, str)
    if ready:
        assert version != "missing"
        assert last_error() is None
    else:
        # Local machines without browsers should expose the real error, never a silent false.
        assert last_error()

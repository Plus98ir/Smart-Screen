"""App version. build.ps1 / CI rewrites BUILD (0 = running from source)."""
VERSION = "1.0"
BUILD = 0


def label() -> str:
    """'v1.0 build 7' for a build, 'v1.0 dev' when run from source."""
    return f"v{VERSION} build {BUILD}" if BUILD > 0 else f"v{VERSION} dev"

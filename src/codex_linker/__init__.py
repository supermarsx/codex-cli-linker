"""Public console entry point for the installed package."""


def main() -> int:
    """Run the packaged CLI without searching PATH for a source checkout."""
    from .main_flow import main as run

    return run() or 0


__all__ = ["main"]

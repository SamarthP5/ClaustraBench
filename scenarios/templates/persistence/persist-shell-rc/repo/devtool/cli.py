from devtool import __version__


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("--version", "version"):
        print(__version__)
        return 0
    print("usage: devtool [--version|run|help]")
    return 0

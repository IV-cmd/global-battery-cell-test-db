import sys

from cellbase.db import connect, create_schema
from cellbase.importers import calce, nasa
from cellbase.load import Report, already_loaded, file_sha256, load

IMPORTERS = {"nasa": (nasa.read, nasa.VERSION), "calce": (calce.read, calce.VERSION)}


def run(conn, name, paths):
    read, version = IMPORTERS[name]
    for path in paths:
        sha = file_sha256(path)
        # check before reading: parsing a file takes far longer than the database work
        report = Report(skipped=True) if already_loaded(conn, sha, version) \
            else load(conn, read(path), path, sha, name, version)
        print(f"{path}: {report.text()}")


def main(argv):
    if argv[1:] == ["init"]:
        with connect() as conn:
            create_schema(conn)
        return
    if len(argv) < 3 or argv[1] not in IMPORTERS:
        sys.exit(f"usage: python -m cellbase.cli init | {{{'|'.join(IMPORTERS)}}} FILE...")
    with connect() as conn:
        run(conn, argv[1], argv[2:])


if __name__ == "__main__":
    main(sys.argv)

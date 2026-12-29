"""Build or verify the installable QGIS plugin ZIP."""

import argparse
from configparser import ConfigParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "map_poster_template"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the committed ZIP")
    args = parser.parse_args()
    metadata = ConfigParser()
    metadata.read(PACKAGE / "metadata.txt", encoding="utf-8")
    version = metadata["general"]["version"]
    archive_path = ROOT / "dist" / f"{PACKAGE.name}-{version}.zip"
    files = {
        source.relative_to(ROOT).as_posix(): source
        for source in sorted(PACKAGE.rglob("*"))
        if source.is_file()
        and "__pycache__" not in source.parts
        and not any(part.startswith(".") for part in source.relative_to(ROOT).parts)
    }

    if args.check:
        with ZipFile(archive_path) as archive:
            if sorted(files) != sorted(archive.namelist()):
                parser.error("ZIP contents differ from the plugin source tree.")
            if any(archive.read(name) != path.read_bytes() for name, path in files.items()):
                parser.error("Rebuild the ZIP to include current plugin source.")
    else:
        archive_path.parent.mkdir(exist_ok=True)
        with ZipFile(archive_path, "w") as archive:
            for name, source in files.items():
                entry = ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, source.read_bytes(), compress_type=ZIP_DEFLATED)
    print(archive_path)


if __name__ == "__main__":
    main()

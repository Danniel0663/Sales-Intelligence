"""Download and validate the original UCI Online Retail workbook."""
import argparse
import hashlib
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "online_retail.xlsx"
WORKBOOK_MEMBER = "Online Retail.xlsx"


def validate_workbook(path: Path) -> str:
    """Verify XLSX ZIP contents and return the SHA-256 of the original bytes."""
    with ZipFile(path) as workbook:
        required_parts = {"[Content_Types].xml", "xl/workbook.xml"}
        if not required_parts.issubset(workbook.namelist()):
            raise ValueError(f"Missing workbook parts in {path.name}.")
        damaged_part = workbook.testzip()
        if damaged_part is not None:
            raise ValueError(f"Corrupt XLSX member: {damaged_part}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_dataset(destination: Path = DATASET_PATH) -> str:
    """Extract the single expected member and publish it after validation."""
    if destination.exists():
        return validate_workbook(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        archive_path = Path(temporary) / "source.zip"
        workbook_path = Path(temporary) / destination.name
        with urlopen(DATASET_URL, timeout=90) as remote, archive_path.open("wb") as local:
            shutil.copyfileobj(remote, local)
        with ZipFile(archive_path) as archive:
            damaged_member = archive.testzip()
            if damaged_member is not None:
                raise ValueError(f"Corrupt ZIP member: {damaged_member}")
            with archive.open(WORKBOOK_MEMBER) as source, workbook_path.open("wb") as target:
                shutil.copyfileobj(source, target)
        checksum = validate_workbook(workbook_path)
        # Windows rename fails if another process already installed a copy.
        try:
            workbook_path.rename(destination)
        except FileExistsError:
            return validate_workbook(destination)
    return checksum


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        checksum = download_dataset()
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        print(f"Dataset download or validation failed: {error}", file=sys.stderr)
        return 1
    print(f"Validated workbook: {DATASET_PATH}\nSHA-256: {checksum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Download GAIC journal data only, from the authors' Google Drive."""
from pathlib import Path
import hashlib
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2] / "data/raw/gaic"
URL = "https://drive.usercontent.google.com/download?export=download&confirm=t&id=1tDdQqDe8dMoMIVi9Z0WWI5vtRViy01nR"


def main():
    ROOT.mkdir(exist_ok=True, parents=True)
    archive = ROOT / "journal.zip"
    if not archive.exists():
        temp = archive.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=120) as response, temp.open("wb") as out:
            shutil.copyfileobj(response, out, 1024 * 1024)
        if temp.stat().st_size != 322484500:
            raise ValueError("Unexpected journal archive size")
        temp.rename(archive)
    with archive.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest != "b895a3f9e03c8f70c37194370441dc2f17bb60e0ab437447ee240b003cd6550b":
            raise ValueError("Archive differs from the initial journal download")
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            path = (ROOT / item.filename).resolve()
            if not path.is_relative_to(ROOT.resolve()) or item.is_dir():
                continue
            if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".txt"} and not path.name.startswith("._"):
                path.parent.mkdir(exist_ok=True, parents=True)
                with z.open(item) as src, path.open("wb") as out:
                    shutil.copyfileobj(src, out)
        print(len(z.namelist()), z.namelist()[:8])


if __name__ == "__main__":
    main()

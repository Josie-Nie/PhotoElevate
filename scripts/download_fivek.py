"""Fetch only the paired JPGs and split lists from a public FiveK mirror."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import time
import urllib.request as http
import zipfile

URL = "https://www.kaggle.com/api/v1/datasets/download/jesucristo/zeng-3lut-fivek-480p"
ROOT = Path(__file__).resolve().parents[1] / "data/raw/fivek"


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    with http.urlopen(http.Request(URL, headers={"Range": "bytes=-4194304"}), timeout=90) as r:
        assert r.status == 206
        size = int(r.headers["Content-Range"].split("/")[-1])
        url = r.url
        tail = r.read()
    cache = ROOT / "ranges"
    cache.mkdir(exist_ok=True)
    archive = cache / "index.zip"
    # Only the central directory is needed to locate individual JPEG entries.
    with archive.open("wb") as out:
        out.seek(size - len(tail))
        out.write(tail)
    with zipfile.ZipFile(archive) as z:
        items = sorted(z.infolist(), key=lambda x: x.header_offset)
        groups = {}
        for i, item in enumerate(items):
            m = re.search(r"^fiveK480p/fiveK/((?:input|expertC)/JPG/480p/a\d{4}\.jpg|(?:test|train_input|train_label)\.txt)$", item.filename)
            if not m:
                continue
            dest = ROOT / m[1]
            end = items[i+1].header_offset if i+1 < len(items) else z.start_dir
            groups.setdefault(dest.parent, []).append((item, dest, end))
        print([(str(k.relative_to(ROOT)), len(v)) for k,v in groups.items()], flush=True)
        print([x.filename for x in items if x.filename.endswith(".txt")][:15], flush=True)
        assert sum(map(len, groups.values())) == 10003
        batches = []
        for rows in groups.values():
            for row in rows:
                if not batches or batches[-1][-1][2] != row[0].header_offset or len(batches[-1]) >= 80:
                    batches.append([])
                batches[-1].append(row)

        def fetch(rows):
            begin, end = rows[0][0].header_offset, rows[-1][2]
            path = cache / f"{begin}-{end}.part"
            if not path.exists() or path.stat().st_size != end-begin:
                for attempt in range(5):
                    try:
                        req = http.Request(url, headers={"Range": f"bytes={begin}-{end-1}"})
                        with http.urlopen(req, timeout=120) as response:
                            if response.headers["Content-Range"] != f"bytes {begin}-{end-1}/{size}":
                                raise ValueError("Incorrect range")
                            data = response.read()
                        if len(data) != end-begin:
                            raise ValueError("Short read")
                        path.write_bytes(data)
                        break
                    except Exception:
                        if attempt == 4:
                            raise
                        time.sleep(2**attempt)
            return path

        print("Selected MB", sum(b[-1][2]-b[0][0].header_offset for b in batches)//1000000, flush=True)
        with ThreadPoolExecutor(6) as pool, archive.open("r+b", buffering=0) as out:
            for n, (batch, part) in enumerate(zip(batches, pool.map(fetch, batches))):
                out.seek(batch[0][0].header_offset)
                out.write(part.read_bytes())
                if n % 10 == 0:
                    print(n+1, "/", len(batches), flush=True)
        for rows in groups.values():
            for item, dest, _ in rows:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(item))
    print("CRC checks complete")


if __name__ == "__main__":
    main()

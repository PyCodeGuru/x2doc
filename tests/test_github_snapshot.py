import hashlib
import runpy
from pathlib import Path

import pytest

package = runpy.run_path(str(Path(__file__).parents[1] / "scripts/github_snapshot.py"))["package"]


@pytest.fixture
def raw(tmp_path):
    data = b"image fixture"
    name = "001-" + hashlib.sha256(data).hexdigest()[:8] + ".jpg"
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / name).write_bytes(data)
    path = tmp_path / "index.md"
    path.write_text(f"""---
source_url: "https://x.com/demo/status/123"
published_at: "2026-12-24"
fetched_at: "2026-12-25"
handle: "demo"
images_count: 1
thread_count: 0
---
[project](https://github.com/demo/demo)
![diagram](assets/{name})
""")
    return path


def test_local_snapshot(raw, tmp_path):
    out = tmp_path / "out"
    assert package(raw, "123", out)["images"] == 1
    assert "https://github.com/demo/demo" in (out / "README.md").read_text()
    assert next((out / "assets").glob("*.jpg")).read_bytes() == b"image fixture"


def test_corrupt(raw, tmp_path):
    next((tmp_path / "assets").glob("*.jpg")).write_bytes(b"bad")
    with pytest.raises(ValueError):
        package(raw, "123", tmp_path / "out")


@pytest.mark.parametrize("ref", ["https://pbs.twimg.com/img.jpg", "../unsafe.jpg", "assets/001-12345678.png"])
def test_reject_invalid(raw, tmp_path, ref):
    raw.write_text(raw.read_text().split("![diagram]")[0] + f"![diagram]({ref})")
    with pytest.raises((ValueError, FileNotFoundError)):
        package(raw, "123", tmp_path / "out")

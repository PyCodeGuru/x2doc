"""Package an x2doc Markdown capture for offline GitHub reading."""
import hashlib
import json
from pathlib import Path
import re
import sys


def package(raw: Path, key: str, dest: Path):
    if not re.fullmatch(r"[0-9]{1,20}", key):
        raise ValueError("invalid source ID")
    header, body = raw.read_text(encoding="utf-8").split("\n---\n", 1)
    fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
    url = json.loads(fields["source_url"])
    if not re.fullmatch(rf"https://(?:x|twitter)\.com/(?:\w+/status|i/web/status|i/article)/{key}", url):
        raise ValueError("source ID mismatch")
    refs = re.findall(r"!\[.*?\]\(([^)]+)\)", body)
    if len(refs) < int(fields["images_count"]) or re.search(r"<img\b", body, re.I):
        raise ValueError("missing image references or unlocalized HTML")
    files = {}
    for ref in refs:
        if not re.fullmatch(r"assets/\d+-[a-f0-9]{8}\.(?:jpg|jpeg|png|webp|gif|avif)", ref):
            raise ValueError("image not localized; retry capture")
        path = raw.parent / ref
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("unexpected image symlink")
        data = path.read_bytes()
        if not data or hashlib.sha256(data).hexdigest()[:8] != path.stem.split("-")[1]:
            raise ValueError("image checksum mismatch")
        files[ref] = data
    if not body.split("<!-- x2doc:source -->")[0].strip():
        raise ValueError("empty capture")
    date = json.loads(fields["published_at"])[:10]
    author = json.loads(fields["handle"])
    heading = f"[学习总结](../../{key}.md) · [全部记录](../../README.md) · [X 原帖]({url})"
    scope = f"@{author} · {date} · {len(refs)} 张图片 · 附带 {fields['thread_count']} 条串文"
    files["README.md"] = f"{heading}\n\n# 原文存档\n\n{scope}\n\n{body.lstrip()}".encode()
    for name, data in files.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return dict(date=json.loads(fields["fetched_at"])[:10], images=len(refs))


if __name__ == "__main__":
    print(json.dumps(package(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))))

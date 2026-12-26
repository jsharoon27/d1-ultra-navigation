#!/usr/bin/env python3
"""Download, for your own reading, the arXiv papers listed in docs/papers/arxiv_index.json.

Most of them may not be re-published, so they are saved to docs/papers/local/, which git
ignores. Papers already stored in docs/papers/ are skipped. Waits between requests, as
arXiv asks.
"""
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "papers")


def main():
    with open(os.path.join(ROOT, "arxiv_index.json"), encoding="utf-8") as f:
        index = json.load(f)
    stored = " ".join(os.listdir(ROOT))
    out = os.path.join(ROOT, "local")
    os.makedirs(out, exist_ok=True)
    for arxiv_id, info in index.items():
        if arxiv_id in stored:
            continue
        name = re.sub(r"[^A-Za-z0-9]+", "_", info["title"])[:70].strip("_")
        path = os.path.join(out, "%s_arXiv-%s.pdf" % (name, arxiv_id))
        if os.path.exists(path):
            continue
        request = urllib.request.Request("https://arxiv.org/pdf/" + arxiv_id,
                                         headers={"User-Agent": "paper-fetch/1.0"})
        try:
            data = urllib.request.urlopen(request, timeout=120).read()
        except Exception as error:                      # noqa: BLE001
            print("failed", arxiv_id, error)
            continue
        if not data.startswith(b"%PDF"):
            print("not a PDF", arxiv_id)
            continue
        with open(path, "wb") as f:
            f.write(data)
        print("saved", os.path.basename(path))
        time.sleep(3)
    return 0


if __name__ == "__main__":
    sys.exit(main())

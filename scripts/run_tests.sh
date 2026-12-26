#!/usr/bin/env bash
# Run every package's unit tests. Needs python3 with pytest, numpy and pyyaml; no ROS.
cd "$(dirname "$0")/.." || exit 1
status=0
for pkg in d1_bridge d1_navigation d1_camera d1_tag_localization d1_detection; do
  echo "== $pkg =="
  python3 -m pytest -q "$pkg/test" || status=1
done
echo "== scripts (needs opencv; two tests also need reportlab and pypdfium2) =="
python3 -m pytest -q scripts/test || status=1
exit $status

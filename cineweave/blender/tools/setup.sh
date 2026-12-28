#!/bin/bash
# Cài mọi thứ để làm phim truyện tranh trên máy trắng (Linux, Python 3.13), rồi dựng chỉ mục memory. Chạy lại được, phần đã có thì bỏ qua.
#     bash cineweave/blender/tools/setup.sh          -> <repo>/.venv ; đổi chỗ bằng VENV=/đường/dẫn
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
venv=${VENV:-$repo/.venv}
need=()
command -v ffmpeg >/dev/null || need+=(ffmpeg)
command -v fluidsynth >/dev/null || need+=(fluidsynth)
[ -f /usr/share/sounds/sf2/FluidR3_GM.sf2 ] || need+=(fluid-soundfont-gm)
fc-list 2>/dev/null | grep -qi "Liberation Serif" || need+=(fontconfig fonts-liberation)
if [ ${#need[@]} -gt 0 ]; then
  sudo=$([ "$(id -u)" = 0 ] || echo sudo)
  $sudo apt-get update -qq && $sudo apt-get install -y -qq "${need[@]}"
fi
command -v uv >/dev/null || python3 -m pip install -q uv
[ -x "$venv/bin/python" ] || uv venv -q -p 3.13 "$venv"
uv pip install -q --python "$venv/bin/python" -r "$repo/cineweave/blender/requirements.txt" \
  --extra-index-url https://download.pytorch.org/whl/cpu --extra-index-url https://download.blender.org/pypi/ --index-strategy unsafe-best-match
echo "== thư viện xong: $venv/bin/python"
cd "$repo/cineweave/blender" && "$venv/bin/python" tools/film.py check
cd "$repo/cineweave/learn" && "$venv/bin/python" -m mem3 build >/dev/null && "$venv/bin/python" -m mem3 train >/dev/null
echo "== memory xong. Thử: cd $repo/cineweave/learn && $venv/bin/python -m mem3 query \"bắt đầu làm phim mới\""

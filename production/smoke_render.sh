#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
assets="${STUDIO_ASSET_DIR:-.studio-test-assets}"
out="${STUDIO_OUTPUT_DIR:-output}"
mkdir -p "$assets" "$out"
download() {
  local url="$1" file="$2" digest="$3"
  if [[ ! -f "$file" ]]; then
    curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
      --retry 2 --max-time 120 -o "$file.part" "$url"
    printf '%s  %s\n' "$digest" "$file.part" | sha256sum --check --status
    mv -- "$file.part" "$file"
  fi
  printf '%s  %s\n' "$digest" "$file" | sha256sum --check
}
fixture=production/fixtures/missing_medal.json
if [[ "$#" -ne 0 ]]; then
  [[ "$#" -eq 3 ]] || { echo "Expected PR number, head SHA, and review comment ID"; exit 2; }
  fixture="$out/reviewed-fixture.json"
  python3 production/reviewed_fixture.py "$1" "$2" "$3" "$fixture"
else
  printf '%s  %s\n' 59235361969d95ecb0f68a3f7d4fca9d7bbcacc861178a77a55af0291db3c93c "$fixture" | sha256sum --check
fi
voice=https://huggingface.co/rhasspy/piper-voices/resolve/9642c3d66c983be64ac78d7c95eaa30aee17f638/en/en_US/lessac/medium
download "$voice/en_US-lessac-medium.onnx" "$assets/voice.onnx" 5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f
download "$voice/en_US-lessac-medium.onnx.json" "$assets/voice.onnx.json" efe19c417bed055f2d69908248c6ba650fa135bc868b0e6abb3da181dab690a0
# GameplaysForFree #65, CC BY 4.0. This mirror is a cropped excerpt.
download https://raw.githubusercontent.com/Prixeree/docuforge-assets/af1ecb7a85c0b5d4dfd1af3ebe80bd75cca800b1/clips/hd/XBIaqOm0RKQ_00.mp4 "$assets/gameplay.mp4" ec1aff7e2af8eecbbc03b37b222215afa8ff9814bba120a840979e4a713ff053
video="$out/missing_medal_TEST_ONLY.mp4"
python3 production/render_gameplay.py --fixture "$fixture" --gameplay "$assets/gameplay.mp4" \
  --voice-model "$assets/voice.onnx" --output "$video" --width 720 --height 1280 --fps 24
ffmpeg -v error -xerror -i "$video" -f null -
python3 - "$video" "$fixture" <<'PY'
import json, pathlib, subprocess, sys
video = pathlib.Path(sys.argv[1])
report = json.loads(video.with_suffix(".json").read_text())
info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)]))
v, a = info["streams"]
duration = float(info["format"]["duration"])
assert (v["codec_name"],v["width"],v["height"],v["avg_frame_rate"]) == ("h264",720,1280,"24/1")
assert a["codec_name"] == "aac" and a["codec_type"] == "audio"
assert 40 <= duration <= 70 and abs(float(v["duration"])-float(a["duration"])) < 0.15
assert report["test_only"] and report["gameplay_provided"]
expected = json.loads(pathlib.Path(sys.argv[2]).read_text())
assert report["narration_words"] == len(expected["narration"].split())
cues = report["caption_timing"]
assert len(cues) == report["caption_cues"] == len(expected["cues"])
previous_end = 0.0
for cue in cues:
    assert previous_end <= cue["start"] < cue["end"] <= duration + 0.03
    previous_end = cue["end"]
assert duration - previous_end < 0.5
assert "XBIaqOm0RKQ" in info["format"]["tags"]["comment"]
print(f"PASS_TEST: {duration:.2f}s, 720x1280, 24 FPS, H.264/AAC, {len(cues)} timed captions; no media uploaded.")
PY

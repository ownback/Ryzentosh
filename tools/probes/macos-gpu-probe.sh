#!/bin/sh
# RB-0010 macOS GPU API probe. For the daily (Vermilion) and the dev bench (no Vermilion), macOS 25G241.
#
# Read-only, user level: no sudo, no installs, no kext/NVRAM/boot changes. Writes only to a private temp
# dir that it deletes. No identity output: serials, UUIDs, MACs and the home path are filtered out.
# /bin/sh is bash 3.2 on macOS; this script stays POSIX sh.
#
#   sh tools/probes/macos-gpu-probe.sh > macos-gpu-probe.txt 2>&1
#
# The Metal/VideoToolbox/OpenGL/OpenCL part is tools/probes/macos-gpu-probe.m. The script uses, in order:
#   1. a prebuilt ./macos-gpu-probe binary next to this script (build it on the bench, copy it to the daily);
#   2. a fresh build with the Command Line Tools if clang is available (DEVELOPER_DIR is honoured);
#   3. otherwise it skips that part and says so.
# Section ids ("## M<n>") match the [U] list in docs/Hardware/GPU_API_MATRIX.md.
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d "${TMPDIR:-/tmp}/rb0010-probe.XXXXXX")
trap 'rm -rf "$TMP"' EXIT INT TERM

scrub() {
  grep -aviE 'uuid|serial|mac address|ethernet id|wi-fi address|hardware uuid|provisioning|ecid|board-id|platform.?uuid' \
    | sed -e "s#$HOME#~#g" -e 's#/Users/[^/ ]*#~#g'
}
have() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n## %s %s\n' "$1" "$2"; }

section M0 "System"
echo "probe: RB-0010 macos-gpu-probe v1"
echo "date_utc: $(date -u +%Y-%m-%dT%H:%MZ)"
sw_vers | scrub
echo "arch: $(uname -m)"
echo "boot-args (AMFI-related only): $(nvram boot-args 2>/dev/null | grep -oE 'amfi[^ ]*|-amfipassbeta|agdpmod=[^ ]*' | tr '\n' ' ')"
echo "sip: $(csrutil status 2>/dev/null | head -1)"

section M1 "Displays and GPUs (system_profiler)"
system_profiler SPDisplaysDataType 2>/dev/null | scrub

section M2 "IOAccelerator / framebuffer registry (selected keys)"
ioreg -r -c IOAccelerator -l -w0 2>/dev/null \
  | grep -aE '"(IOClass|IOProviderClass|MetalPluginName|MetalPluginClassName|IOGLBundleName|IOGLESBundleName|IOVARendererID|IOVARendererSubID|IODVDBundleName|IOGVACodec[A-Za-z]*|IOGVAHEVC[A-Za-z]*|IOGVAXDecode|IOGVAScaler|CFBundleIdentifier|model|vendor-id|device-id|GPUConfigurationVariable|PerformanceStatistics)"' \
  | sed -e 's/^[ |]*//' | cut -c1-300 | scrub
echo "-- IOGPU services:"; ioreg -r -c IOGPU -w0 2>/dev/null | head -5 | scrub
echo "-- framebuffers:"; ioreg -r -c IOFramebuffer -w0 2>/dev/null | grep -aoE '<class [A-Za-z0-9_]+' | sort | uniq -c
echo "-- /Library/GPUBundles:"; ls -la /Library/GPUBundles 2>/dev/null | sed 1d | awk '{print $1, $9, $10, $11}' | scrub
echo "-- loaded GPU-related kexts:"
kmutil showloaded --list-only 2>/dev/null | grep -aiE 'amd|radeon|gpu|accel|graphics|framebuffer|vermilion|ryzentosh|phx|lilu|whatevergreen' \
  | awk '{print $6, $7}' | scrub

section M3 "Metal, VideoToolbox, OpenGL, OpenCL (macos-gpu-probe)"
BIN=""
if [ -x "$HERE/macos-gpu-probe" ]; then
  BIN="$HERE/macos-gpu-probe"; echo "using prebuilt $BIN" | scrub
elif xcrun -f clang >/dev/null 2>&1; then
  if xcrun clang -fobjc-arc -O1 -Wno-deprecated-declarations "$HERE/macos-gpu-probe.m" -o "$TMP/macos-gpu-probe" \
      -framework Foundation -framework Metal -framework VideoToolbox -framework CoreMedia -framework CoreVideo \
      -framework OpenGL -framework OpenCL 2>"$TMP/cc.err"; then
    BIN="$TMP/macos-gpu-probe"; echo "built with $(xcrun clang --version 2>/dev/null | head -1)"
  else
    echo "BUILD FAIL:"; head -30 "$TMP/cc.err" | scrub
  fi
else
  echo "SKIP: no prebuilt macos-gpu-probe and no clang (Command Line Tools). Build it on the bench and copy it here."
fi
if [ -n "$BIN" ]; then
  "$BIN" >"$TMP/probe.out" 2>&1; rc=$?
  scrub <"$TMP/probe.out"; echo "[exit $rc]"
  echo "-- Metal 4 creation test (separate process; an abort here is itself a result):"
  "$BIN" --metal4 >"$TMP/probe4.out" 2>&1; rc=$?
  scrub <"$TMP/probe4.out"; echo "[exit $rc]"
fi

section M4 "Vulkan"
if have vulkaninfo; then
  vulkaninfo --summary 2>&1 | scrub
else
  echo "vulkaninfo: not installed (no Vulkan SDK/loader on this system)"
fi
for d in /usr/local/share/vulkan/icd.d /opt/homebrew/share/vulkan/icd.d /Library/GPUBundles "$HOME/.local/share/vulkan/icd.d"; do
  [ -d "$d" ] && { echo "-- $d"; ls "$d" | grep -aiE 'json|vulkan|radeon|radv|moltenvk|kosmic' | scrub; }
done

section M5 "VideoToolbox decode round trip (optional, needs ffmpeg)"
if have ffmpeg; then
  ffmpeg -hide_banner -hwaccels 2>&1 | scrub
  for c in libx264 libx265 libvpx-vp9 libsvtav1; do
    f="$TMP/$c.mp4"
    if ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 1 -pix_fmt yuv420p -c:v "$c" "$f" 2>/dev/null; then
      if ffmpeg -hide_banner -loglevel error -xerror -hwaccel videotoolbox -i "$f" -f null - 2>"$TMP/err"; then
        echo "VT decode ok   $c"; else echo "VT decode FAIL $c: $(head -c 200 "$TMP/err" | tr '\n' ' ')"; fi
    else echo "skip $c (encoder not in this ffmpeg)"; fi
  done
  for e in h264_videotoolbox hevc_videotoolbox prores_videotoolbox; do
    if ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 1 -c:v "$e" "$TMP/$e.mov" 2>"$TMP/err"; then
      echo "VT encode ok   $e"; else echo "VT encode FAIL $e: $(head -c 200 "$TMP/err" | tr '\n' ' ')"; fi
  done
else
  echo "ffmpeg: not installed (VideoToolbox checks come from macos-gpu-probe only)"
fi

section M6 "Browser report"
echo "Manual: open $HERE/web-gpu-report.html in Safari (and Chrome/Firefox if installed); copy the text box." | scrub
echo "Safari: $(defaults read /Applications/Safari.app/Contents/Info CFBundleShortVersionString 2>/dev/null)"
for app in "Google Chrome" Firefox; do
  [ -d "/Applications/$app.app" ] && echo "$app: $(defaults read "/Applications/$app.app/Contents/Info" CFBundleShortVersionString 2>/dev/null)"
done

echo; echo "## END"

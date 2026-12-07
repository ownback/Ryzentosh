#!/bin/sh
# RB-0010 macOS GPU API probe. For the daily (Vermilion) and the dev bench (no Vermilion), macOS 25G241.
#
# Read-only, user level: no sudo, no installs, no kext/NVRAM/boot changes. Writes only to a private temp
# dir that it deletes (Metal may still fill its per-user shader cache; an abort leaves a crash report).
# No identity output: every line goes through scrub (serials, UUIDs, MACs, private IPv4, home path).
# /bin/sh is bash 3.2 on macOS; this script stays POSIX sh.
#
#   sh tools/probes/macos-gpu-probe.sh > macos-gpu-probe.txt 2>&1
#   Run it from Terminal in the logged-in GUI session: over ssh the display area can come back empty.
#
# The Metal/VideoToolbox/OpenGL/OpenCL/display part is tools/probes/macos-gpu-probe.m. The script uses:
#   1. a prebuilt ./macos-gpu-probe binary next to this script (build it on the bench, copy it to the daily);
#   2. a fresh build with the Command Line Tools, only if they are installed (DEVELOPER_DIR is honoured;
#      the xcrun shim is never called without them, so no "install developer tools" dialog appears);
#   3. otherwise it skips that part and says so.
# Each area runs in its own process under a watchdog, so one abort or hang does not lose the others.
# Section ids ("## M<n>") match the [U] list in docs/Hardware/GPU_API_MATRIX.md.
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d "${TMPDIR:-/tmp}/rb0010-probe.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
trap 'rm -rf "$TMP"; exit 130' INT TERM

# Drop identity-bearing lines; mask MAC and private/tailnet IPv4 shapes; hide the home path.
# (Only private ranges are masked so that four-part version numbers survive.)
scrub() {
  grep -aviE 'uuid|serial|mac address|ethernet id|wi-fi address|hardware uuid|provisioning|ecid|board-id|platform.?uuid' \
    | sed -E -e "s#$HOME#~#g" -e 's#/Users/[^/ ]*#~#g' \
        -e 's/[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}/<mac>/g' \
        -e 's/(^|[^0-9.])(10|127)(\.[0-9]{1,3}){3}([^0-9.]|$)/\1<ipv4>\4/g' \
        -e 's/(^|[^0-9.])192\.168(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\3/g' \
        -e 's/(^|[^0-9.])172\.(1[6-9]|2[0-9]|3[01])(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\4/g' \
        -e 's/(^|[^0-9.])100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\4/g'
}
have() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n## %s %s\n' "$1" "$2"; }
# area <seconds> <flag>: run one probe area in its own process; kill it if it hangs.
area() {
  echo "-- area $2 (watchdog ${1}s):"
  "$BIN" "$2" >"$TMP/area.out" 2>&1 &
  pid=$!
  ( sleep "$1"; kill -9 "$pid" 2>/dev/null ) >/dev/null 2>&1 &
  wd=$!
  wait "$pid"; rc=$?
  kill "$wd" 2>/dev/null; wait "$wd" 2>/dev/null
  cat "$TMP/area.out"
  echo "[$2 exit $rc]"
  [ "$rc" -eq 137 ] && echo "[$2 killed by the ${1}s watchdog: hang or very slow]"
  [ "$rc" -eq 134 ] && echo "[$2 aborted (SIGABRT); the abort itself is a result]"
  return 0
}

main() {
section M0 "System"
echo "probe: RB-0010 macos-gpu-probe v2"
echo "date_utc: $(date -u +%Y-%m-%dT%H:%MZ)"
sw_vers
echo "arch: $(uname -m)"
echo "boot-args (AMFI/GPU-related only): $(nvram boot-args 2>/dev/null | grep -oE 'amfi[^ ]*|-amfipassbeta|agdpmod=[^ ]*' | tr '\n' ' ')"
echo "sip: $(csrutil status 2>/dev/null | head -1)"

section M1 "Displays and GPUs (system_profiler)"
system_profiler SPDisplaysDataType 2>/dev/null

section M2 "IOAccelerator / framebuffer registry (selected keys)"
ioreg -r -c IOAccelerator -l -w0 2>/dev/null \
  | grep -aE '"(IOClass|IOProviderClass|MetalPluginName|MetalPluginClassName|IOGLBundleName|IOGLESBundleName|IOVARendererID|IOVARendererSubID|IODVDBundleName|IOGVACodec[A-Za-z]*|IOGVAHEVC[A-Za-z]*|IOGVAXDecode|IOGVAScaler|CFBundleIdentifier|model|vendor-id|device-id|GPUConfigurationVariable|PerformanceStatistics)"' \
  | sed -e 's/^[ |]*//' | cut -c1-300
echo "-- IOGPU services:"; ioreg -r -c IOGPU -w0 2>/dev/null | head -5
echo "-- framebuffers:"; ioreg -r -c IOFramebuffer -w0 2>/dev/null | grep -aoE '<class [A-Za-z0-9_]+' | sort | uniq -c
echo "-- /Library/GPUBundles:"; ls -la /Library/GPUBundles 2>/dev/null | sed 1d | awk '{print $1, $9, $10, $11}'
echo "-- loaded GPU-related kexts:"
kmutil showloaded --list-only 2>/dev/null | grep -aiE 'amd|radeon|gpu|accel|graphics|framebuffer|vermilion|ryzentosh|phx|lilu|whatevergreen' \
  | awk '{print $6, $7}'

section M3 "Metal, VideoToolbox, OpenGL, OpenCL, display (macos-gpu-probe)"
BIN=""
if [ -x "$HERE/macos-gpu-probe" ]; then
  BIN="$HERE/macos-gpu-probe"; echo "using prebuilt $BIN"
elif { [ -n "${DEVELOPER_DIR:-}" ] || xcode-select -p >/dev/null 2>&1; } && xcrun -f clang >/dev/null 2>&1; then
  if xcrun clang -fobjc-arc -O1 -Wno-deprecated-declarations "$HERE/macos-gpu-probe.m" -o "$TMP/macos-gpu-probe" \
      -framework Foundation -framework Metal -framework VideoToolbox -framework CoreMedia -framework CoreVideo \
      -framework OpenGL -framework OpenCL -framework AppKit 2>"$TMP/cc.err"; then
    BIN="$TMP/macos-gpu-probe"; echo "built with $(xcrun clang --version 2>/dev/null | head -1)"
  else
    echo "BUILD FAIL:"; head -30 "$TMP/cc.err"
  fi
else
  echo "SKIP: no prebuilt macos-gpu-probe and no Command Line Tools. Build it on the bench and copy it here."
fi
if [ -n "$BIN" ]; then
  area 120 --metal
  area 60 --vt
  area 30 --gl
  area 30 --cl
  area 20 --display
  echo "-- Metal 4 creation test (last; an abort here is itself a result):"
  area 30 --metal4
fi

section M4 "Vulkan"
if have vulkaninfo; then
  vulkaninfo --summary 2>&1
else
  echo "vulkaninfo: not installed (no Vulkan SDK/loader on this system)"
fi
for d in /usr/local/share/vulkan/icd.d /opt/homebrew/share/vulkan/icd.d /Library/GPUBundles "$HOME/.local/share/vulkan/icd.d"; do
  [ -d "$d" ] && { echo "-- $d"; ls "$d" | grep -aiE 'json|vulkan|radeon|radv|moltenvk|kosmic'; }
done

section M5 "VideoToolbox round trips through ffmpeg (optional, needs ffmpeg)"
if have ffmpeg; then
  ffmpeg -hide_banner -hwaccels 2>&1
  # Decode: "ok" means the videotoolbox hwaccel was set up and ffmpeg did not fall back. VideoToolbox can
  # still decode some codecs in software behind that, so this does not prove the AMD engine was used;
  # macos-gpu-probe --vt (VTIsHardwareDecodeSupported) is the hardware answer.
  for c in libx264 libx265 libx265-main10 libvpx-vp9 libsvtav1; do
    f="$TMP/$c.mp4"
    case "$c" in
      libx265-main10) e=libx265; pf=yuv420p10le ;;
      *) e="$c"; pf=yuv420p ;;
    esac
    if ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 1 -pix_fmt "$pf" -c:v "$e" "$f" 2>/dev/null; then
      if ffmpeg -hide_banner -loglevel verbose -xerror -hwaccel videotoolbox -i "$f" -f null - 2>"$TMP/err" \
         && ! grep -qaE 'Failed setup|does not support|hwaccel initiali[sz]ation returned error|No device available|Failed to initiali[sz]e|falling back' "$TMP/err"; then
        echo "VT decode ran   $c (hwaccel set up, no fallback; hardware not proven)"
      else
        echo "VT decode FAIL  $c: $(grep -aE 'Failed setup|does not support|returned error|No device|Failed to initiali|falling back|Error' "$TMP/err" | head -c 200 | tr '\n' ' ')"
      fi
    else rm -f "$f"; echo "skip $c (encoder not in this ffmpeg)"; fi
  done
  # Encode: -allow_sw 0 makes ffmpeg request a hardware-only VideoToolbox encoder.
  for e in h264_videotoolbox hevc_videotoolbox hevc_videotoolbox-main10 prores_videotoolbox; do
    case "$e" in
      hevc_videotoolbox-main10) enc=hevc_videotoolbox; extra="-profile:v main10 -pix_fmt p010le" ;;
      *) enc="$e"; extra="" ;;
    esac
    # shellcheck disable=SC2086
    if ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 1 -c:v "$enc" -allow_sw 0 $extra "$TMP/$e.mov" 2>"$TMP/err"; then
      echo "VT encode ok    $e (hardware-only encoder requested)"
    else echo "VT encode FAIL  $e: $(head -c 200 "$TMP/err" | tr '\n' ' ')"; fi
  done
else
  echo "ffmpeg: not installed (VideoToolbox checks come from macos-gpu-probe --vt only)"
fi

section M6 "Browser report"
echo "Manual: open $HERE/web-gpu-report.html in Safari (and Chrome/Firefox if installed); copy the text box."
echo "Safari: $(defaults read /Applications/Safari.app/Contents/Info CFBundleShortVersionString 2>/dev/null)"
for app in "Google Chrome" Firefox; do
  [ -d "/Applications/$app.app" ] && echo "$app: $(defaults read "/Applications/$app.app/Contents/Info" CFBundleShortVersionString 2>/dev/null)"
done

echo; echo "## END"
}

main 2>&1 | scrub

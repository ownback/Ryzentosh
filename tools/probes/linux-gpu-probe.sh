#!/usr/bin/env bash
# RB-0010 Linux GPU API probe (Omarchy on the Ryzentosh machine, booted via Limine).
#
# Read-only. Installs nothing, changes no setting, writes only to a private temp dir that it deletes.
# Missing tools are reported as "MISSING: <tool> (package)" so the Orchestrator can decide on installs.
# No identity output: UUIDs, serials, MACs, EDID serial fields and the home path are filtered out.
#
#   tools/probes/linux-gpu-probe.sh            > linux-gpu-probe.txt 2>&1
#   tools/probes/linux-gpu-probe.sh --no-media   (skip the ffmpeg encode/decode round trips)
#   tools/probes/linux-gpu-probe.sh --browser    (also run headless Chromium on web-gpu-report.html)
#   sudo tools/probes/linux-gpu-probe.sh         (adds debugfs reads: amdgpu firmware, DSC state)
#
# Each section header is "## <id> <title>"; ids match the [U] list in docs/Hardware/GPU_API_MATRIX.md.
set -u

MEDIA=1; BROWSER=0
for a in "$@"; do
  case "$a" in
    --no-media) MEDIA=0 ;;
    --browser) BROWSER=1 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/rb0010-probe.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

# Drop identity-bearing lines and hide the home path.
scrub() {
  grep -aviE 'uuid|serial|luid|mac addr|hwaddr|\bboard_?serial|product_serial|chassis_serial|ip address' \
    | sed -e "s#${HOME}#~#g" -e "s#/home/[^/ ]*#~#g"
}
have() { command -v "$1" >/dev/null 2>&1; }
missing() { echo "MISSING: $1${2:+ ($2)}"; }
section() { printf '\n## %s %s\n' "$1" "$2"; }
run() { # run <timeout-seconds> <cmd...>; prints the command, its scrubbed output and its exit code
  local t="$1"; shift
  echo "\$ $*"
  timeout "$t" "$@" 2>&1 | scrub
  local rc=${PIPESTATUS[0]}
  [ "$rc" -ne 0 ] && echo "[exit $rc]"
  return 0
}

section L0 "System"
echo "probe: RB-0010 linux-gpu-probe v1"
echo "date_utc: $(date -u +%Y-%m-%dT%H:%MZ)"
echo "kernel: $(uname -r)"
[ -r /etc/os-release ] && grep -E '^(NAME|VERSION_ID|BUILD_ID)=' /etc/os-release
echo "euid: $( [ "$(id -u)" -eq 0 ] && echo root || echo user )"
echo "session: ${XDG_SESSION_TYPE:-unknown} ${XDG_CURRENT_DESKTOP:-}"
have pacman && pacman -Q mesa vulkan-radeon vulkan-icd-loader libva libva-utils ffmpeg linux-firmware \
  clinfo opencl-rusticl-mesa rocm-hip-runtime hip-runtime-amd rocminfo vulkan-tools mesa-utils 2>&1 | scrub

section L1 "PCI GPUs, link state, IP discovery"
for d in /sys/bus/pci/devices/*; do
  cls=$(cat "$d/class" 2>/dev/null); ven=$(cat "$d/vendor" 2>/dev/null)
  case "$cls" in 0x03*) ;; *) continue ;; esac
  dev=$(cat "$d/device"); rev=$(cat "$d/revision" 2>/dev/null)
  echo "gpu ${d##*/} ${ven}:${dev} rev ${rev} class ${cls} driver $(basename "$(readlink -f "$d/driver" 2>/dev/null)" 2>/dev/null)"
  for f in current_link_speed current_link_width max_link_speed max_link_width; do
    [ -r "$d/$f" ] && echo "  $f: $(cat "$d/$f")"
  done
  for f in resource0_resize mem_info_vram_total mem_info_vis_vram_total power_dpm_force_performance_level; do
    [ -r "$d/$f" ] && echo "  $f: $(tr '\n' ' ' < "$d/$f")"
  done
  if [ -d "$d/ip_discovery/die/0" ]; then
    for ip in GC_HWIP DCN_HWIP DCE_HWIP VCN_HWIP UVD_HWIP MP0_HWIP MP1_HWIP SDMA0_HWIP NBIO_HWIP; do
      p="$d/ip_discovery/die/0/$ip/0"
      [ -r "$p/major" ] && echo "  ip $ip: $(cat "$p/major").$(cat "$p/minor").$(cat "$p/revision")"
    done
  fi
done
if [ -r /proc/cpuinfo ]; then grep -m1 'model name' /proc/cpuinfo; fi

section L2 "Vulkan (loader, ICDs, RADV)"
ls /usr/share/vulkan/icd.d/ /etc/vulkan/icd.d/ 2>/dev/null
if have vulkaninfo; then
  run 30 vulkaninfo --summary
  # key extensions and features for the matrix (RT, mesh, video, cooperative matrix, descriptor buffer)
  echo "\$ vulkaninfo (selected extensions)"
  timeout 60 vulkaninfo 2>/dev/null | grep -aoE 'VK_(KHR|EXT|AMD|VALVE)_(ray_tracing_pipeline|ray_query|acceleration_structure|ray_tracing_position_fetch|mesh_shader|fragment_shading_rate|cooperative_matrix|descriptor_buffer|mutable_descriptor_type|shader_object|device_generated_commands|video_queue|video_decode_queue|video_encode_queue|video_decode_h264|video_decode_h265|video_decode_av1|video_decode_vp9|video_encode_h264|video_encode_h265|video_encode_av1|hdr_metadata|present_wait|swapchain_colorspace|full_screen_exclusive|shader_float8|pipeline_binary)' \
    | sort -u
else missing vulkaninfo vulkan-tools; fi

section L3 "OpenGL / GLES / EGL"
if have glxinfo; then run 20 glxinfo -B; else missing glxinfo mesa-utils; fi
if have eglinfo; then run 20 eglinfo -B; else missing eglinfo mesa-utils; fi
echo "zink check (MESA_LOADER_DRIVER_OVERRIDE=zink):"
if have glxinfo && [ -n "${DISPLAY:-}" ]; then
  MESA_LOADER_DRIVER_OVERRIDE=zink timeout 20 glxinfo -B 2>&1 | grep -aE 'renderer string|core profile version|compatibility profile version' | scrub
elif have eglinfo; then
  MESA_LOADER_DRIVER_OVERRIDE=zink timeout 20 eglinfo -B 2>&1 | grep -aE 'OpenGL core profile renderer|OpenGL core profile version' | head -4 | scrub
fi

section L4 "OpenCL (rusticl / ROCm / Clover)"
ls /etc/OpenCL/vendors/ 2>/dev/null
if have clinfo; then
  run 30 clinfo -l
  echo "\$ clinfo (selected, RUSTICL_ENABLE=radeonsi)"
  RUSTICL_ENABLE=radeonsi timeout 30 clinfo 2>/dev/null \
    | grep -aE 'Platform Name|Platform Version|Device Name|Device Version|Driver Version|Device OpenCL C Version|Max compute units|Global memory size|Max memory allocation|Device Extensions' \
    | cut -c1-400 | scrub
else missing clinfo clinfo; fi

section L5 "ROCm / HIP"
if have rocminfo; then
  timeout 30 rocminfo 2>&1 | grep -aE 'Marketing Name|  Name:|Compute Unit|gfx|Device Type|ISA' | scrub | head -40
else missing rocminfo "rocminfo (ROCm)"; fi
if have hipconfig; then run 20 hipconfig --version; run 20 hipconfig --platform; else missing hipconfig "hip-runtime-amd (ROCm)"; fi
[ -e /dev/kfd ] && echo "/dev/kfd present (amdkfd compute)" || echo "/dev/kfd absent"
if have amd-smi; then run 20 amd-smi static --asic --vbios 2>/dev/null; fi

section L6 "VA-API"
if have vainfo; then
  for n in /dev/dri/renderD*; do
    [ -e "$n" ] || continue
    echo "-- render node $n"
    timeout 20 vainfo --display drm --device "$n" 2>&1 | scrub
  done
else missing vainfo libva-utils; fi
have vdpauinfo && run 20 vdpauinfo

section L7 "FFmpeg hwaccels and per-codec round trips"
if have ffmpeg; then
  run 10 ffmpeg -hide_banner -hwaccels
  echo "\$ ffmpeg -encoders (hardware)"
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -aE '_(vaapi|vulkan|amf)\b' | scrub
  if [ "$MEDIA" -eq 1 ]; then
    RN=$(ls /dev/dri/renderD* 2>/dev/null | head -1)
    SRC="$TMP/src.y4m"
    ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 2 -pix_fmt yuv420p "$SRC"
    ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 2 -pix_fmt yuv420p10le "$TMP/src10.y4m"
    enc() { # enc <name> <encoder> <api> <input> <extra...>
      local name="$1" encoder="$2" api="$3" in="$4"; shift 4
      local out="$TMP/$name.mkv" args=()
      case "$api" in
        vaapi)  args=(-vaapi_device "$RN" -i "$in" -vf "format=${PIXF:-nv12},hwupload") ;;
        vulkan) args=(-init_hw_device vulkan=vk -filter_hw_device vk -i "$in" -vf "format=${PIXF:-nv12},hwupload") ;;
      esac
      if timeout 60 ffmpeg -hide_banner -loglevel error -y "${args[@]}" -c:v "$encoder" "$@" -frames:v 30 "$out" 2>"$TMP/err"; then
        echo "ENC ok    $name ($encoder) $(stat -c %s "$out") bytes"
      else
        echo "ENC FAIL  $name ($encoder): $(head -c 300 "$TMP/err" | tr '\n' ' ' | scrub)"
      fi
    }
    PIXF=nv12 enc h264_vaapi h264_vaapi vaapi "$SRC"
    PIXF=nv12 enc hevc_vaapi hevc_vaapi vaapi "$SRC"
    PIXF=p010 enc hevc10_vaapi hevc_vaapi vaapi "$TMP/src10.y4m" -profile:v main10
    PIXF=nv12 enc av1_vaapi  av1_vaapi  vaapi "$SRC"
    PIXF=nv12 enc h264_vulkan h264_vulkan vulkan "$SRC"
    PIXF=nv12 enc hevc_vulkan hevc_vulkan vulkan "$SRC"
    PIXF=nv12 enc av1_vulkan  av1_vulkan  vulkan "$SRC"
    # Software references for decode tests (VP9 has no hardware encoder on VCN).
    timeout 120 ffmpeg -hide_banner -loglevel error -y -i "$SRC" -c:v libvpx-vp9 -b:v 2M -deadline realtime -frames:v 30 "$TMP/vp9_sw.mkv" 2>/dev/null \
      && echo "ENC ok    vp9_sw (libvpx-vp9)" || echo "ENC skip  vp9_sw (libvpx-vp9 not available)"
    timeout 120 ffmpeg -hide_banner -loglevel error -y -i "$SRC" -c:v libsvtav1 -preset 12 -frames:v 30 "$TMP/av1_sw.mkv" 2>/dev/null \
      && echo "ENC ok    av1_sw (libsvtav1)" || echo "ENC skip  av1_sw (libsvtav1 not available)"
    for f in "$TMP"/*.mkv; do
      [ -s "$f" ] || continue
      for hw in vaapi vulkan; do
        if [ "$hw" = vaapi ]; then dargs=(-hwaccel vaapi -hwaccel_device "$RN" -hwaccel_output_format vaapi)
        else dargs=(-init_hw_device vulkan=vk -hwaccel vulkan -hwaccel_device vk -hwaccel_output_format vulkan); fi
        # ffmpeg silently falls back to software decode; treat any hwaccel setup failure as FAIL.
        if timeout 60 ffmpeg -hide_banner -loglevel verbose -xerror "${dargs[@]}" -i "$f" -f null - 2>"$TMP/err" \
           && ! grep -qaE 'Failed setup|does not support|hwaccel initiali[sz]ation returned error|No device available|Failed to initiali[sz]e|falling back' "$TMP/err"; then
          echo "DEC ok    $(basename "$f" .mkv) via $hw"
        else
          grep -aE 'Failed setup|does not support|returned error|No device|Failed to initiali|falling back' "$TMP/err" > "$TMP/err2"; mv "$TMP/err2" "$TMP/err"
          echo "DEC FAIL  $(basename "$f" .mkv) via $hw: $(head -c 200 "$TMP/err" | tr '\n' ' ' | scrub)"
        fi
      done
    done
  fi
else missing ffmpeg ffmpeg; fi

section L8 "Display: DRM connectors and properties (VRR, HDR, max bpc, colorspace, DSC)"
for c in /sys/class/drm/card*-*; do
  [ -r "$c/status" ] || continue
  echo "connector ${c##*/}: $(cat "$c/status") enabled=$(cat "$c/enabled" 2>/dev/null)"
  [ "$(cat "$c/status")" = connected ] && head -3 "$c/modes" 2>/dev/null | sed 's/^/  mode /'
  if [ -s "$c/edid" ] && have edid-decode; then
    # Only capability lines, never the serial or the manufacture fields.
    edid-decode "$c/edid" 2>/dev/null | grep -aE 'Display Product Name|EDID Structure Version|DisplayID|Adaptive-Sync|VRR|FreeSync|HDR Static Metadata|Electro optical|Colorimetry Data|BT2020|Maximum Clock|Max TMDS|SCDS|FRL|DSC|Max FRL|Vertical|Native|Preferred' \
      | grep -aviE 'serial|manufactur|week|year' | head -40 | sed 's/^/  edid /'
  elif [ -s "$c/edid" ]; then missing edid-decode "v4l-utils or edid-decode"; fi
done
if have drm_info; then
  timeout 20 drm_info 2>/dev/null | grep -aE 'Connector|vrr_capable|VRR_ENABLED|HDR_OUTPUT_METADATA|max bpc|Colorspace|content type|Content Protection|link-status|Driver:|DRM_CAP|Plane|Format' \
    | scrub | head -150
elif have modetest; then
  timeout 20 modetest -M amdgpu -c 2>/dev/null | grep -aE '^[0-9]|vrr_capable|HDR_OUTPUT_METADATA|max bpc|Colorspace|value:' | scrub | head -150
else missing "drm_info or modetest" "drm_info / libdrm"; fi
if [ "$(id -u)" -eq 0 ]; then
  for dri in /sys/kernel/debug/dri/*; do
    [ -r "$dri/amdgpu_firmware_info" ] || continue
    echo "-- $dri/amdgpu_firmware_info"; scrub < "$dri/amdgpu_firmware_info"
    for conn in "$dri"/DP-* "$dri"/HDMI-A-*; do
      [ -d "$conn" ] || continue
      for f in dsc_clock_en dp_dsc_fec_support link_settings vrr_range output_bpc dp_max_bpc hdcp_sink_capability; do
        [ -r "$conn/$f" ] && echo "  ${conn##*/}/$f: $(tr '\n' ' ' < "$conn/$f" | head -c 300)"
      done
    done
  done
else echo "(not root: skipping debugfs firmware/DSC reads)"; fi

section L9 "Browser GPU report"
echo "Manual: open chrome://gpu and about:support (Firefox); or open tools/probes/web-gpu-report.html in each browser and save the text."
CHROME=""; for b in chromium google-chrome-stable google-chrome; do have "$b" && { CHROME="$b"; break; }; done
if [ "$BROWSER" -eq 1 ] && [ -n "$CHROME" ]; then
  echo "\$ $CHROME --headless=new --dump-dom web-gpu-report.html (Vulkan + WebGPU flags)"
  timeout 60 "$CHROME" --headless=new --user-data-dir="$TMP/chrome" --enable-unsafe-webgpu \
    --enable-features=Vulkan,WebGPU --use-angle=vulkan --virtual-time-budget=8000 \
    --dump-dom "file://$HERE/web-gpu-report.html" 2>/dev/null \
    | sed -n '/<pre id="out">/,/<\/pre>/p' | sed -e 's/<[^>]*>//g' | scrub
elif [ "$BROWSER" -eq 1 ]; then missing chromium chromium; fi
for b in firefox chromium google-chrome-stable; do have "$b" && echo "browser: $("$b" --version 2>/dev/null | head -1)"; done

echo; echo "## END"

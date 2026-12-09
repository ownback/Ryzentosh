#!/usr/bin/env bash
# RB-0010 Linux GPU API probe (Omarchy on the Ryzentosh machine, booted via Limine).
#
# Read-only. Installs nothing, changes no setting, writes only to a private temp dir that it deletes.
# Missing tools are reported as "MISSING: <tool> (package)" so the owning thread can decide on installs.
# No identity output: every line goes through scrub (UUIDs, serials, MACs, private IPv4, EDID serial
# fields and the home path are dropped or masked). Mesa may still write its per-user shader cache.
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
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/rb0010-probe.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
trap 'rm -rf "$TMP"; exit 130' INT TERM

# Drop identity-bearing lines; mask MAC and private/tailnet IPv4 shapes; hide the home path.
# (Only private ranges are masked so that four-part version numbers such as 1.4.0.0 survive.)
scrub() {
  grep -aviE 'uuid|serial|luid|mac addr|hwaddr|product_serial|chassis_serial|ip address' \
    | sed -E -e "s#${HOME}#~#g" -e 's#/home/[^/ ]*#~#g' \
        -e 's/[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}/<mac>/g' \
        -e 's/(^|[^0-9.])(10|127)(\.[0-9]{1,3}){3}([^0-9.]|$)/\1<ipv4>\4/g' \
        -e 's/(^|[^0-9.])192\.168(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\3/g' \
        -e 's/(^|[^0-9.])172\.(1[6-9]|2[0-9]|3[01])(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\4/g' \
        -e 's/(^|[^0-9.])100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])(\.[0-9]{1,3}){2}([^0-9.]|$)/\1<ipv4>\4/g'
}
have() { command -v "$1" >/dev/null 2>&1; }
missing() { echo "MISSING: $1${2:+ ($2)}"; }
section() { printf '\n## %s %s\n' "$1" "$2"; }
run() { # run <timeout-seconds> <cmd...>; prints the command, its output and its exit code
  local t="$1"; shift
  echo "\$ $*"
  timeout "$t" "$@" 2>&1
  local rc=$?
  [ "$rc" -ne 0 ] && echo "[exit $rc]"
  return 0
}
sysread() { [ -r "$1" ] && tr '\n' ' ' < "$1" 2>/dev/null; }
# pci_of <render-node>: "0000:03:00.0 1002:744c" for /dev/dri/renderD128
pci_of() {
  local s="/sys/class/drm/${1##*/}/device"
  echo "$(basename "$(readlink -f "$s")") $(sed 's/^0x//' "$s/vendor" 2>/dev/null):$(sed 's/^0x//' "$s/device" 2>/dev/null)"
}

main() {
section L0 "System"
echo "probe: RB-0010 linux-gpu-probe v2"
echo "date_utc: $(date -u +%Y-%m-%dT%H:%MZ)"
echo "kernel: $(uname -r)"
[ -r /etc/os-release ] && grep -E '^(NAME|VERSION_ID|BUILD_ID)=' /etc/os-release
echo "euid: $( [ "$(id -u)" -eq 0 ] && echo root || echo user )"
echo "session: ${XDG_SESSION_TYPE:-unknown} ${XDG_CURRENT_DESKTOP:-}"
# Arch names; "was not found" lines are expected for the ones not installed.
have pacman && pacman -Q mesa vulkan-radeon vulkan-icd-loader libva libva-utils ffmpeg linux-firmware \
  clinfo opencl-mesa opencl-rusticl-mesa rocm-hip-runtime hip-runtime-amd rocminfo vulkan-tools mesa-utils 2>&1

section L1 "PCI GPUs, link state, IP discovery"
for d in /sys/bus/pci/devices/*; do
  cls=$(cat "$d/class" 2>/dev/null); ven=$(cat "$d/vendor" 2>/dev/null)
  case "$cls" in 0x03*) ;; *) continue ;; esac
  dev=$(cat "$d/device"); rev=$(cat "$d/revision" 2>/dev/null)
  echo "gpu ${d##*/} ${ven}:${dev} rev ${rev} class ${cls} driver $(basename "$(readlink -f "$d/driver" 2>/dev/null)" 2>/dev/null)"
  for f in current_link_speed current_link_width max_link_speed max_link_width \
           mem_info_vram_total mem_info_vis_vram_total power_dpm_force_performance_level; do
    [ -r "$d/$f" ] && echo "  $f: $(sysread "$d/$f")"
  done
  # ip_discovery/die/<n>/ holds numeric hw-id dirs plus name symlinks (GC, DMU, UVD, VCE, MP0, MP1, …,
  # amdgpu_discovery.c hw_id_names[]); each has one dir per instance with major/minor/revision.
  for die in "$d"/ip_discovery/die/*; do
    [ -d "$die" ] || continue
    for ip in "$die"/*; do
      [ -L "$ip" ] || continue
      for inst in "$ip"/*; do
        [ -r "$inst/major" ] || continue
        echo "  ip die${die##*/} ${ip##*/}#${inst##*/}: $(cat "$inst/major").$(cat "$inst/minor").$(cat "$inst/revision") harvest $(cat "$inst/harvest" 2>/dev/null)"
      done
    done
  done
done
if [ -r /proc/cpuinfo ]; then grep -m1 'model name' /proc/cpuinfo; fi

section L2 "Vulkan (loader, ICDs, per-device extensions)"
ls /usr/share/vulkan/icd.d/ /etc/vulkan/icd.d/ 2>/dev/null
if have vulkaninfo; then
  run 30 vulkaninfo --summary
  # Selected device extensions, listed per physical device (so lavapipe cannot mask a missing RADV one).
  echo "\$ vulkaninfo (selected device extensions, per GPU)"
  timeout 60 vulkaninfo 2>/dev/null | awk '
    /^GPU[0-9]+:/ { gpu = $1; sub(":", "", gpu); next }
    gpu != "" && /deviceName[ \t]*=/ { n = $0; sub(/.*= */, "", n); name[gpu] = n }
    gpu != "" && match($0, /VK_(KHR|EXT|AMD|VALVE)_(ray_tracing_pipeline|ray_query|acceleration_structure|ray_tracing_position_fetch|mesh_shader|fragment_shading_rate|cooperative_matrix|descriptor_buffer|mutable_descriptor_type|shader_object|device_generated_commands|video_queue|video_decode_queue|video_encode_queue|video_decode_h264|video_decode_h265|video_decode_av1|video_decode_vp9|video_encode_h264|video_encode_h265|video_encode_av1|hdr_metadata|present_wait2|present_wait|pipeline_binary)/) {
      e = substr($0, RSTART, RLENGTH); if (!((gpu, e) in seen)) { seen[gpu, e] = 1; list[gpu] = list[gpu] " " e }
    }
    END { for (g in name) printf "%s %s:%s\n", g, name[g], (g in list ? list[g] : " (none of the selected)") }' \
    | sort | fold -s -w 220
else missing vulkaninfo vulkan-tools; fi

section L3 "OpenGL / GLES / EGL"
if have glxinfo; then run 20 glxinfo -B; else missing glxinfo mesa-utils; fi
if have eglinfo; then run 20 eglinfo -B; else missing eglinfo mesa-utils; fi
echo "zink check (MESA_LOADER_DRIVER_OVERRIDE=zink):"
z=""
if have glxinfo && [ -n "${DISPLAY:-}" ]; then
  z=$(MESA_LOADER_DRIVER_OVERRIDE=zink timeout 20 glxinfo -B 2>&1 | grep -aE 'renderer string|core profile version|compatibility profile version')
elif have eglinfo; then
  z=$(MESA_LOADER_DRIVER_OVERRIDE=zink timeout 20 eglinfo -B 2>&1 | grep -aE 'OpenGL core profile renderer|OpenGL core profile version' | head -4)
fi
[ -n "$z" ] && echo "$z" || echo "zink: no renderer reported (zink failed, or no glxinfo/eglinfo)"

section L4 "OpenCL (rusticl / ROCm / Clover)"
ls /etc/OpenCL/vendors/ 2>/dev/null
if have clinfo; then
  run 30 clinfo -l
  echo "\$ clinfo (selected, RUSTICL_ENABLE=radeonsi)"
  RUSTICL_ENABLE=radeonsi timeout 30 clinfo 2>/dev/null \
    | grep -aE 'Platform Name|Platform Version|Device Name|Device Version|Driver Version|Device OpenCL C Version|Max compute units|Global memory size|Max memory allocation|Device Extensions' \
    | cut -c1-400
else missing clinfo clinfo; fi

section L5 "ROCm / HIP"
if have rocminfo; then
  timeout 30 rocminfo 2>&1 | grep -aE 'Marketing Name|  Name:|Compute Unit|gfx|Device Type|ISA' | head -40
else missing rocminfo "rocminfo (ROCm)"; fi
if have hipconfig; then run 20 hipconfig --version; run 20 hipconfig --platform; else missing hipconfig "hip-runtime-amd (ROCm)"; fi
[ -e /dev/kfd ] && echo "/dev/kfd present (amdkfd compute)" || echo "/dev/kfd absent"
if have amd-smi; then run 20 amd-smi static --asic --vbios; fi

section L6 "VA-API"
if have vainfo; then
  for n in /dev/dri/renderD*; do
    [ -e "$n" ] || continue
    echo "-- render node $n = $(pci_of "$n")"
    timeout 20 vainfo --display drm --device "$n" 2>&1
  done
else missing vainfo libva-utils; fi
have vdpauinfo && run 20 vdpauinfo

section L7 "FFmpeg hwaccels and per-codec round trips (per render node)"
if have ffmpeg; then
  run 10 ffmpeg -hide_banner -hwaccels
  echo "\$ ffmpeg -encoders (hardware)"
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -aE '_(vaapi|vulkan|amf)\b'
  if [ "$MEDIA" -eq 1 ]; then
    SRC="$TMP/src.y4m"; SRC10="$TMP/src10.y4m"
    ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 30 -pix_fmt yuv420p "$SRC"
    # 10-bit y4m needs -strict -1 (ffmpeg refuses yuv420p10le in y4m otherwise).
    ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 30 -pix_fmt yuv420p10le -strict -1 "$SRC10"
    # Software references for the decode tests (VP9 has no hardware encoder on VCN).
    timeout 120 ffmpeg -hide_banner -loglevel error -y -i "$SRC" -c:v libvpx-vp9 -b:v 2M -deadline realtime -frames:v 30 "$TMP/vp9_sw.mkv" 2>/dev/null \
      && echo "ENC ok    vp9_sw (libvpx-vp9)" || { rm -f "$TMP/vp9_sw.mkv"; echo "ENC skip  vp9_sw (libvpx-vp9 not available)"; }
    timeout 120 ffmpeg -hide_banner -loglevel error -y -i "$SRC" -c:v libsvtav1 -preset 12 -frames:v 30 "$TMP/av1_sw.mkv" 2>/dev/null \
      && echo "ENC ok    av1_sw (libsvtav1)" || { rm -f "$TMP/av1_sw.mkv"; echo "ENC skip  av1_sw (libsvtav1 not available)"; }
    for RN in /dev/dri/renderD*; do
      [ -e "$RN" ] || continue
      ND="$TMP/${RN##*/}"; mkdir -p "$ND"
      echo "-- render node $RN = $(pci_of "$RN") (Vulkan device derived from this DRM node)"
      VK=(-init_hw_device "drm=dr:$RN" -init_hw_device vulkan=vk@dr)
      enc() { # enc <name> <encoder> <api> <input> <pixfmt> <extra...>
        local name="$1" encoder="$2" api="$3" in="$4" pf="$5"; shift 5
        local out="$ND/$name.mkv" args=()
        case "$api" in
          vaapi)  args=(-vaapi_device "$RN" -i "$in" -vf "format=$pf,hwupload") ;;
          vulkan) args=("${VK[@]}" -filter_hw_device vk -i "$in" -vf "format=$pf,hwupload") ;;
        esac
        if timeout 60 ffmpeg -hide_banner -loglevel error -y "${args[@]}" -c:v "$encoder" "$@" -frames:v 30 "$out" 2>"$TMP/err"; then
          echo "ENC ok    $name ($encoder) $(stat -c %s "$out") bytes; stream: $(ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,coded_width,coded_height,width,height -of default=nw=1 "$out" 2>/dev/null | tr '\n' ' ')"
        else
          rm -f "$out"
          echo "ENC FAIL  $name ($encoder): $(head -c 300 "$TMP/err" | tr '\n' ' ')"
        fi
      }
      enc h264_vaapi   h264_vaapi  vaapi  "$SRC"   nv12
      enc hevc_vaapi   hevc_vaapi  vaapi  "$SRC"   nv12
      enc hevc10_vaapi hevc_vaapi  vaapi  "$SRC10" p010 -profile:v main10
      enc av1_vaapi    av1_vaapi   vaapi  "$SRC"   nv12
      enc h264_vulkan  h264_vulkan vulkan "$SRC"   nv12
      enc hevc_vulkan  hevc_vulkan vulkan "$SRC"   nv12
      enc hevc10_vulkan hevc_vulkan vulkan "$SRC10" p010 -profile:v main10
      enc av1_vulkan   av1_vulkan  vulkan "$SRC"   nv12
      for f in "$ND"/*.mkv "$TMP"/*_sw.mkv; do
        [ -s "$f" ] || continue
        for hw in vaapi vulkan; do
          if [ "$hw" = vaapi ]; then dargs=(-hwaccel vaapi -hwaccel_device "$RN" -hwaccel_output_format vaapi)
          else dargs=("${VK[@]}" -hwaccel vulkan -hwaccel_device vk -hwaccel_output_format vulkan); fi
          # ffmpeg silently falls back to software decode; treat any hwaccel setup failure as FAIL.
          if timeout 60 ffmpeg -hide_banner -loglevel verbose -xerror "${dargs[@]}" -i "$f" -f null - 2>"$TMP/err" \
             && ! grep -qaE 'Failed setup|does not support|hwaccel initiali[sz]ation returned error|No device available|Failed to initiali[sz]e|falling back' "$TMP/err"; then
            echo "DEC ok    $(basename "$f" .mkv) via $hw"
          else
            echo "DEC FAIL  $(basename "$f" .mkv) via $hw: $(grep -aE 'Failed setup|does not support|returned error|No device|Failed to initiali|falling back|Error' "$TMP/err" | head -c 200 | tr '\n' ' ')"
          fi
        done
      done
    done
  fi
else missing ffmpeg ffmpeg; fi

section L8 "Display: DRM connectors and properties (VRR, HDR, max bpc, colorspace, DSC, FRL)"
for c in /sys/class/drm/card*-*; do
  [ -r "$c/status" ] || continue
  echo "connector ${c##*/}: $(cat "$c/status") enabled=$(cat "$c/enabled" 2>/dev/null)"
  [ "$(cat "$c/status")" = connected ] && head -3 "$c/modes" 2>/dev/null | sed 's/^/  mode /'
  # sysfs reports size 0 for edid, so test the readable length instead of [ -s ].
  if [ "$(wc -c 2>/dev/null < "$c/edid" || echo 0)" -gt 0 ]; then
    if have edid-decode; then
      # Only capability lines, never the serial or the manufacture fields.
      edid-decode "$c/edid" 2>/dev/null | grep -aE 'Display Product Name|EDID Structure Version|DisplayID|Adaptive-Sync|VRR|FreeSync|HDR Static Metadata|Electro optical|Colorimetry Data|BT2020|Maximum Clock|Max TMDS|SCDS|FRL|DSC|Max FRL|Vertical|Native|Preferred' \
        | grep -aviE 'serial|manufactur|week|year' | head -40 | sed 's/^/  edid /'
    else missing edid-decode "v4l-utils or edid-decode"; fi
  fi
done
if have drm_info; then
  timeout 20 drm_info 2>/dev/null | grep -aE 'Connector|vrr_capable|VRR_ENABLED|HDR_OUTPUT_METADATA|max bpc|Colorspace|content type|Content Protection|link-status|Driver:|DRM_CAP|Plane|Format' \
    | head -150
elif have modetest; then
  timeout 20 modetest -M amdgpu -c 2>/dev/null | grep -aE '^[0-9]|vrr_capable|HDR_OUTPUT_METADATA|max bpc|Colorspace|value:' | head -150
else missing "drm_info or modetest" "drm_info / libdrm"; fi
if [ "$(id -u)" -eq 0 ]; then
  for dri in /sys/kernel/debug/dri/*; do
    [ -r "$dri/amdgpu_firmware_info" ] || continue
    echo "-- $dri/amdgpu_firmware_info"; cat "$dri/amdgpu_firmware_info"
    for conn in "$dri"/DP-* "$dri"/HDMI-A-*; do
      [ -d "$conn" ] || continue
      # link_settings…max_bpc from amdgpu_dm_debugfs.c; output_bpc, vrr_range from DRM core (drm_debugfs.c); missing ones are skipped
      for f in link_settings dsc_clock_en dp_dsc_fec_support max_bpc output_bpc vrr_range hdcp_sink_capability; do
        [ -r "$conn/$f" ] && echo "  ${conn##*/}/$f: $(tr '\n' ' ' < "$conn/$f" | head -c 300)"
      done
    done
  done
else echo "(not root: skipping debugfs firmware/DSC reads; HDMI FRL rate is only visible there or in dmesg)"; fi

section L9 "Browser GPU report"
echo "Manual: open chrome://gpu and about:support (Firefox); or open tools/probes/web-gpu-report.html in each browser and save the text."
CHROME=""; for b in chromium google-chrome-stable google-chrome; do have "$b" && { CHROME="$b"; break; }; done
if [ "$BROWSER" -eq 1 ] && [ -n "$CHROME" ]; then
  echo "\$ $CHROME --headless=new --dump-dom web-gpu-report.html (Vulkan + WebGPU flags, best effort)"
  echo "(headless: the page's 5-10 s timeouts run on virtual time, so a 'timed out' here is not proof; confirm in a real window)"
  # The page writes every line into <pre id="out"> as it goes, so a hung step still leaves earlier results.
  TMPDIR="$TMP" timeout 120 "$CHROME" --headless=new --user-data-dir="$TMP/chrome" --enable-unsafe-webgpu \
    --enable-features=Vulkan,WebGPU --use-angle=vulkan --virtual-time-budget=90000 \
    --dump-dom "file://$HERE/web-gpu-report.html" 2>/dev/null > "$TMP/dom.html"
  out=$(tr '\n' '\036' < "$TMP/dom.html" | sed -n 's/.*<pre id="out"[^>]*>\([^<]*\)<\/pre>.*/\1/p' | tr '\036' '\n')
  if [ -z "$out" ] || [ "$out" = "running…" ]; then
    echo "headless run produced no report; use the manual path above"
  else
    printf '%s\n' "$out" | sed -e 's/&amp;/\&/g' -e 's/&lt;/</g' -e 's/&gt;/>/g' -e 's/&quot;/"/g'
    printf '%s\n' "$out" | grep -q '^done: true' \
      || echo "INCOMPLETE: the headless dump ended before the page finished; use the manual window run for U6"
  fi
elif [ "$BROWSER" -eq 1 ]; then missing chromium chromium; fi
for b in firefox chromium google-chrome-stable; do have "$b" && echo "browser: $("$b" --version 2>/dev/null | head -1)"; done

echo; echo "## END"
}

main 2>&1 | scrub

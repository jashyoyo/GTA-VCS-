#!/bin/bash
# JASH GTA VCS PORTMASTER - launcher (RK3326: R36S, G80CA clone; dArkOS first)
# Native Linux build of the GTA Vice City Stories PSP recompilation.

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

source $controlfolder/control.txt
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls

GAMEDIR="/$directory/ports/gtavcs"
cd "$GAMEDIR" || exit 1

> "$GAMEDIR/log.txt" && exec > >(tee "$GAMEDIR/log.txt") 2>&1
echo "JASH GTA VCS PortMaster - $(date)"
echo "device: ${DEVICE_NAME:-?} cfw: ${CFW_NAME:-?} arch: ${DEVICE_ARCH:-$(uname -m)} glibc: $(ldd --version 2>&1 | head -1)"

# ---- user-supplied game data (never shipped in this package) -----------------
# Expected SHA-256 of the decrypted EBOOT.ELF the recompiled code was generated from.
EXPECTED_SHA=fee2e86c7fe457ab6da463d9fdc16f156a0900adcdaa2fd260206c11907c5d65
fail() {
  echo "ERROR: $1"
  printf "\033c" > /dev/tty0 2>/dev/null
  echo "$1" > /dev/tty0 2>/dev/null
  command -v pm_message >/dev/null 2>&1 && pm_message "$1"
  sleep 8
  command -v pm_finish >/dev/null 2>&1 && pm_finish
  exit 1
}
# Either layout works: game/EBOOT.ELF (this port) or upstream's
# game/PSP_GAME/SYSDIR/EBOOT_DECRYPTED.ELF.
ELF=""
for c in "game/EBOOT.ELF" "game/PSP_GAME/SYSDIR/EBOOT_DECRYPTED.ELF"; do
  [ -f "$GAMEDIR/$c" ] && { ELF="$c"; break; }
done
[ -n "$ELF" ] || fail "Missing game/EBOOT.ELF - see README.md (Prepare-Game.ps1)."
[ -d "$GAMEDIR/game/PSP_GAME/USRDIR" ] || fail "Missing game/PSP_GAME/USRDIR - see README.md."
echo "executable: $ELF"
if [ ! -f "$GAMEDIR/skip-sha-check" ]; then
  ACTUAL_SHA=$(sha256sum "$GAMEDIR/$ELF" | cut -d' ' -f1)
  [ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || fail "EBOOT.ELF is not the expected version (sha256 $ACTUAL_SHA)."
fi

# ---- environment ---------------------------------------------------------------
export LD_LIBRARY_PATH="$GAMEDIR/libs.aarch64:$LD_LIBRARY_PATH"
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
export PSPRECOMP_CONFIG="$GAMEDIR/config/VCSNative.ini"
export MESA_SHADER_CACHE_DIR="$GAMEDIR/conf/mesa-cache"
mkdir -p "$MESA_SHADER_CACHE_DIR"

# Tuning (all overridable from the shell or by editing this file)
export VCS_FPS_CAP=${VCS_FPS_CAP:-30}          # the game does not wait for vblank itself
export VCS_SMOOTH_CLOCK=${VCS_SMOOTH_CLOCK:-1}
export VCS_GLES_SCALE=${VCS_GLES_SCALE:-100}   # 25-100: % of the internal resolution; lower = faster
export VCS_STICK_DEADZONE=${VCS_STICK_DEADZONE:-0.15}
export VCS_QUIT_COMBO_MS=${VCS_QUIT_COMBO_MS:-1000}  # hold Select+Start; 0 = off

# Select+Start also quits through gptokeyb (kills the process by name).
$GPTOKEYB "VCSNative" -c "$GAMEDIR/vcs.gptk" &
command -v pm_platform_helper >/dev/null 2>&1 && pm_platform_helper "$GAMEDIR/VCSNative" >/dev/null

chmod +x "$GAMEDIR/VCSNative" 2>/dev/null
echo "starting VCSNative"
./VCSNative "$ELF" game
echo "VCSNative exited with $?"

command -v pm_finish >/dev/null 2>&1 && pm_finish
killall gptokeyb 2>/dev/null
printf "\033c" > /dev/tty0 2>/dev/null

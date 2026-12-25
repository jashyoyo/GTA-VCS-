# JASH GTA VCS PORTMASTER

Native Linux (aarch64) PortMaster port of GTA Vice City Stories, built from the PSP
recompilation project. It is **not** PPSSPP or an emulator.
Targets: R36S and G80CA clone (RK3326), first OS: dArkOS4Clones. Screen: 640x480 (read at runtime).

## Honest status

* Source changes (`patches/0020-*.patch`) compile for aarch64 (GCC 12 and 13). Not linked or run by the author.
* **Never tested on a device.** Whether the screen, input, audio and speed work is unknown until you try.
  Expect to send back `log.txt` (in `roms/ports/gtavcs/`) from the first run.
* `tools/Prepare-Game.ps1` is untested PowerShell.

## 1. Build the ZIP (Windows, browser only - no WSL, no Linux PC)

The build runs on GitHub's free 64-bit ARM runners. It needs a **public** repository.

1. Create a GitHub account, then a new **public** repository.
2. Upload everything from this folder (drag and drop into "Add file > Upload files"; keep the folders).
   If `.github/workflows/build.yml` does not upload, use "Add file > Create new file", type
   `.github/workflows/build.yml` as the name and paste the file's content.
3. Repository > **Actions** > "Build JASH GTA VCS PortMaster" > **Run workflow**.
4. Wait (expect roughly 30-60 min). Download the artifact `gtavcs-jash-portmaster`; unzip it once with 7-Zip
   to get `gtavcs-jash-portmaster.zip`.
5. If the build log ends with "needs GLIBC_x.y, newer than bookworm's", tell me; do not ignore it.

## 2. Get the decrypted EBOOT (your own game)

The port needs the game's `EBOOT.BIN` **decrypted to an ELF** whose SHA-256 is
`fee2e86c7fe457ab6da463d9fdc16f156a0900adcdaa2fd260206c11907c5d65`. Decryption is not included
(upstream does not ship it either). Options: the `pspdecrypt` tool (https://github.com/John-K/pspdecrypt;
check its Releases for a Windows build), or PPSSPP's developer option to dump the decrypted EBOOT
(menu names vary by version). The hash check tells you whether you got the right file.

## 3. Prepare the game folder (PowerShell on Windows)

```powershell
.\tools\Prepare-Game.ps1 -Iso "D:\psp\VCS.iso" -DecryptedElf "D:\psp\EBOOT.ELF" -Destination "D:\vcs-game"
```
(`-PspGameFolder` instead of `-Iso` if you already extracted the disc. 7-Zip is used for the ISO. CSO/PBP: convert to ISO first.)

## 4. Install

1. With 7-Zip, extract `gtavcs-jash-portmaster.zip` into the SD card's `roms\ports\` (dArkOS: the `ports` folder of the games card).
   You get `JASH GTA VCS.sh` and the `gtavcs` folder.
2. Copy the contents of `D:\vcs-game` into `gtavcs\game\` (so `gtavcs\game\EBOOT.ELF` and `gtavcs\game\PSP_GAME\USRDIR` exist).
3. Restart EmulationStation > Ports > **JASH GTA VCS**.

Quit: hold **Select+Start** (about 1 s).
Settings: `gtavcs/config/VCSNative.ini` (ShowFPS is on for testing). Speed knobs at the top of `JASH GTA VCS.sh`:
`VCS_GLES_SCALE` (lower = faster), `VCS_FPS_CAP`.
Debug: `gtavcs/log.txt`. To skip the EBOOT hash check (development only) create an empty file `gtavcs/skip-sha-check`.

## What changed from the GA36-MB / goodluckOS version

Removed: `glos-gpu`, `mali.ko`, `libMali`, `fbpan.so`, bundled Debian libs, Mali-400 shader-cache binaries, `start.sh`,
the 32-bit armhf build and its identity fastmem (32-bit only). Changed: the GLES 2 backend now gets its screen and
context from SDL2 (KMSDRM), the quit combo works in-process, guest memory uses `memfd_create`.
Build: aarch64, Debian bookworm, no PGO (the old profile data is for armhf).

See `NOTICE.md` for credits and licences.

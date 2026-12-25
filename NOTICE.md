# Credits and licences

JASH GTA VCS PORTMASTER is an adaptation layer. Nearly all of the work is not ours:

| Component | Author | Licence |
|---|---|---|
| vice-city-stories-recomp (recompiler, runtime, host code, generated units) at `8d15d83` - https://github.com/OverkillLabs3/vice-city-stories-recomp | OverkillLabs3 / PSPRecomp contributors | MIT (`licenses/psprecomp.LICENSE.txt`) |
| glOSports-gtavcs-psp (19 patches: GLES 2 backend, ARM handheld tuning) at `ddf31dc` - https://github.com/nyakaspeter/glOSports-gtavcs-psp | nyakaspeter and the glOSports-gtavcs-psp authors | MIT (`licenses/glOSports-gtavcs-psp.LICENSE.txt`) |
| FFmpeg 7.1.2 (LGPL build, shared libraries, unmodified) - https://github.com/FFmpeg/FFmpeg | FFmpeg developers | LGPL-2.1+ (`FFmpeg-COPYING.LGPLv2.1.txt` in the package; source = the tag above) |
| SDL2, Mesa/EGL/GLES | on the device | zlib / MIT |
| Patch `0020` (SDL2/KMSDRM display, quit combo, memfd) and the PortMaster packaging | JASH | MIT, same as upstream |

Patches 0001-0019 are NOT copied into this repository; the build downloads them from their author's repository at the pinned commit.

## Game data and Rockstar code

No game data is included or distributed. You supply your own copy of GTA Vice City Stories.

`VCSNative` contains code *recompiled from Rockstar's game executable* (the generated units in
the upstream repository). That code is Rockstar's and is not covered by the MIT licences above.
The upstream project decided to publish it; this repository does not contain it (the build
downloads it). Do not publish a finished `gtavcs-jash-portmaster.zip`; keep it for your own devices.

"Grand Theft Auto" and "Vice City Stories" are trademarks of Take-Two / Rockstar. This is an unofficial fan project.

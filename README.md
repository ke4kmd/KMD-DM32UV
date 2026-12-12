# KMD DM-32UV
Independent Baofeng DM-32UV radio development project by KE4KMD. The repository has its own version history, documentation and build workflow. It requires no hotspot software or server.

## CPS
The recovered v0.3.2 Python editor supports offline project editing and optional APRS.fi lookup. It cannot read or write the radio or install firmware. With Python 3.12 and Tk installed, run `python CPS/KMD_CPS.py` or open `CPS/START_KMD_CPS.bat` on Windows.

## Firmware
The Firmware directory contains the APRS development specification. The recovered project has no verified custom firmware source or flashable KMD image. The illustrations in Docs show proposed screens. Keep manufacturer files, backups and personal settings outside the repository.

## Windows build
The workflow is adapted from packaging kit v0.3.3. In GitHub Actions, select **Build KMD CPS Windows EXE**, then **Run workflow**. A successful run provides a Windows executable as a workflow artifact. Test it separately before distributing it. The workflow does not publish a release or build firmware.

## Documentation
Docs contains the v0.3.2 user manual, README, release notes and screen concepts.

# KMD DM-32UV 0.4.0 BETA

**Start with the Windows x64 ZIP.** Extract it and run KMD_CPS.exe to try the editor without connecting a radio. KMD_Branding.exe is optional. It creates an English copy of your existing Baofeng CPS with KMD menu labels. You supply the original application. The Windows programs are unsigned.

- Choose row colors for FM, DMR, P25 and NXDN. Save your project to keep them.
- Try APRS and the satellite sky view. Press Esc to return. Refresh satellite elements before use.
- Export receive-only YAML for review in RadioFoundry. The example contains 40 US CB receive channels and 223.500 MHz FM receive. Keep original .data files in the stock editor.
- The desktop viewer uses samples or imported messages. The companion does not directly write or flash a radio.

**Firmware developers only.** The firmware ZIP contains a codec-free DM-32UV development BIN, the source patch, build script and notices. This is replacement firmware based on RadioFoundry commit 0cfa1058. The original Baofeng updater cannot install this raw BIN. The proprietary AMBE voice codec is excluded, so this download alone cannot provide DMR voice. Do not flash it as a factory update. The added 222–225 MHz and CB ranges are receive-only.

**Test coverage.** Desktop source tests passed on Windows. The C-SKY build was reproduced without any stock firmware. Host checks covered the 40 CB frequencies, receive-only flags and example YAML import. No physical radio was tested. Hardware compatibility, reception, recovery, on-air audio and the packaged Windows executables remain unverified.

Read the included README for setup. Use SHA256SUMS.txt to verify downloads. Report issues with the version and hardware revision. Leave credentials, radio backups and personal data out of public issues.

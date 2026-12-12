# KMD DM-32UV 0.4.0 BETA
Independent KE4KMD project for the Baofeng DM-32UV. This project has no dependency on KMD HOTSPOT.

[Beta notes and test limits](Docs/RELEASE-0.4.0-BETA.md) · [Screenshots](Docs/Screens) · [Receive-only example](Docs/US-CB-and-223500-RX.yaml)

## Keep your original CPS
Download and extract the Windows x64 ZIP from [public releases](https://github.com/ke4kmd/KMD-DM32UV/releases). Run KMD_Branding.exe for a new English copy of your installed Baofeng CPS. Select its installation folder and a separate destination. The utility changes labels in en.bf and selects English in cps.ini. It leaves the original executable, installer and installation unchanged. Use the supplied 240 × 320 BMP with the manufacturer's picture tool only on a compatible stock radio. Source users can run Branding/brand.py with Python 3 and Tk.

Open DMR CPS.exe in the copied folder for original stock programming. KMD_CPS.exe opens the companion, with a Baofeng CPS button to open the original program. From source on Windows run CPS/START_KMD_CPS.bat with Python 3.12 and the Python launcher installed. First launch installs sgp4 into a local virtual environment.

## Use the companion
- Public → Row colors sets each mode's row background. Save the project to retain colors and observer coordinates. The stock program's own grid is unchanged.
- Digital → DMR, P25 or NXDN filters the list and sets the mode when adding a channel. P25 NAC uses hexadecimal. NXDN RAN uses decimal 0–63. Choose 4800 or 9600 for NXDN.
- Analog → APRS setup defaults to 144.390 MHz and 100.0 Hz TX tone. Tick the inclusion box for YAML. The APRS page shows imported or sample messages. Use APRS.fi for a separate manual internet lookup. Press Esc to leave full screen.
- Satellites → Sky view uses decimal latitude and longitude, west negative. Refresh CelesTrak or import a current amateur TLE file. SGP4 predicts the sky every second. Red marks old or future elements. Orbital visibility does not imply an active transmitter.
- The two receive preset buttons add 40 US CB channels and one example 223.500 MHz channel. All YAML channels start receive-only. On the KMD firmware, the FM placeholder at a CB frequency selects AM reception automatically. Sensitivity in both additional ranges is unverified.

## Data transfer
Save the full project as JSON. Export YAML creates a receive-only channel and zone list for review in the [RadioFoundry editor](https://radiofoundry.org/codeplug/). Include APRS to add an FM revert channel and position profile. The file carries mode parameters, talkgroups, frequencies, FM bandwidth, APRS path, SSID and comment. It omits personal IDs, the caller directory, notes, power, orbital records, theme and beacon timing. Check your radio ID, APRS callsign, tone, rate and permissions separately. The web editor can flag expanded frequencies against upstream band limits. Inspect all warnings. Opening a file can replace the current editor model. Back up the radio and preserve calibration first. Never send this YAML to factory CPS. Direct USB writes from the companion are unavailable.

## Radio firmware
This is a separate RadioFoundry-based build. It does not patch the proprietary Baofeng firmware. Stock CPS cannot program this replacement image. No physical handset has been tested. Do not use the Baofeng stock updater for the raw development BIN.
- Menu 8 opens APRS heard stations. Hold OK on the row for settings, also available under Tools. Tune the FM APRS channel for decoding. AFSK packets at 144.390 MHz use a switchable 100 Hz TX tone. Keep packet reception open. Beaconing is off by default.
- Menu 9 opens satellite tracking. Hold OK for predicted passes. Install current compatible FM satellite elements using RadioFoundry Tools → Satellite TLE Update and provide a valid position and UTC time. The radio calculates positions locally. It does not fetch live data from the internet.
- Radio colors use the built-in theme and accent menu. The default accent is blue. DMR, conventional P25, NXDN, GPS, APRS and satellite support are compiled in.
- 222–225 MHz and US CB are receive-only. CB transmission is unsupported. The experimental AM receiver is untested outside the normal air band.

## Reproduce
Run python CPS/test_kmd.py with Tk, a desktop and sgp4 installed. Firmware/build.sh retrieves [RadioFoundry 0cfa1058](https://github.com/RadioFoundry/RadioFoundry/tree/0cfa10583f1c4d5e44633226294352b1d3872bc9) and its pinned dependencies, applies Firmware/kmd.patch and builds dm32 with C-SKY GCC 14.2 on PATH. Public builds omit the proprietary voice codec. RadioFoundry licensing and authorship are preserved in Firmware. The older Docs archive describes version 0.3.2 only.

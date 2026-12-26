# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Updated to CAS BACnet Stack 6.x `1cafa459` (6.4.0, 2026-12-25); no example code
  changed. The PICS Firmware Revision is now 6.4.0.0.
- **VeriBACnet project** refreshed on stack 6.4.0: 70 tests selected, was 61. The run on 2026-12-25 (VeriBACnet 0.22.0, unattended): 44 PASS, 26 SKIP, 0 FAIL.
  `tests/veribacnet/RESULTS.md` still describes an earlier run.

## [1.4.0] - 2026-12-09

### Changed

- Updated to CAS BACnet Stack 6.x `343774c8` (6.3.0, 2026-12-09). The PICS
  Firmware Revision is now 6.3.0.0, and the VeriBACnet project (device snapshot,
  EPICS and IUT description) is re-captured from the 6.3.0 build.
- **README** in the series' section order, with a "What is the B-ACDC profile?"
  section, a "Wire Tests" section listing every script, links to bacnetstack.com
  (the B-ACDC profile, each BIBB, object types, building, presets,
  troubleshooting, DeviceCommunicationControl, the references) and the
  regenerated profile table. The Build section names the
  `STACK_OPTION_PROFILE_B_ACDC` preset and what it leaves out.
- **main.cpp** sections numbered 1..6 by what they do (no section 0: the
  Access Door constants are part of section 1); the property-callback, Access
  Door, Network Port and run-loop comments link the matching bacnetstack.com
  pages; a static_assert keeps the Description within 255 octets.
- **TODO, TUTORIAL, PICS, objects.json, tests, AGENTS:** plain words ("what a
  B-ACDC is for", "when it fails", "simulation", "client"), no private stack
  links, internal tool runs, history notes or internal stack file names;
  copy-source notes moved to AGENTS.md.
- **The DeviceCommunicationControl password is now `--dcc-password <string>`**
  (default `""`, no password required), as in the rest of the series; the
  `DCC_PASSWORD` constant and `PasswordAccepted()` are gone, replaced by
  `common/`'s `ParseDccPasswordArg()` and `PasswordMatches()`. `--help` lists
  it, and a start-up line says when a password is set (never what it is).
  `tests/dcc_test.py` starts the example with `--dcc-password olive` and checks
  that line; `configuration_test.py` checks `--help` lists the option.
- README and AGENTS.md name the `common/` helper version 3.7.0.
- `tests/discovery_test.py` describes the three Network Port reads instead of
  citing B-SS-CPP issue numbers.
- `common/` 3.7.0 also keeps the device clock it hands the stack
  (`SetClockOffsetSeconds`, `GetDeviceTime`), for the examples that execute
  TimeSynchronization; this example does not, so nothing changes here.
- `wiretest/` (the series' shared test harness) updated from 0.6.0 to 0.7.0. It
  only adds helpers; the Wire Tests are unchanged.
- CI: the checkout no longer leaves the access token in `.git/config`
  (`persist-credentials: false`). The Wire Tests step is named "Wire Tests": it
  runs every script in `tests/`, not only discovery.
- docs/PICS.md gives Firmware Revision 6.1.2.0, the stack this example is built
  on.

### Fixed

- **DM-DCC-B, which B-ACDC requires, is implemented** (#13): the
  DeviceCommunicationControl service is enabled, its callback checks the
  password (`PasswordAccepted()`, against the `DCC_PASSWORD` constant, `olive`)
  and a wrong or missing password is refused SECURITY / password-failure. The
  README, PICS and main.cpp header list it, and `tests/dcc_test.py` checks it.
- The dead Network Port `APDU_Length` branch in `GetPropertyUnsignedInteger`
  is removed: the stack answers it.
- The Get-callback comment no longer says a declined `Object_Name` reads
  "undefined" (it reads `Object <type>,<instance>`).
- **The VeriBACnet project matches this build again**, so its 7.1.1 and 7.1.3
  pass (they failed). The device snapshot is re-captured; the EPICS and IUT
  description give Firmware_Revision 6.1.2.0 (they had 6.0.23.0), and the EPICS
  lists the Network Port's BBMD_Accept_FD_Registrations,
  BBMD_Broadcast_Distribution_Table and BBMD_Foreign_Device_Table, which stack
  6.1.2 lists on every BACnet/IP port it can make a BBMD (Table 12-71.3,
  footnote 4).
- The VeriBACnet project lists DM-DCC-B and DeviceCommunicationControl, which
  the example has executed since the 2026-12-04 decisions, and the EPICS gives
  the Device's current Protocol_Services_Supported.

## [1.3.1] - 2026-11-02

Built on CAS BACnet Stack 6.x (`1e7dffe2b`).

### Changed

- **CAS BACnet Stack updated** to 6.x (`1e7dffe2b`). At this version the stack
  no longer gives the example an address for a broadcast it sends on its own,
  such as the I-Am that answers a Who-Is; the vendored helper chooses it (next
  item).
- **Vendored `common/` updated to 3.6.1.** A broadcast the stack sends without
  a destination address (a network layer message, or an unconfirmed I-Am or
  I-Have) is broadcast on the subnet and also sent unicast to the last client
  heard from on another UDP port of the same host, so a tool running beside
  the example still hears the answer. Event notifications and BBMD-forwarded
  messages are not copied. See `common/CHANGELOG.md`.
- **README**: the "Verify by hand" step for an out-of-range door value names
  the Error the device answers (fixed in 1.3.0); the profile example table is
  the same in every example, with the five blocked examples marked with their
  open stack issue.
- **TODO.md** brought up to date for this version.

## [1.3.0] - 2026-10-27

Built on CAS BACnet Stack 6.x (`69b6249f`, 6.0.23).

### Added

- **`--deviceName <text>`** sets the Device's `Object_Name` at start-up (1 to 255
  bytes, no control characters), as BACnet requires it to be configurable and
  unique on the internetwork. The default, "Chipkin Example B-ACDC", is unchanged
  and the name cannot be written over BACnet.
- **Automated self-test** `tests/configuration_test.py` covers the new option.

### Changed

- **`--help` lists only the options this example reads.** It no longer lists
  `--dcc-password` (this door controller does not execute
  DeviceCommunicationControl), and `--xml` (print each frame as XML) now works.
- **PICS: segmentation is `segmented-both`** (Max_Segments_Accepted 16), and
  Database_Revision is 6, as the stack counts the objects added at start-up
  (cl. 12.11). The Access Door table in the PICS is now generated in full.
- **Wire tests default to this example's own port, 47831.**

### Fixed

- **An out-of-range Access Door `Present_Value` now gets Error PROPERTY /
  VALUE_OUT_OF_RANGE** (cl. 15.9.1.3.1) instead of a Reject.
- **Requests no longer go unanswered on Windows** in rare timing cases (shared
  `common/` 3.5.0).

## [1.2.0] - 2026-10-16

The example now performs the B-ACDC Profile Function: it locks, unlocks and
re-locks a door.

Built on CAS BACnet Stack 6.x (`64b2cfac5`, 6.0.23).

### Added

- **The door re-locks itself.** `pulseUnlock` and `extendedPulseUnlock` are
  relinquished after `Door_Pulse_Time` / `Door_Extended_Pulse_Time` (cl. 12.26.16,
  12.26.17), and a pulse written below a higher-priority command is relinquished
  at once (cl. 12.26.4).
- **Door simulation:** a lock relay follows the commanded `Present_Value`, and a
  door-position contact is moved by new keys `o` (open or shut), `f` (force open)
  and `p` (badge: `pulseUnlock` at priority 8). `Door_Status` reports the contact,
  `Lock_Status` the relay, and `Secured_Status` is derived per cl. 12.26.14.
- **`Door_Alarm_State`:** `forcedOpen` when the door opens while commanded `lock`;
  `doorOpenTooLong` when it stays open past `Door_Open_Too_Long_Time` (cl. 12.26.19).
  No event notifications are sent.
- **Writable properties:** `Door_Pulse_Time`, `Door_Extended_Pulse_Time`,
  `Door_Open_Too_Long_Time` and `Out_Of_Service`. While out of service, `Door_Status`,
  `Lock_Status` and `Door_Alarm_State` are writable (cl. 12.26.9).
- Every door state change is printed on the console.
- **Automated self-tests** under `tests/` (pulse re-lock, priority arbitration,
  out-of-range refusal, forced-open and open-too-long, simulation keys, and a
  discovery test that reads every property of every object).
- **PICS** rows for `Door_Alarm_State` and the writable properties.

### Changed

- **Device renamed** from "Rainbow" to "Chipkin Example B-ACDC" so examples on one
  network can be told apart. Object names such as "Bronze" are unchanged.
- **Protocol_Revision is 30** (the documentation said 24).
- **Known limitation:** an out-of-range `Present_Value` was answered with a Reject
  rather than Error VALUE_OUT_OF_RANGE (fixed in a later stack).
- Shared `common/` updated to 3.4.0: a broadcast addressed to the socket's own
  address goes to the subnet broadcast.

### Fixed

- **Application_Software_Version and Firmware_Revision** report the real build
  version and stack version instead of a fixed "1.0.0".

## [1.1.0] - 2026-09-15

First tagged release: a B-ACDC (Access Control Door Controller) tutorial example
in C++.

### Added

- **DS-RP-B / DS-WP-B:** ReadProperty and WriteProperty.
- **DS-ACAD-B:** Access Door 1 "Cobalt", commandable through a 16-slot
  `Priority_Array` with `Relinquish_Default` of `lock`, so an uncommanded door rests
  locked. It serves the required pulse timings (3.0 s, 10.0 s, open-too-long 30.0 s),
  `Reliability`, and the optional `Door_Status`, `Lock_Status` and `Secured_Status`.
  A `Present_Value` outside 0..3 is rejected.
- **DM-DDB-B / DM-DOB-B:** Who-Is/I-Am and Who-Has/I-Have, plus an I-Am broadcast
  at start-up.
- Base objects: Device 389011, Analog Input 1 "Bronze", Binary Input 1 "Emerald",
  Multi-State Input 1 "Hot Pink", and Network Port 1 "Vermilion".
- README, AGENTS.md and CC0-1.0 LICENSE.

### Changed

- **Built on CAS BACnet Stack 6.x (`abd4cee1`, 6.0.21), linked as a static
  library.** The stack's property callbacks gained a trailing `errorCode`
  out-parameter, and `BACnetStack_AddNetworkPortObjectWithNetworkNumber` is
  replaced by `BACnetStack_AddNetworkPortObject`. The stack is loaded through the
  adapter (`LoadBACnetFunctions()` at the top of `main()`).

### Notes

- Not implemented, because B-ACDC does not require them: ReadPropertyMultiple,
  SubscribeCOV, alarms and events, scheduling, trending, DeviceCommunicationControl.

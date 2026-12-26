# BACnet B-ACDC (Access Control Door Controller) - C++ example

A minimal, copy-paste-friendly example showing how to implement the BACnet
**B-ACDC (Access Control Door Controller)** device profile in C++ using the
[CAS BACnet Stack](https://store.chipkin.com/services/stacks/bacnet-stack).
It listens on **BACnet/IP (UDP 47808)**, answers **ReadProperty** and
**WriteProperty** requests, is discoverable via **Who-Is / I-Am**, obeys a
password-checked **DeviceCommunicationControl**, and runs one **commandable
Access Door** the way a door controller does: a client locks, unlocks or
**pulse-unlocks** it, the door **re-locks itself** when the pulse time runs out,
and it reports when the door is **forced open** or **held open too long**. The
lock relay and door contact it drives are [simulated](#the-door-simulation);
everything BACnet does with them is real.

**[Download a prebuilt binary](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP/releases)**
(Windows and Linux x64) - or build it yourself, see [Build](#build) below.

- **[TUTORIAL.md](TUTORIAL.md)** - how to extend this example and how to review
  it for conformance. Read it when you start turning this into your own device.
- **[docs/PICS.md](docs/PICS.md)** - the Protocol Implementation Conformance
  Statement: every object, every property, and who answers it.

> **Versions:** this document describes **example v1.4.0**, built and verified
> against **CAS BACnet Stack 6.4.0** (`6.x` @ `1cafa459b`), at
> **Protocol_Revision 30**, with the vendored `common/` helper at **v3.7.0**.
> Running the example prints all three - if what it prints disagrees with this
> line, trust the program and check `CHANGELOG.md`.

## What is the B-ACDC (Access Control Door Controller) profile?

**B-ACDC (BACnet Access Control Door Controller)**, defined in Annex L.7 of
ANSI/ASHRAE 135, is the device that sits at a door: it drives the lock and
watches the door, and a client tells it when to let someone through. Its one
distinguishing object is the **Access Door**, whose `Present_Value` is the
command - lock, unlock, or a timed pulse unlock.

A B-ACDC answers **ReadProperty** and **WriteProperty**, executes
**DeviceCommunicationControl**, and is discoverable. It does not require
**ReadPropertyMultiple / WritePropertyMultiple**, **COV**, **alarming / event
reporting**, **scheduling**, or **trending**, and this example implements none
of them on purpose. A door controller that also reports access *events* is a
**B-ACC** / **B-AACC** - a different profile with its own example.

**But it is still a full BACnet device.** Even this profile must present the
standard object model - a **Device** object, a **Network Port** object (every
device needs one), and its own objects - and each object must expose all of its
**required properties**. The CAS BACnet Stack generates most of those
automatically (Object_Identifier, Object_Type, Status_Flags, Object_List,
Protocol_*, ...); this example supplies the handful that are
application-specific. The result is conformant for **Protocol_Revision 30**.
[docs/PICS.md](docs/PICS.md) lists every property and who answers it.

More: [the B-ACDC profile](https://bacnetstack.com/documentation/profiles/b-acdc/) on
bacnetstack.com, and [all the profiles](https://bacnetstack.com/profiles/).

## The device this example creates

```
Device 389011  "Chipkin Example B-ACDC"   (Vendor 389 - Chipkin Automation Systems)
    │
    ├── Analog Input 1       "Bronze"      Present_Value  21.5    (REAL, degrees Celsius; read-only)
    ├── Binary Input 1       "Emerald"     Present_Value  active  (0 = inactive / 1 = active; read-only)
    ├── Multi-State Input 1  "Hot Pink"    Present_Value  1       (state, 1..3; read-only)
    ├── Access Door 1        "Cobalt"      Present_Value  lock    (commandable - lock / unlock / pulse; re-locks itself)
    └── Network Port 1       "Vermilion"   the BACnet/IP port     (required on every device)
```

The three sensor objects are read-only. The **Access Door** is the one object
that makes this a B-ACDC: its `Present_Value`
is not stored directly, but resolved by the stack from a 16-slot
**`Priority_Array`** plus a **`Relinquish_Default`** of `lock` - a
`WriteProperty(Present_Value, value, priority)` sets a slot, `NULL` relinquishes
it, and the stack reports the highest-priority non-null slot (or
`Relinquish_Default`) as the effective value. A fire-alarm system can command
the door at a high priority and a badge reader at a low one, and BACnet decides
who wins. `Present_Value` is a **BACnetDoorValue**: `0` = lock, `1` = unlock,
`2` = pulseUnlock, `3` = extendedPulseUnlock.

## The scenario: a door that locks itself again

What a B-ACDC is for, in one sentence: **it locks a door, unlocks it when told
to, and locks it again.** This example does that for any BACnet client: an
access control panel, a fire-alarm interface, a commissioning tool, or the
Python client in [`tests/`](tests/README.md):

1. The client writes `Present_Value` = `pulseUnlock` at priority 8 (what an
   access panel sends when someone badges in). The lock relay opens:
   `Lock_Status` = `unlocked`, `Secured_Status` = `unsecured`,
   `Current_Command_Priority` = 8.
2. Someone walks through: `Door_Status` = `opened`.
3. After `Door_Pulse_Time` (3.0 s by default) the controller **relinquishes
   priority 8 by itself** - `Priority_Array[8]` reads NULL, `Present_Value`
   falls back to `lock`, the relay locks. That is clause 12.26.16 of
   ANSI/ASHRAE 135-2024: the Present_Value "shall be automatically
   relinquished at the priority that established the PULSE_UNLOCK command".
   `extendedPulseUnlock` does the same on `Door_Extended_Pulse_Time`.
4. **When it fails - held open.** If the door is still open
   `Door_Open_Too_Long_Time` after it re-locked, `Door_Alarm_State` reads
   `doorOpenTooLong` (12.26.19). Shut it and it returns to `normal`.
5. **When it fails - forced open.** If the door opens while it is commanded
   `lock` - nobody was let in - `Door_Alarm_State` reads `forcedOpen` until it
   shuts.
6. **A management station quiets the controller (DM-DCC-B).**
   DeviceCommunicationControl `disable-initiation`, with the password, stops
   the controller initiating messages; it still answers requests. `enable`
   turns that back on. A wrong or missing password answers SECURITY /
   `password-failure`.

A pulse written *below* a higher-priority command (a fire-alarm `unlock` at
priority 5, say) is acknowledged and relinquished at once, as 12.26.4 requires;
a pulse *above* one wins while it runs and then hands the door back to it.
Every one of these steps is printed on the console as it happens.

The door does not send **event notifications** about its alarms: event
reporting is optional for a B-ACDC, and a door controller that reports access
events is a B-ACC / B-AACC. The alarm is in `Door_Alarm_State` for anyone who
reads it.

### The door simulation

A real door controller has a lock relay (a GPIO output driving the strike or
maglock) and a door-position contact (a reed switch on a GPIO input). This
example has neither, so it **simulates** them - not BACnet code, in section 2
of [`main.cpp`](main.cpp):

- the **lock relay** follows the commanded `Present_Value` (open for
  `unlock` / `pulseUnlock` / `extendedPulseUnlock`), and is what `Lock_Status`
  reports;
- the **door contact** is moved from the keyboard - `o` opens and shuts the
  door, `f` forces it open - and is what `Door_Status` reports;
- `p` is a **badge reader** wired to the controller: a local `pulseUnlock` at
  priority 8, the same command an access panel would send over BACnet.

To port the example to hardware, replace the relay and contact variables with
your GPIO and keep everything else. A client can also simulate the door
**over BACnet**, the standard way: write `Out_Of_Service` = TRUE and
`Door_Status`, `Lock_Status` and `Door_Alarm_State` become writable, and the
alarm logic responds to written values "as if those changes had occurred to
the physical door" (12.26.9). The Wire Tests use exactly that.

### Communication control (DM-DCC-B)

DeviceCommunicationControl is password-checked: the callback in `main.cpp`
compares the request's password with the one set by `--dcc-password`
(`CASExampleHelper::PasswordMatches()`; the default, `""`, requires none). The
password crosses the wire in plaintext. The stack runs the
enable/disable state machine and the optional re-enable timer. At
Protocol_Revision 30 the stack refuses the deprecated plain `disable` with
`service-request-denied`; use `disable-initiation`. This door controller
initiates little besides its start-up I-Am, and an I-Am that answers a Who-Is is
still sent while initiation is disabled.

More: [DeviceCommunicationControl](https://bacnetstack.com/documentation/using-the-stack/device-communication-control/)
on bacnetstack.com.

## What this example supports

The example implements exactly the capabilities below - and nothing more, which
is the point of a profile example. Because this profile's BIBBs are a superset
of the **B-GENERAL** baseline, a conformant device necessarily satisfies
**B-GENERAL** too - that is subsumption, not a second claim.

### BIBBs (BACnet Interoperability Building Blocks)

These six are what the B-ACDC profile requires. DS-ACAD-B is the profile's
defining BIBB.

| BIBB | Description | Supported |
|------|-------------|:---------:|
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Data Sharing - ReadProperty - B | ✅ |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Data Sharing - WriteProperty - B | ✅ |
| [DS-ACAD-B](https://bacnetstack.com/documentation/bibbs/ds-acad-b/) | Data Sharing - Access Control Access Door - B | ✅ |
| [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Device Management - Dynamic Device Binding - B | ✅ |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Device Management - Dynamic Object Binding - B | ✅ |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | Device Management - DeviceCommunicationControl - B | ✅ |

**Deliberately not included** - a B-ACDC does not require them, so a faithful
profile example leaves them out: ReadPropertyMultiple, SubscribeCOV, alarms and
events, scheduling, and trending. A door controller that also reports access
*events* is a **B-ACC** / **B-AACC** - a different profile with its own example.

### Services (executed / B-side)

| Service | Notes |
|---------|-------|
| ReadProperty | Responds to property reads (DS-RP-B). |
| WriteProperty | Accepts a door command into the Priority_Array, the door's three timing properties, and `Out_Of_Service` (DS-WP-B, DS-ACAD-B). While the door is out of service, also `Door_Status`, `Lock_Status` and `Door_Alarm_State`. |
| DeviceCommunicationControl | `enable` and `disable-initiation`, with the `--dcc-password` password (DM-DCC-B). |
| Who-Is / I-Am | Answers Who-Is with I-Am, and broadcasts an I-Am on start-up (DM-DDB-B). |
| Who-Has / I-Have | Answers Who-Has with I-Have (DM-DOB-B). |

### Object types

| Object type | Instance | Name |
|-------------|:--------:|------|
| Device | 389011 | Chipkin Example B-ACDC |
| Analog Input | 1 | Bronze |
| Binary Input | 1 | Emerald |
| Multi-State Input | 1 | Hot Pink |
| Access Door | 1 | Cobalt |
| Network Port | 1 | Vermilion |

Every required property of every object, and who answers it, is in
[docs/PICS.md](docs/PICS.md). More about each object type:
[object types](https://bacnetstack.com/documentation/objects/) on bacnetstack.com.

## Requires the CAS BACnet Stack (licensed product)

This example **builds against the CAS BACnet Stack, which is a commercial Chipkin
product** - it is not free or open source, and there is no public/trial build.
The stack is referenced here as the **private** git submodule
`submodules/cas-bacnet-stack`; you can only fetch and build it once you have a CAS
BACnet Stack license and access to that repository.

**To get the CAS BACnet Stack (and access to build this example), contact
Chipkin:** <https://store.chipkin.com/services/stacks/bacnet-stack> or
sales@chipkin.com.

You do not need a stack licence to *read* this example, or to run a
[prebuilt release binary](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP/releases).
The licence is what lets you *build* it - that is the part the stack submodule
gates.

## What's in this repository

This is a **self-contained** project. It ships:

- `main.cpp` - the example device.
- `common/` - the shared helper (UDP, callbacks, CLI, keyboard) vendored in.
- `CMakeLists.txt` - the build, the same on Windows, Linux, and macOS.
- `docs/PICS.md` - the conformance statement.
- `docs/objects.json` - source for `docs/PICS.md`'s generated object tables.
- `TODO.md` - known limits, and what this example leaves out on purpose.
- `tests/` - the [Wire Tests](#wire-tests), and `wiretest/`, the shared Python
  harness they are written against (vendored, like `common/`).
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack as a git submodule**
  (private; requires a license - see above). Its sources are compiled into the
  executable, so there is no library or DLL to build, ship, or install.

## Prerequisites

- A C++17 compiler (MSVC, GCC, or Clang).
- CMake >= 3.15.
- Git (to fetch the stack submodule).

### Windows

- **C++ compiler** - install
  [Visual Studio Community](https://visualstudio.microsoft.com/downloads/)
  (free) and select the **"Desktop development with C++"** workload.
- **CMake** - from <https://cmake.org/download/>, or `winget install Kitware.CMake`.

### Linux / macOS

- Debian/Ubuntu: `sudo apt install build-essential cmake git`
- macOS: `xcode-select --install` and `brew install cmake`

## Build

CMake only, and the same two commands on every platform:

```bash
git clone --recursive https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP.git
cd BACnetProfileExample-B-ACDC-CPP

cmake -B build -S .
cmake --build build --config Release
```

Already cloned without `--recursive`? Run `git submodule update --init --recursive`
first - the build needs the stack submodule.

> **The first build takes a few minutes** - it compiles the entire CAS BACnet
> Stack (~600 source files) into the executable. Rebuilds after that are
> incremental and take seconds.

If your CAS BACnet Stack lives somewhere other than the bundled submodule, point
CMake at it: `cmake -B build -S . -D CAS_STACK_DIR=/path/to/cas-bacnet-stack`.

More: [Building the examples](https://bacnetstack.com/documentation/getting-started/building-the-examples/)
and [stack presets](https://bacnetstack.com/documentation/configuration/presets/)
on bacnetstack.com. This example builds with the stack's default options. For a
smaller build, the `STACK_OPTION_PROFILE_B_ACDC` preset turns on the services
B-ACDC requires (DeviceCommunicationControl beside the core services) and the
Access Door object type; choose the example's other object types (Analog,
Binary and Multi-State Input, Network Port) yourself.

## Run

```bash
# Linux / macOS
./build/BACnetExampleBACDC

# Windows
.\build\Release\BACnetExampleBACDC.exe
```

Expected output:

```
BACnet B-ACDC (Access Control Door Controller) Example - C++ v1.4.0
CAS BACnet Stack version: 6.4.0.0
Common helper (common/) version: 3.7.0
FYI: Listening for BACnet/IP on UDP port 47808 (Network Port 1).
TX 21 bytes to 192.168.3.255:47808 (broadcast) (Network Port 1) - Unconfirmed: I-Am
FYI: Device 389011 ("Chipkin Example B-ACDC") ready. Vendor ID 389. Press 'h' for help.
FYI: Access Door 1 (Cobalt) starts lock, door shut. WriteProperty its Present_Value (0=lock, 1=unlock, 2=pulseUnlock, 3=extendedPulseUnlock) to command it.
FYI: the lock relay and door contact are a SIMULATION - keys o / f / p (h for help).
```

A badge (`p`) with the door opened (`o`) and left open prints:

```
Badge: Access Door 1 (Cobalt) <- pulseUnlock @ priority 8, re-locks in 3.0 s
Access Door 1 (Cobalt): Present_Value lock -> pulseUnlock
Simulation: lock relay energised (door unlocked) -> Lock_Status unlocked
Access Door 1 (Cobalt): Secured_Status unsecured
Simulation: door contact OPEN
Access Door 1 (Cobalt): Door_Status opened
Access Door 1 (Cobalt): pulseUnlock @ priority 8 expired - relinquished (12.26.16)
Access Door 1 (Cobalt): Present_Value pulseUnlock -> lock
Simulation: lock relay released (door locked) -> Lock_Status locked
Access Door 1 (Cobalt): Door_Alarm_State normal -> doorOpenTooLong
```

The `TX` line is the start-up I-Am the device broadcasts to announce itself. It
goes to the **local subnet broadcast** address (here `192.168.3.255`, computed
from the Network Port's interface), not the global `255.255.255.255`. As clients
talk to the device you'll see `RX ... bytes from ...` and `TX ... bytes to ...`
lines showing the traffic, and a DeviceCommunicationControl prints a line such
as `DeviceCommunicationControl: disable-initiation (keep responding) (indefinitely)`.

The device listens on UDP **47808** (BACnet/IP). Allow that port through your
firewall. To use a different port, pass `--port` (see below).

> **A wall of red `Error:` lines at start-up is expected and is not your bug** -
> it is the stack's own debug logging (the device hearing its own broadcast I-Am,
> and a one-time BACnet/SC UUID notice). [TUTORIAL.md](TUTORIAL.md#troubleshooting)
> explains both. More: [Troubleshooting](https://bacnetstack.com/documentation/getting-started/troubleshooting/)
> and [debug logging](https://bacnetstack.com/documentation/using-the-stack/debug-logging/)
> on bacnetstack.com.

### Command-line options

| Option | Default | Meaning |
|--------|---------|---------|
| `--port <n>` | `47808` | UDP port to listen on (BACnet/IP). |
| `--deviceID <n>` | `389011` | The device's BACnet instance number (BACnet requires this to be configurable). |
| `--deviceName <text>` | `Chipkin Example B-ACDC` | The Device object's `Object_Name`, 1..255 bytes, no control characters. It must be unique across the BACnet internetwork, so give every unit its own (BACnet requires it to be configurable, like the instance). An invalid value prints a warning and keeps the default. |
| `--dcc-password <string>` | none | Require this password on DeviceCommunicationControl. Prints a `FYI: ... requires a password` line at start-up (never the password). |
| `--xml` | off | Print every received and sent BACnet message as an indented XML block instead of a one-line summary (very verbose; for protocol debugging). |
| `--help`, `-h` | - | Show usage and exit. |
| `--version` | - | Print the example, stack, and `common/` helper versions, then exit. |

### Interactive commands

While the example runs, these keys are available:

| Key | Action |
|-----|--------|
| `h` | Show the version information and this command list. |
| `q` | Quit. |
| up arrow | Increase Analog Input 1 (`Bronze`) by 1.1. |
| down arrow | Decrease Analog Input 1 (`Bronze`) by 1.1. |
| `o` | Simulation: open / shut the door (the door contact). |
| `f` | Simulation: force the door open, whatever the lock is doing. |
| `p` | Simulation: present a badge - `pulseUnlock` at priority 8. |

## Verify

Use a BACnet client such as the
[**CAS BACnet Explorer**](https://store.chipkin.com/products/tools/cas-bacnet-explorer):

1. **Discover** - send a **Who-Is**. The device replies with **I-Am** from
   instance **389011** (vendor **389**). It also broadcasts an I-Am at start-up.
2. **Browse the object model** - the device shows six objects: the Device
   (`Chipkin Example B-ACDC`), the three sensors, the Access Door (`Cobalt`), and the Network
   Port (`Vermilion`). Reading the Device's `Object_List` returns all six.
3. **Read the Access Door** - ReadProperty `Access Door 1` -> `Present_Value`
   returns `lock` (nothing has commanded it, so it rests at
   `Relinquish_Default`).
4. **Command it** - WriteProperty `Access Door 1` `Present_Value` = `1` (unlock)
   at **priority 8** -> read it back: `unlock`. `Lock_Status` now reads
   `unlocked` and `Secured_Status` reads `unsecured`.
5. **Confirm command arbitration** - WriteProperty `Present_Value` = `0` (lock)
   at **priority 1** -> the door reads `lock`: priority 1 outranks the
   priority-8 unlock, even though the unlock came later.
6. **Relinquish** - WriteProperty `Present_Value` = `NULL` at priority 1 -> the
   door returns to `unlock` (slot 8 is still commanded). WriteProperty `NULL` at
   priority 8 too -> every slot is now null, so the door falls back to
   `Relinquish_Default` = `lock`.
7. **Confirm validation** - WriteProperty `Present_Value` = `9` -> refused with
   Error PROPERTY / `value-out-of-range` (cl. 15.9.1.3.1).
8. **Pulse** - WriteProperty `Present_Value` = `2` (pulseUnlock) at priority 8,
   read `Present_Value` at once (`pulseUnlock`) and again after
   `Door_Pulse_Time` (3.0 s): `lock`, `Priority_Array[8]` NULL.
9. **The alarms** - press `o` with the door locked: `Door_Alarm_State` reads
   `forcedOpen`; `o` again to shut it. Or badge (`p`), open (`o`) and wait
   `Door_Open_Too_Long_Time` (30 s) past the re-lock: `doorOpenTooLong`.
10. **DeviceCommunicationControl** - start the example with
    `--dcc-password olive`. Send `disable-initiation` with a wrong
    password: Error SECURITY / `password-failure`. Send it with the password
    `olive`: SimpleACK; the device still answers reads, writes and Who-Is.
    Send `enable` with the password to resume.

For a property-by-property review against the conformance statement, see
[TUTORIAL.md](TUTORIAL.md).

## Wire Tests

The **Wire Tests** are the checks above, automated: Python scripts that start the
example and act as a BACnet client, talking to it over BACnet/IP (UDP) from
outside, as a real controller would. Python 3 standard library only.

| Script | What it proves |
|---|---|
| `discovery_test.py` | Who-Is, the Device's `Object_List`, then for every object its `Property_List` and a ReadProperty of every property it lists - every read comes back as a value. |
| `configuration_test.py` | `--deviceID` and `--deviceName` set the Device's identity; `--help` lists the options the example reads (`--dcc-password` among them), and `--xml` prints XML. |
| `pulse_test.py` | **What a B-ACDC is for.** `pulseUnlock` and `extendedPulseUnlock` are relinquished at their own priority after their own times: `Priority_Array` slot NULL, `Present_Value` `lock`, relay locked. |
| `arbitration_test.py` | Priority arbitration between a pulse and another command in both directions; a value that is not a BACnetDoorValue is refused. |
| `door_alarm_test.py` | **When it fails.** Forced open and held open too long, driven over BACnet with `Out_Of_Service`. |
| `door_keys_test.py` | The simulation's own keys (`o`, `f`, `p`), observed over BACnet (Linux/macOS; skipped on Windows). |
| `dcc_test.py` | Started with `--dcc-password olive`: DeviceCommunicationControl with a wrong or missing password is refused SECURITY / `password-failure`; with the right one, `disable-initiation` and `enable` are accepted and the device keeps answering. |

Run them all:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBACDC          # Linux/macOS
python tests\run_wire_tests.py --exe build\Release\BACnetExampleBACDC.exe   # Windows
```

It ends with `ALL WIRE TESTS PASSED` (exit 0). CI runs it on Linux after the
smoke test. [tests/README.md](tests/README.md) says what each check proves, and
shows that each check fails with its feature removed.

## The BACnet profile example series

<!-- PROFILE-TABLE:BEGIN (the same table is in every example repository: change them all together) -->
There is one example repository per standardized device profile in ASHRAE 135-2024 Annex L. An example marked ⛔ is blocked: the stack cannot yet perform that profile's function through its public API, and the example's README says what it does today. Pick the profile your device claims, then the language you build in. "Ask" means the example hasn't been built yet for that language - [contact Chipkin](https://store.chipkin.com/contact-us) if you need one.

### Controllers (Annex L.4)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-SS**](https://bacnetstack.com/documentation/profiles/b-ss/) Smart Sensor | [B-SS-CPP](https://github.com/chipkin/BACnetProfileExample-B-SS-CPP) | [B-SS-Node](https://github.com/chipkin/BACnetProfileExample-B-SS-Node) | [B-SS-CS](https://github.com/chipkin/BACnetProfileExample-B-SS-CS) | [B-SS-Rust](https://github.com/chipkin/BACnetProfileExample-B-SS-Rust) | [B-SS-Python](https://github.com/chipkin/BACnetProfileExample-B-SS-Python) | [B-SS-Go](https://github.com/chipkin/BACnetProfileExample-B-SS-Go) |
| [**B-SA**](https://bacnetstack.com/documentation/profiles/b-sa/) Smart Actuator | [B-SA-CPP](https://github.com/chipkin/BACnetProfileExample-B-SA-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ASC**](https://bacnetstack.com/documentation/profiles/b-asc/) Application Specific Controller | [B-ASC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ASC-CPP) | [B-ASC-Node](https://github.com/chipkin/BACnetProfileExample-B-ASC-Node) | [B-ASC-CS](https://github.com/chipkin/BACnetProfileExample-B-ASC-CS) | Ask | [B-ASC-Python](https://github.com/chipkin/BACnetProfileExample-B-ASC-Python) | Ask |
| [**B-AAC**](https://bacnetstack.com/documentation/profiles/b-aac/) Advanced Application Controller | [B-AAC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AAC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-BC**](https://bacnetstack.com/documentation/profiles/b-bc/) Building Controller | [B-BC-CPP](https://github.com/chipkin/BACnetProfileExample-B-BC-CPP) | Ask | [B-BC-CS](https://github.com/chipkin/BACnetProfileExample-B-BC-CS) | Ask | [B-BC-Python](https://github.com/chipkin/BACnetProfileExample-B-BC-Python) | Ask |

### Life safety controllers (Annex L.5)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LSC**](https://bacnetstack.com/documentation/profiles/b-lsc/) Life Safety Controller | [B-LSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ALSC**](https://bacnetstack.com/documentation/profiles/b-alsc/) Advanced Life Safety Controller | [B-ALSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ALSC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Access control controllers (Annex L.6)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-ACC**](https://bacnetstack.com/documentation/profiles/b-acc/) Access Control Controller | [B-ACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |
| [**B-AACC**](https://bacnetstack.com/documentation/profiles/b-aacc/) Advanced Access Control Controller | [B-AACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |

### Lighting controllers (Annex L.11)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LD**](https://bacnetstack.com/documentation/profiles/b-ld/) Lighting Device | [B-LD-CPP](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-LS**](https://bacnetstack.com/documentation/profiles/b-ls/) Lighting Supervisor | [B-LS-CPP](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP) | Ask | Ask | Ask | Ask | Ask |

### Elevator controllers (Annex L.13)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-EM**](https://bacnetstack.com/documentation/profiles/b-em/) Elevator Monitor | [B-EM-CPP](https://github.com/chipkin/BACnetProfileExample-B-EM-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-EC**](https://bacnetstack.com/documentation/profiles/b-ec/) Elevator Controller | [B-EC-CPP](https://github.com/chipkin/BACnetProfileExample-B-EC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-AEC**](https://bacnetstack.com/documentation/profiles/b-aec/) Advanced Elevator Controller | [B-AEC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AEC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Authentication and authorization (Annex L.14)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-AS**](https://bacnetstack.com/documentation/profiles/b-as/) Authorization Server | [B-AS-CPP](https://github.com/chipkin/BACnetProfileExample-B-AS-CPP) ⛔ blocked on stack #2043 | Ask | Ask | Ask | Ask | Ask |

### Miscellaneous (Annex L.7, combinable with any one family)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-BBMD**](https://bacnetstack.com/documentation/profiles/b-bbmd/) Broadcast Management Device | [B-BBMD-CPP](https://github.com/chipkin/BACnetProfileExample-B-BBMD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACDC**](https://bacnetstack.com/documentation/profiles/b-acdc/) Access Control Door Controller | [B-ACDC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACCR**](https://bacnetstack.com/documentation/profiles/b-accr/) Access Control Credential Reader | [B-ACCR-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACCR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-RTR**](https://bacnetstack.com/documentation/profiles/b-rtr/) Router | [B-RTR-CPP](https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GW**](https://bacnetstack.com/documentation/profiles/b-gw/) Gateway | [B-GW-CPP](https://github.com/chipkin/BACnetProfileExample-B-GW-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-DAP**](https://bacnetstack.com/documentation/profiles/b-dap/) Device Address Proxy | [B-DAP-CPP](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP) ⛔ blocked on stack #2032 | Ask | Ask | Ask | Ask | Ask |
| [**B-SCHUB**](https://bacnetstack.com/documentation/profiles/b-schub/) BACnet/SC Hub | [B-SCHUB-CPP](https://github.com/chipkin/BACnetProfileExample-B-SCHUB-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GENERAL**](https://bacnetstack.com/documentation/profiles/b-general/) General device (Annex L.8) | *(satisfied by every example above)* | — | — | — | — | — |

### Operator interfaces and workstations (Annex L.1–L.3, L.9–L.10, L.12)

Client-side profiles.

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-OD**](https://bacnetstack.com/documentation/profiles/b-od/) Operator Display | [B-OD-CPP](https://github.com/chipkin/BACnetProfileExample-B-OD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-OWS**](https://bacnetstack.com/documentation/profiles/b-ows/) Operator Workstation | planned | — | — | — | — | — |
| [**B-AWS**](https://bacnetstack.com/documentation/profiles/b-aws/) Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-XAWS**](https://bacnetstack.com/documentation/profiles/b-xaws/) Extended Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-LSAP**](https://bacnetstack.com/documentation/profiles/b-lsap/) Life Safety Annunciator Panel | planned | — | — | — | — | — |
| [**B-LSWS**](https://bacnetstack.com/documentation/profiles/b-lsws/) Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ALSWS**](https://bacnetstack.com/documentation/profiles/b-alsws/) Advanced Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ACSD**](https://bacnetstack.com/documentation/profiles/b-acsd/) Access Control Security Display | planned | — | — | — | — | — |
| [**B-ACWS**](https://bacnetstack.com/documentation/profiles/b-acws/) Access Control Workstation | planned | — | — | — | — | — |
| [**B-AACWS**](https://bacnetstack.com/documentation/profiles/b-aacws/) Advanced Access Control Workstation | planned | — | — | — | — | — |
| [**B-LOD**](https://bacnetstack.com/documentation/profiles/b-lod/) Lighting Operator Display | planned | — | — | — | — | — |
| [**B-ALWS**](https://bacnetstack.com/documentation/profiles/b-alws/) Advanced Lighting Workstation | planned | — | — | — | — | — |
| [**B-LCS**](https://bacnetstack.com/documentation/profiles/b-lcs/) Lighting Control Station | planned | — | — | — | — | — |
| [**B-ALCS**](https://bacnetstack.com/documentation/profiles/b-alcs/) Advanced Lighting Control Station | planned | — | — | — | — | — |
| [**B-ED**](https://bacnetstack.com/documentation/profiles/b-ed/) Elevator Display | planned | — | — | — | — | — |
| [**B-EWS**](https://bacnetstack.com/documentation/profiles/b-ews/) Elevator Workstation | planned | — | — | — | — | — |
| [**B-AEWS**](https://bacnetstack.com/documentation/profiles/b-aews/) Advanced Elevator Workstation | planned | — | — | — | — | — |

⛔ = Blocked Example (blocked on the named stack gap). "Ask" = not yet built for that language; contact Chipkin if you need it. Profile definitions: ANSI/ASHRAE 135-2024 Annex L, and each profile's page on <https://bacnetstack.com/profiles/>. BIBB definitions: Annex K. Get the stack: <https://store.chipkin.com/services/stacks/bacnet-stack>.
<!-- PROFILE-TABLE:END -->

## References

- **ANSI/ASHRAE Standard 135** (BACnet) - the protocol standard. Object model
  (Clause 12), services (Clause 15), BACnet/IP (Annex J), device profiles
  (Annex L). Purchase / preview via the [ASHRAE store](https://www.ashrae.org/technical-resources/standards-and-guidelines).
- **What is BACnet?** - the BACnet primer:
  <https://bacnetstack.com/documentation/getting-started/bacnet-primer/>.
- **CAS BACnet Stack documentation** - <https://bacnetstack.com/documentation/>.
- **CAS BACnet Stack** - product page:
  <https://store.chipkin.com/services/stacks/bacnet-stack>.
- **CAS BACnet Explorer** - client for testing this device:
  <https://store.chipkin.com/products/tools/cas-bacnet-explorer>.
- **Shared helper used by this example** - [`common/README.md`](common/README.md).

See also [TUTORIAL.md](TUTORIAL.md), [docs/PICS.md](docs/PICS.md),
[TODO.md](TODO.md) and [CHANGELOG.md](CHANGELOG.md).

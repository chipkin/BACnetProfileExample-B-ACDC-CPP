# AGENTS.md

Guidance for AI coding agents working in this repository. See
<https://agents.md/> for the format. Human contributors should read
[README.md](README.md) first, then [TUTORIAL.md](TUTORIAL.md).

## What this project is

A **tutorial** C++ example that implements the BACnet **B-ACDC (Access Control
Door Controller)** device profile using the CAS BACnet Stack. It is one of a
series - one git repo per BACnet profile. The top priority is that the code reads
like a tutorial a customer can learn from and copy-paste. Favour clarity over
cleverness.

## Layout

This repository is self-contained:

- `main.cpp` - the example device.
- `common/` - the shared helper (vendored).
- `README.md` - what this example is. Keep it short and about THIS example only.
- `TUTORIAL.md` - how to extend and review the example. Long-form material that
  would bloat the README belongs here.
- `docs/PICS.md` - the Protocol Implementation Conformance Statement. Its
  objects-and-properties section is GENERATED from `docs/objects.json`; do not
  hand-edit between the `OBJECTS-PROPERTIES` markers.
- `tests/` - the Wire Tests (Python 3, standard library only); `wiretest/` - the
  series' shared Python test harness, vendored like `common/` (never edit it here
  alone: bump `WIRETEST_VERSION`, add a `wiretest/CHANGELOG.md` entry, re-copy).
- `TODO.md` - defects outside this example that the Wire Tests report as
  `[KNOWN GAP]`, and what the example leaves out on purpose.
- `docs/objects.json` - the input to that generator. Update it in the same change
  as any `main.cpp` change that adds an object or a `GetProperty*` branch.
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack** as a git submodule
  (private; compiled from source). After cloning, run
  `git submodule update --init --recursive`.

The `PROFILE-TABLE` block in README.md is also generated, from the example-series
repository's `docs/profile-table.md`. Edit it there, not here.

## Build

Plain CMake, identical on every platform, in the adapter's default SOURCE mode
(the stack's sources are compiled into the executable - no prebuilt library, no
DLL, no per-platform pre-step):

```bash
git submodule update --init --recursive   # once, if not cloned with --recursive
cmake -B build -S .
cmake --build build --config Release
```

The first build compiles the whole stack (~600 files) and takes a few minutes;
rebuilds after that are incremental and fast. Use `-D CAS_STACK_DIR=...` only if
your stack lives outside the bundled submodule. Do not reintroduce a link-mode
flag or a series-root build script into the documented build: a customer
downloads this repository on its own and must be able to build it with the two
commands above.

## Run

```bash
./build/BACnetExampleBACDC [--port 47808] [--deviceID 389011] [--deviceName "Chipkin Example B-ACDC"] [--dcc-password <string>] [--xml]   # Linux/macOS
.\build\Release\BACnetExampleBACDC.exe [--port 47808] [--deviceID 389011] [--deviceName "Chipkin Example B-ACDC"] [--dcc-password <string>] [--xml]   # Windows
```

Interactive keys while running: `h` help, `q` quit, up/down nudge Analog Input 1,
and the door simulation's `o` (open / shut the door), `f` (force it open),
`p` (badge: pulseUnlock at priority 8). The DeviceCommunicationControl password
is `--dcc-password` (default `""`, none required); `tests/dcc_test.py` starts the
example with `--dcc-password olive`.

## Conventions

- Device is named "Chipkin Example B-ACDC"; objects use the series' colour names (the Access
  Door is "Cobalt"); vendor id 389.
- Implement **only** the services and objects the B-ACDC profile requires -
  DS-RP-B, DS-WP-B, DS-ACAD-B, DM-DDB-B, DM-DOB-B, DM-DCC-B - but expose **every required
  property** of each object for Protocol_Revision 30. In particular an Access Door
  requires `Door_Pulse_Time`, `Door_Extended_Pulse_Time`, and
  `Door_Open_Too_Long_Time`; all three are served.
- Do **not** add alarms/events (Notification Class, event reporting), COV,
  scheduling, or trending. `Door_Alarm_State` is a
  property the door serves, not event reporting. A door controller that reports
  access *events* is a B-ACC / B-AACC - a different profile with its own example.
- **What a B-ACDC is for** is the door: a pulse re-locks itself at its own
  priority after its time (12.26.16/.17), and the door reports forced-open and
  open-too-long. It lives in section 2 of `main.cpp` and `DoorTick()`. The lock
  relay and door contact are **simulated** (not BACnet code; the README says
  so); keep that label if you touch them.
- The Access Door is **commandable**: never serve `Present_Value` yourself. Serve
  the `Priority_Array` slots (typed getter for the value, Bool getter for
  "is this slot null?") plus `Relinquish_Default`, and let the stack resolve it.
- Match the surrounding code style: `const`-correct parameters, check every stack
  return value, keep `main.cpp` linear and well-commented.
- **Never edit `common/` in this repo alone** - it is a vendored copy shared by
  every example in the series, with its own version (`COMMON_VERSION`) and
  changelog (`common/CHANGELOG.md`). To change it: edit, bump the version, add
  a changelog entry, then re-copy `common/` into every example repository.

## How to verify a change

Run the Wire Tests against your build - they are the gate CI runs (Linux):

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBACDC
```

A behaviour change needs a check that **fails with the feature removed**; record
it in the table at the end of `tests/README.md`. Then, by hand:

1. Build, then run one instance on a clear UDP port.
2. With a BACnet client (e.g. the CAS BACnet Explorer), send **Who-Is** and
   confirm **I-Am** from device 389011.
3. **ReadProperty** every required property of every object and confirm the
   values; confirm `Protocol_Revision` is 30 and `Object_List` lists all six
   objects.
4. **WriteProperty** `Access Door 1` `Present_Value` = 1 (unlock) at priority 8,
   then read it back: `Present_Value` = unlock, `Lock_Status` = unlocked,
   `Secured_Status` = unsecured. Write NULL at priority 8 to relinquish and
   confirm the door falls back to `Relinquish_Default` = lock.
5. Write an out-of-range value (e.g. 9) and confirm it is refused with Error
   PROPERTY / VALUE_OUT_OF_RANGE.
6. Confirm services that are not enabled (e.g. ReadPropertyMultiple) are
   rejected, and that DeviceCommunicationControl with a wrong password is
   refused SECURITY / password-failure.
7. If you changed the objects or their properties, regenerate `docs/PICS.md`
   (`python tools/gen-objects-properties.py BACnetProfileExample-B-ACDC-CPP` from
   the series root) and confirm no row comes out flagged with ⚠.

## Where the code came from

Copy-source bookkeeping, kept here rather than in the customer-facing files:
`main.cpp` started from B-SS-CPP (the three sensor objects and the Network
Port). The `Commandable` struct and the three calls that make an object
commandable are B-SA-CPP's, unchanged. The DeviceCommunicationControl section
and `--dcc-password` are B-AAC-CPP's. `tests/discovery_test.py`
was copied from B-SS-CPP; `tests/dcc_test.py` follows B-ACCR-CPP's, without the
COV part: this door controller initiates nothing after its start-up I-Am.

## Releasing

Bump `APP_VERSION` in `main.cpp` and add an entry to [CHANGELOG.md](CHANGELOG.md),
then tag `vX.Y.Z`. The GitHub Actions workflow builds and publishes the release.

## License

See [LICENSE](LICENSE). The CAS BACnet Stack is a separate, commercially
licensed product and is not covered by it.

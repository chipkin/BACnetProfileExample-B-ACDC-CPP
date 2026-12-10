# B-ACDC Wire Tests

Tests that drive the running door controller over BACnet/IP from outside it and
fail when what a B-ACDC is for - locking, unlocking and **re-locking** a door -
is removed. They put hand-built frames on the wire and check what comes back.
They are written against the series' shared harness in
[`../wiretest/`](../wiretest/README.md) (vendored, like `common/`); everything
specific to this door controller is here. Python 3 standard library only -
nothing to `pip install`.

## Running

Build the example (README "Build"), then from the repository root:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBACDC
```

It runs the seven scripts below one after another and ends with
`ALL WIRE TESTS PASSED` (exit 0) or the scripts that failed. Each script also
runs on its own with the same `--exe` / `--port` options (`--port`, default
47831, is the door controller's UDP port). The whole run takes about half a
minute: every test first writes short door timings (1.0 s pulse, 2.5 s extended
pulse, 1.5 s open-too-long) instead of the 3 s / 10 s / 30 s defaults.

CI (`.github/workflows/release.yml`) runs them on Linux after the smoke test.
On Windows all of them run except `door_keys_test.py`, which prints `SKIP`: it
types menu keys on the example's stdin, and Windows' `_kbhit()` reads only a
console.

A `[KNOWN GAP]` line is a requirement the door does not meet yet because of a
defect outside this example (the stack). It is reported on every run but does
not fail it; [`../TODO.md`](../TODO.md) says where it has to be fixed. If one
prints `[GAP CLOSED]`, that defect is fixed: make it a counted check.

## The setup

```
test client (127.0.0.1, ephemeral UDP port)  - the client
    |  BACnet/IP, unicast
BACnetExampleBACDC  UDP --port               - Access Door 1 "Cobalt"
```

The client is a Python BACnet client (`wiretest.Client`), never another example's
binary. It plays whatever commands the door on a site - an access panel, a
fire-alarm interface, a commissioning tool - and only ever talks to the door
over the wire. To make the door open and shut without anyone at the console, it
uses the standard's own mechanism: `Out_Of_Service` = TRUE makes `Door_Status`
writable and the door "respond to changes made to these properties, as if those
changes had occurred to the physical door" (ANSI/ASHRAE 135-2024 12.26.9 (d)).

## `discovery_test.py` - every listed property reads as a value

The same discovery test every example in the series has; only the device
instance, executable name, port and the expected objects differ.

1. **Who-Is** (for 389011, unicast) -> the device's I-Am. Who-Is is
   unconfirmed, so if no I-Am comes back in 3 s it is sent once more, with a
   visible `[RETRY]` line.
2. **Device `Object_List`** names exactly the Device, Analog Input 1, Binary
   Input 1, Multi-state Input 1, Access Door 1 and Network Port 1. This is the
   control: a walk over nothing would pass.
3. For each object, **`Property_List`** reads, and a ReadProperty of every
   property it lists - plus `Object_Identifier`, `Object_Name`, `Object_Type`
   and `Property_List`, which cl. 12.1.1.4.1 leaves out of the list - returns a
   ComplexACK. An Error, Reject, Abort or no answer prints an `[UNREADABLE]` line
   and fails the check. 135-2024 cl. 12.1.1.4.1: Property_List holds "one
   property identifier for each property that exists within the object".
4. Network Port 1's **`IP_DNS_Server` (406)**, **`FD_BBMD_Address` (418)** and
   **`FD_Subscription_Lifetime` (419)** are each listed and read as a value.
5. Device **`Database_Revision`** reads 6: the stack adds one per object added at
   start-up (cl. 12.11), and nothing changes the object database afterwards.

## `configuration_test.py` - the Device's identity is configurable

BACnet requires the Device's Object_Identifier and Object_Name to be
configurable (135-2024 cl. 12.1.1.3, 12.1.1.4); Object_Name must be unique
across the internetwork, so two units cannot share a compile-time name. The
door controller is started three ways, and its help is checked:

1. **No options (control):** Device 389011 answers Who-Is, and its
   `Object_Name` is the default `Chipkin Example B-ACDC`.
2. **`--deviceID 389911 --deviceName "Chipkin Example B-ACDC Unit 2"`:** the
   device answers Who-Is as 389911; `Object_Name` reads the configured name;
   a read of Device 389011 gets Error OBJECT / UNKNOWN_OBJECT (1/31); the
   ready line names the configured device; a Who-Has by the configured name
   gets an I-Have from Device 389911 with that name (DM-DOB-B).
3. **Boundaries:** an empty name and a 256-byte name each print a warning and
   keep the default; a 255-byte name (the limit) reads back whole.
4. **The command line:** `--help` lists `--port`, `--deviceID`, `--deviceName`,
   `--dcc-password` and `--xml`; with `--xml` the console shows each frame as an
   XML block.

Against the binary from before `--deviceName` (2026-10-23, Windows) it fails 6
of 12 checks (the configured name, the ready line, the Who-Has, both warnings,
the 255-byte name); against the binary before `--xml` and the help fix, 2 of 18
(the help lists `--dcc-password`; no XML).

## `pulse_test.py` - the door re-locks itself (DS-ACAD-B, 12.26.16 / 12.26.17)

- **Control:** the door answers, `lock`, `locked`, `secured`, nothing commanding
  it; `Property_List` lists the command, status, alarm and timing properties;
  the three timing properties are writable and read back.
- **pulseUnlock at priority 8:** at once `Present_Value`, `Priority_Array[8]` =
  pulseUnlock, `Current_Command_Priority` = 8, `Lock_Status` unlocked,
  `Secured_Status` unsecured; still unlocked at 60 % of `Door_Pulse_Time`;
  after it, `Priority_Array[8]` NULL, `Present_Value` lock,
  `Current_Command_Priority` NULL, `Lock_Status` locked, `Secured_Status`
  secured.
- **extendedPulseUnlock:** the same on `Door_Extended_Pulse_Time`, and still
  running once `Door_Pulse_Time` plus the slack has passed.

## `arbitration_test.py` - two masters, and writes to refuse (12.26.4, 19.2)

- UNLOCK at priority 5, then pulseUnlock at priority 8: acknowledged and
  relinquished at once (`Priority_Array[8]` NULL); the door stays unlock at
  priority 5. Relinquish 5: lock, `Current_Command_Priority` NULL.
- UNLOCK at priority 10, then pulseUnlock at priority 6: the pulse wins while it
  runs; after `Door_Pulse_Time` `Priority_Array[6]` is NULL and the door is back
  on the priority-10 UNLOCK (relay still open) - not on lock. Relinquish 10:
  lock, relay locked.
- `Present_Value` = 4 is refused with Error PROPERTY / VALUE_OUT_OF_RANGE
  (cl. 15.9.1.3.1) and stores nothing.
- `Door_Status` written while the door is in service: Error PROPERTY /
  WRITE_ACCESS_DENIED.

## `door_alarm_test.py` - when it fails: forced open, held open (12.26.19 / 12.26.20)

- `Out_Of_Service` = TRUE is accepted and `Status_Flags` shows OUT_OF_SERVICE.
- **Forced open:** `Door_Status` = opened while `Present_Value` is lock ->
  `Door_Alarm_State` forcedOpen, `Secured_Status` unsecured; shut -> normal,
  secured.
- **Held open too long:** pulseUnlock, the door opens during the pulse (normal),
  the pulse expires with the door open (`Present_Value` lock); half-way through
  `Door_Open_Too_Long_Time` still normal; after it, doorOpenTooLong; shut ->
  normal.
- `Out_Of_Service` = FALSE: writing `Door_Status` is refused again, and it reads
  the (shut) contact.

## `door_keys_test.py` - the simulation's keys (Linux/macOS)

The same scenario driven by the console keys that stand in for the hardware,
observed over BACnet: `p` (badge) puts pulseUnlock in `Priority_Array[8]` and
opens the relay; `o` opens the door during the pulse (normal); the pulse
expires (`Priority_Array[8]` NULL, lock, relay locked) and the door is still
open past `Door_Open_Too_Long_Time` -> doorOpenTooLong; `o` shuts it -> normal;
`f` forces it while locked -> forcedOpen; `o` -> normal. The console printed
the relay, `Door_Status` and `Door_Alarm_State` transitions.

## `dcc_test.py` - DeviceCommunicationControl, with a password

B-ACDC requires DM-DCC-B. 135-2024 cl. 16.1.2: a wrong or missing password is
answered with an Error SECURITY / PASSWORD_FAILURE; with DISABLE_INITIATION the
device stops initiating messages but keeps answering requests, Who-Is included
(cl. 16.1.1.3.1). The test starts the example with `--dcc-password olive`. This
door controller initiates nothing after its start-up I-Am (no COV, no event
reporting), so there is no initiated message to watch stop; the test checks
the password and that the device keeps answering:

0. **The start-up line** says DeviceCommunicationControl requires a password,
   and the console never prints the password.
1. **When it fails:** DCC `disable-initiation` with a wrong password, and with
   none, is answered SECURITY / PASSWORD_FAILURE each time.
2. **`disable-initiation` with the right password** is SimpleACKed. The door
   still answers: UNLOCK at priority 8 is SimpleACKed and reads back, and a
   Who-Is gets an I-Am.
3. **`enable` with the right password** is SimpleACKed.

## Each check fails without its feature

Run 2026-10-14 against stack `6.x` @ `e6de4ffd` - Windows STATIC build for the
`main.cpp` rows, Linux for the key rows. Each row is `main.cpp` with one feature
removed, rebuilt, and the scripts that must catch it:

| Without | Script(s) | Result |
|---|---|---|
| **The whole change**: `main.cpp` of `main` (d089ae0) | `pulse_test.py` | 10/20 - `Door_Alarm_State` not in Property_List, timings not writable, neither pulse ever relinquished (Priority_Array[8] still 2 / 3, `Lock_Status` unlocked) |
| | `arbitration_test.py` | 10/17 - timings not writable, the lower-priority pulse stays in Priority_Array[8], the priority-6 pulse never expires |
| | `door_alarm_test.py` | 3/19 - Out_Of_Service and Door_Status not writable, no `Door_Alarm_State` |
| Pulse expiry (DoorTick step 1) | `pulse_test.py` | 13/20 - Priority_Array[8] still pulseUnlock / extendedPulseUnlock after their times, door unlocked |
| | `arbitration_test.py` | 14/17 - the priority-6 pulse never hands back to priority 10 |
| | `door_alarm_test.py` | 17/19 - the pulse never expires, so no doorOpenTooLong |
| extendedPulseUnlock timed on `Door_Pulse_Time` | `pulse_test.py` | 17/20 - relinquished at 1.0 s, not 2.5 s |
| Lower-priority pulse kept (12.26.4) | `arbitration_test.py` | 15/17 - Priority_Array[8] holds the pulse, which wins once priority 5 is relinquished |
| Lock relay not following Present_Value | `pulse_test.py` | 16/20 - `Lock_Status` locked during both pulses |
| | `arbitration_test.py` | 16/17 - relay locked under the priority-10 UNLOCK |
| Forced-open rule | `door_alarm_test.py` | 15/19 - opened while locked reads doorOpenTooLong, not forcedOpen |
| Open-too-long rule | `door_alarm_test.py` | 18/19 - still normal past `Door_Open_Too_Long_Time` |
| `Secured_Status` ignoring Door_Status / Lock_Status | `door_alarm_test.py` | 18/19 - secured with the door forced open |
| Out_Of_Service gate on Door_Status writes | `arbitration_test.py`, `door_alarm_test.py` | 16/17, 18/19 - Door_Status write ACKed while in service |
| Out_Of_Service not decoupling Door_Status | `door_alarm_test.py` | 17/19 - the written Door_Status is ignored: no forcedOpen, no doorOpenTooLong |
| `Door_Alarm_State` not enabled | `pulse_test.py`, `door_alarm_test.py` | the example refuses to start (it cannot make a disabled property writable) |
| Timing properties not writable | `pulse_test.py` | 11/20 - the 3 s / 10 s defaults stay, so neither pulse has expired when checked |
| `p` key does nothing (Linux) | `door_keys_test.py` | 5/9 |
| `o` key does nothing (Linux) | `door_keys_test.py` | 5/9 |
| `f` key does nothing (Linux) | `door_keys_test.py` | 7/9 - no forcedOpen |
| DeviceCommunicationControl not enabled (v1.3.1, run 2026-12-04, Windows) | `dcc_test.py` | 3/7 - every DCC request is Rejected `unrecognized-service` |

The out-of-range check (`Present_Value` = 4 refused, nothing stored) has no
`main.cpp` mutation: it is a refusal check.

With nothing removed: Windows (STATIC build) 56/56 with `door_keys_test.py`
skipped; Linux (WSL Ubuntu 22.04, the documented SOURCE build, Python 3.10)
65/65, twice in a row, no `[RETRY]`.

Re-run 2026-10-15 against stack `6.x` @ `64b2cfac5` with `wiretest/` 0.5.0:
Windows (STATIC build) 56/56 with `door_keys_test.py` skipped; Linux (WSL
Ubuntu 22.04, SOURCE build, Python 3.10) 65/65 twice, no `[RETRY]`; the stack
#3642 line still prints `[KNOWN GAP]`. The pulse-expiry row above was re-run at
this stack version on Windows and gave the same 13/20, 14/17, 17/19. The other rows were
not re-run.

Re-run 2026-10-15 against stack `6.x` @ `64b2cfac5` with `wiretest/` 0.6.0,
`common/` 3.4.0 and the new `discovery_test.py` (12 checks, 97 reads, all
values): Windows (STATIC build) 68/68 with `door_keys_test.py` skipped, one
`[RETRY]` (a lost ReadProperty in `door_alarm_test.py`, answered on the resend);
Linux (WSL Ubuntu 22.04, SOURCE build) 77/77, no `[RETRY]`. The stack #3642
line still prints `[KNOWN GAP]`.

Re-run 2026-10-26 against stack `6.x` @ `69b6249f`: the stack #3642 line printed
`[GAP CLOSED]` (Error PROPERTY / VALUE_OUT_OF_RANGE), so it is now a counted
check in `arbitration_test.py` (18 checks). Windows (STATIC build) ALL PASSED
with `door_keys_test.py` skipped. Linux was not re-run.

Run 2026-12-04 against stack `6.x` @ `83e04a2d` (6.1.2), Windows (CMake SOURCE
build): ALL WIRE TESTS PASSED, `dcc_test.py` 7/7, `door_keys_test.py` skipped.
Re-run the same day after the password moved to `--dcc-password`: ALL WIRE
TESTS PASSED, `dcc_test.py` 9/9 (the two new checks are the start-up line).
An example that ignored `--dcc-password` would accept any password (the default
is `""`), so the two "When it fails" checks catch it (reasoned, not run as a
mutation).

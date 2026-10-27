# VeriBACnet results

The latest VeriBACnet run of this folder's project, summarised by hand from
that run's `report.json`. The run's own Results Folder (reports, packet
captures, wire logs) is not published: it holds the testing machine's network
addresses.

| | |
|---|---|
| Date | 2026-10-27 |
| Example | BACnet B-ACDC (Access Control Door Controller) Example - C++ v1.2.0 (`common/` 3.5.0), CAS BACnet Stack `6.x` @ `69b6249f` |
| Profile | B-ACDC (BACnet Access Control Door Controller) |
| Transport | BACnet/IP, UDP port 47831 |
| VeriBACnet | 0.20.0 (its test device uses CAS BACnet Stack 6.0.23.0) |
| Test plan | 61 BTL tests (ANSI/ASHRAE 135.1-2023) selected for the B-ACDC profile |
| Result | **42 PASS · 0 FAIL · 0 ERROR · 19 SKIP** |

**Judged BTL-clean on BACnet/IP**: no test failed, there was no error, and
every skipped test has a stated reason (below). Two identical runs agree. Every BACnet function the profile names was measured: the
Access Door was commanded, read and written over BACnet by VeriBACnet. See
"What BTL-clean means" in [README.md](README.md). This is not BTL
certification.

**Measured coverage:** 42 of the 61 selected tests ran, and all 42 passed. Of
the 19 skipped, 2 wait on a test-script fix (tracked), 8 need an operator, and 9 do not apply to this device (it cannot create, delete
or rename objects over BACnet, has no writable fixed-size array, no writable
multi-state object and no writable non-commandable Present_Value, and its
commandable object is not one of the object types the Relinquish Default test
covers).

**The Access Door** (DS-ACAD-B, the B-ACDC Profile Function) is now measured.
The Door_Status / Lock_Status / Door_Alarm_State test passed: with the door out
of service, every supported value of the three was written and read back. The
command-priority and Out_Of_Service tests passed on the door, as before. The
commandable Present_Value test and the Secured_Status test ran every BACnet
step and each step passed: unlock, lock, pulse unlock and extended pulse unlock
were accepted, Lock_Status followed each, and each pulse relinquished itself
after its time. Those two tests still count as skipped, because their
remaining steps check the physical door output, which only an operator can
see; the Door_Status and Lock_Status physical tests need an operator from
their first step. This example's own Wire Tests cover the same ground on the
wire: pulse and extended-pulse unlock relinquished at their own priority,
priority arbitration in both directions, refusal of a value that is not a door
command, and both failure modes (forced open, held open too long).

This run replaces the earlier 2026-10-26 run (61 tests, 40 PASS · 1 FAIL · 20
SKIP, 41 of 61 measured). The test tool was updated since: Writing a Commandable
Property Without a Priority (9.22.1.2) now writes a valid door command and
passed (the earlier failure was a test-script limitation), and Writing Non-Array
Properties with an Array Index (9.22.2.1) now uses the door's writable
Door_Pulse_Time and passed: the device refuses the indexed write with
property-is-not-an-array and the value is unchanged. The example itself did not
change.

## Tests that did not pass

| Test | Result | Why |
|---|---|---|
| 9.22.2.3 Writing with a Property Value Having the Wrong Datatype | SKIP | The script looks only for a writable numeric (Real) test point; the door has none. A test-script limitation, tracked for a fix. |
| 9.22.2.4 Writing with a Property Value that is Out of Range | SKIP | The script looks only for a writable Real test point with a declared range; the door's Present_Value has a restricted range (four door commands), which it does not look for. |
| 7.3.2.40.1 Commandable Present_Value Test (Access Door) | SKIP | Every BACnet step passed; the steps that check the physical door output need an operator, and the run was unattended. |
| 7.3.2.40.5 Secured_Status Tests | SKIP | Same as 7.3.2.40.1: the BACnet steps passed; setting the physical lock needs an operator. |
| 7.3.2.40.3 Door_Status Physical Test | SKIP | Needs an operator to close and open the physical door. |
| 7.3.2.40.4 Lock_Status Tests | SKIP | Needs an operator to set the physical lock. |
| 7.3.2.10.9 Ensure Device Object_Name is Configurable | SKIP | Needs an operator: the name is configured by restarting the device with `--deviceName`, which an unattended run cannot do. |
| 7.3.2.10.10 Ensure Device Object_Identifier is Configurable | SKIP | Same as 7.3.2.10.9, with `--deviceID`. |
| 9.32.1.12 Who-Has After Object_Name Changed | SKIP | Same as 7.3.2.10.9: only the Device's name can change, and only by a restart. |
| 9.32.1.13 Who-Has After Object_Identifier Changed | SKIP | Same as 7.3.2.10.10. |
| 7.3.1.2 Relinquish Default Test | SKIP | Does not apply: the standard limits this test to Analog, Binary and Multi-state Output and Value objects, and this device's only commandable object is an Access Door. |
| 7.3.2.10.3 Database_Revision after creating an object | SKIP | The device cannot create objects; the clause skips the test then. |
| 7.3.2.10.4 Database_Revision after deleting an object | SKIP | The device cannot delete objects; the clause skips the test then. |
| 7.3.2.10.5 Database_Revision after changing an Object_Name | SKIP | Only the Device's name can change, and only by a restart; the test does not apply. |
| 7.3.2.10.6 Database_Revision after changing an Object_Identifier | SKIP | No other object's identifier can change; the test does not apply. |
| 7.3.1.15 Number_Of_States Range Test | SKIP | Needs a multi-state object whose Present_Value can be written. This device's only multi-state object, Multi-state Input 1, is read-only. |
| 9.22.2.10 Resizing a writable fixed size array property | SKIP | Needs a writable fixed-size array; this device has none. |
| 9.22.2.11 Writing a Property Value Related to Non-supported Optional Functionality | SKIP | Needs a property tied to optional functionality the device does not support; this device has none. |
| 9.22.1.6 Writing NULL to Non-commandable Properties (BTL) | SKIP | Does not apply: the device's only writable Present_Value, the door's, is commandable. |

No public issue has been opened for any of these.

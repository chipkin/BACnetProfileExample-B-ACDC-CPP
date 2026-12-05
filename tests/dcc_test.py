#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-ACDC Wire Test: DeviceCommunicationControl, with a password (DM-DCC-B).

    python3 tests/dcc_test.py [--exe build/BACnetExampleBACDC] [--port 47831]

B-ACDC requires DM-DCC-B (135-2024 Annex L.7). The test starts the example with
--dcc-password olive (the default is "", no password required). Cl. 16.1.2: "If the 'Password' parameter is invalid or absent when a
password is required ... an Error-PDU with 'Error Class' = SECURITY and 'Error Code' =
PASSWORD_FAILURE shall be issued." With DISABLE_INITIATION the device stops initiating
messages but keeps answering requests, including Who-Is (cl. 16.1.1.3.1).

This door controller initiates nothing after its start-up I-Am (it has no COV and no
event reporting), so there is no initiated message to watch stop. The test checks what a
client can see instead: the password check, and that the device keeps answering while
initiation is disabled.

    0. The start-up console says a password is required, and never prints it.
    1. When it fails: DCC DISABLE_INITIATION with a wrong password, and with none ->
       SECURITY / PASSWORD_FAILURE each time.
    2. DCC DISABLE_INITIATION with the right password -> SimpleACK. The door controller
       still answers: a ReadProperty of the door, a WriteProperty that commands it, and a
       Who-Is (I-Am).
    3. DCC ENABLE with the right password -> SimpleACK.

Exit code 0 = every check passed.
"""
import sys

import acdc_setup as setup
from acdc_setup import LOCK, UNLOCK, acked, application_enumerated, describe, door_value, write_door
import wiretest
from wiretest import PROPERTY_PRESENT_VALUE, alarm, application_null, record, summary
from discovery_test import who_is

PASSWORD = "olive"                # passed to the example as --dcc-password
SECURITY_PASSWORD_FAILURE = (alarm.ERROR_CLASS_SECURITY, alarm.ERROR_CODE_PASSWORD_FAILURE)


def dcc(door, enable_disable, password):
    return door.client.request(lambda invoke_id: alarm.device_communication_control_request(
        invoke_id, enable_disable, password), door.port, timeout=2.0)


def main():
    args = setup.parser(__doc__).parse_args()
    example = wiretest.start(args.exe, ["--port", args.port, "--dcc-password", PASSWORD], "door")
    door = setup.client(args)
    try:
        # --- 0. The start-up line -----------------------------------------------------------
        console = example.output()
        said = "requires a password (--dcc-password)" in console
        record("--dcc-password: the console says DeviceCommunicationControl requires a password", said,
               "" if said else "no FYI line")
        hidden = PASSWORD not in console
        record("--dcc-password: the console never prints the password", hidden, "" if hidden else "printed")

        # --- 1. When it fails: the wrong password ---------------------------------------------
        answer = dcc(door, alarm.DCC_DISABLE_INITIATION, "wrong")
        record("When it fails: DCC disable-initiation, wrong password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, describe(answer))
        answer = dcc(door, alarm.DCC_DISABLE_INITIATION, None)
        record("When it fails: DCC disable-initiation, no password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, describe(answer))

        # --- 2. Disable initiation ----------------------------------------------------------------
        answer = dcc(door, alarm.DCC_DISABLE_INITIATION, PASSWORD)
        record("DCC disable-initiation with the right password -> SimpleACK", answer.ok, describe(answer))
        answer = write_door(door, PROPERTY_PRESENT_VALUE, application_enumerated(UNLOCK), 8)
        value = door_value(door, PROPERTY_PRESENT_VALUE)
        record("While disabled the door controller still answers: UNLOCK at priority 8 is accepted and reads back",
               acked(answer) and value == UNLOCK, f"{describe(answer)}; read {value}")
        i_am = who_is(door.client, door.port)
        record("While disabled a Who-Is is still answered with an I-Am (cl. 16.1.1.3.1)", i_am is not None,
               "no I-Am" if i_am is None else "")
        write_door(door, PROPERTY_PRESENT_VALUE, application_null(), 8)

        # --- 3. Enable --------------------------------------------------------------------------
        answer = dcc(door, alarm.DCC_ENABLE, PASSWORD)
        record("DCC enable with the right password -> SimpleACK", answer.ok, describe(answer))
        value = door_value(door, PROPERTY_PRESENT_VALUE)
        record("Enabled again: the door reads back LOCK (priority 8 relinquished)", value == LOCK, f"read {value}")
    finally:
        door.close()
        example.stop()
    return summary()


if __name__ == "__main__":
    sys.exit(main())

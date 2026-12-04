# TODO

Defects this example cannot fix itself. Each one is reported as a `[KNOWN GAP]`
line by the Wire Tests ([`tests/`](tests/README.md)): reported on every run, not
counted as a failure. When one prints `[GAP CLOSED]` instead, the defect is fixed
upstream - turn its check into a counted one and delete the entry here.

No open entries at v1.3.1 (CAS BACnet Stack `6.x` @ `1e7dffe2b`).

## Not implemented, on purpose

- **No COV, no alarm or event reporting, no scheduling, no trending, no
  ReadPropertyMultiple.** A B-ACDC does not require them (ANSI/ASHRAE 135-2024
  Annex L.7). `Door_Alarm_State` is a property the door serves, not event
  reporting; a door controller that reports access events is a B-ACC / B-AACC.
- **The DeviceCommunicationControl password is a compile-time constant**
  (`DCC_PASSWORD` in `main.cpp`), not a command-line option. Change it, and
  store it somewhere better, before you ship.
- **The lock relay and door contact are simulated.** Replace them with your
  GPIO in `main.cpp` section 2 (TUTORIAL.md explains how).

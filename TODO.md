# TODO

Defects this example cannot fix itself. Each one is reported as a `[KNOWN GAP]`
line by the Wire Tests ([`tests/`](tests/README.md)): reported on every run, not
counted as a failure. When one prints `[GAP CLOSED]` instead, the defect is fixed
upstream - turn its check into a counted one and delete the entry here.

No open entries at v1.4.0 (CAS BACnet Stack `6.x` @ `343774c8d`, 6.3.0).

## Not implemented, on purpose

- **No COV, no alarm or event reporting, no scheduling, no trending, no
  ReadPropertyMultiple.** A B-ACDC does not require them (ANSI/ASHRAE 135-2024
  Annex L.7). `Door_Alarm_State` is a property the door serves, not event
  reporting; a door controller that reports access events is a B-ACC / B-AACC.
- **The lock relay and door contact are simulated.** Replace them with your
  GPIO in `main.cpp` section 2 (TUTORIAL.md explains how).

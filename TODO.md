# TODO

Defects this example cannot fix itself. Each one is reported as a `[KNOWN GAP]`
line by the Wire Tests ([`tests/`](tests/README.md)): reported on every run, not
counted as a failure. When one prints `[GAP CLOSED]` instead, the defect is fixed
upstream - turn its check into a counted one and delete the entry here.

No open entries at v1.3.1 (Stack Pin `6.x` @ `1e7dffe2b`). The full VeriBACnet
run of 2026-11-02 has no FAIL. Its skipped rows are not example gaps: they need
an operator (a physical door or lock, a configuration change), a test point
this door controller does not have (a writable REAL point, for 9.22.2.3 /
9.22.2.4), or a fixture the test tool cannot derive.

The last stack entry - an out-of-range Access Door `Present_Value` answered
with a Reject instead of Error PROPERTY / VALUE_OUT_OF_RANGE,
[chipkin/cas-bacnet-stack#3642](https://github.com/chipkin/cas-bacnet-stack/issues/3642)
(closed) - was fixed at v1.3.0 (Stack Pin `69b6249f`) and is still fixed at
`1e7dffe2b`: `arbitration_test.py` counts the check and it passed on
2026-11-01.

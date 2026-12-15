# Testing notes

## Validated environment

| | |
|---|---|
| Device | realme 10 (RMX3630), physical phone |
| Android | 14 (API 34), ColorOS |
| Host | Windows 11, WSL2 Ubuntu |
| USB | usbipd-win, attached with `--auto-attach` |
| Test APK | BinaryEye (`de.markusfisch.android.binaryeye`), release build from F-Droid |
| Last validated | 2026-12-15 |

ColorOS needs two Developer options turned on before the suite will pass:

- **Install via USB**: needed by the install scenarios
- **Disable permission monitoring**: needed by `pm grant` and `pm revoke` in the permission scenarios

## The `am crash` caveat

`am crash <package>` only works when the target app is **debuggable**, or when the
adb shell runs as **root**. A normal phone with a release-build APK has neither.

`test_controlled_crash` calls `device.is_crashable()` before doing anything else.
That function checks whether `run-as <package> true` succeeds (only possible for a
debuggable app) or whether `id` reports `uid=0` (root). If neither is true, the test
calls `pytest.skip()` and gives the reason.

**On this device the test currently skips**, because the F-Droid BinaryEye APK is
a release build and the phone is not rooted. This is a known, documented limitation,
not a failure. The framework does not retry, try other ways to kill the app, or
attempt to get root.

When DroidScope's debug APK becomes the test target, it will be debuggable, so
`is_crashable()` returns `True`. The skip then goes away and the crash scenario
runs for real.

## Known flakiness and how it is handled

**Reboot timing.** Right after `adb reboot`, the phone still reports
`sys.boot_completed=1` for a few seconds before it goes down. So `reboot()` first
waits up to 30 seconds (`BOOT_DROP_TIMEOUT`) for the device to leave the `device`
state. After that, `wait_for_boot()` checks every 2 seconds, for up to 180 seconds
(`BOOT_TIMEOUT`), until the phone is back and has finished booting. While the phone
is down, adb errors are expected and those checks ignore them.

**USB reconnection under WSL.** The phone reconnects over USB when it reboots. If
usbipd was attached without `--auto-attach`, the phone reconnects to Windows instead
of WSL, and `test_reboot_recovery` fails with `AdbTimeout` after 180 seconds.

**Monkey launch delay.** `monkey` returns as soon as it has sent the launch
intent, before the app's process exists. The tests wait a fixed 3 seconds before
checking `pid_of()`, and 5 seconds after a reboot because the system is still busy
then. They use plain sleeps, not retry loops, so each test is easy to read.

**Force-stop delay.** The process can still be listed for a moment after
`am force-stop` returns, so `test_force_stop` waits 1 second before checking that
the pid is gone.

**Restart after crash.** Android sometimes restarts an app right after it crashes.
If that happens, the "process is gone" check in `test_controlled_crash` fails.
This has not been seen yet, because the test skips on the current release-build target.

## Results log

Fill in from real runs on the device above.

| Run | Date | Command | Result | Notes |
|---|---|---|---|---|
| 1 | 2026-12-15 | `pytest` | 3 failed, 6 passed, 3 errors (279s) | First full run, before the ColorOS Developer options were set. Permission scenarios failed with `SecurityException: GRANT_RUNTIME_PERMISSIONS` because "Disable permission monitoring" was off. `test_force_stop` errored at setup with `AdbTimeout` on `adb install` — "Install via USB" was off, so the install waited on an on-screen confirmation until the 30s deadline. Reboot test timed out after 180s because usbipd was attached without `--auto-attach`; the remaining errors were downstream of the device never returning. |
| 2 | 2026-12-15 | `pytest -m "not slow"` | 9 passed, 1 skipped | After enabling both ColorOS Developer options and restarting the phone. Skip is `test_controlled_crash` on a release-build target, as expected. |
| 3 | 2026-12-15 | `pytest -m slow` | 1 passed | Reboot recovery with `--auto-attach` running. Phone returned to WSL and finished booting within the 180s window. |
| 4 | | | | |
| 5 | | | | |
| 6 | | | | |
| 7 | | | | |
| 8 | | | | |
| 9 | | | | |
| 10 | | | | |

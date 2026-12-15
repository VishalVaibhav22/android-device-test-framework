# DroidCheck

DroidCheck is a small Python test framework that drives a real Android device
over ADB and runs automated device-health scenarios with pytest. It covers boot
checks, app install and launch, runtime permissions, force-stop and reboot
recovery. Every ADB call has a timeout, so a hung or unplugged device can never
freeze the suite. When a test fails, the framework saves the device's logcat and
device info to a timestamped folder, and every run writes a JUnit XML report for CI.

## Prerequisites

This is the setup the suite was built and validated on:

- Windows 11 with WSL2 running Ubuntu
- [usbipd-win](https://github.com/dorssel/usbipd-win) on the Windows side, to pass the phone's USB connection into WSL
- Android platform-tools (`adb`) installed inside WSL, not on Windows
- Python 3.10 or newer inside WSL
- A realme 10 (RMX3630) on Android 14 (API 34) with USB debugging enabled

Any Android device or a running AVD should work, but the steps below are for this setup.

## Setup

### 1. Phone: Developer options

Enable Developer options (tap *Build number* seven times), then turn on:

- **USB debugging**
- **Install via USB**: without it, ColorOS blocks `adb install` and the install scenarios fail
- **Disable permission monitoring**: without it, ColorOS rejects `pm grant` and
  `pm revoke` with a `SecurityException` and the permission scenarios fail

### 2. Windows: share the phone with WSL

Plug the phone in, then in an **administrator** PowerShell:

```powershell
usbipd list                                      # find the phone's BUSID, e.g. 2-3
usbipd bind --busid <BUSID>                      # one-time: allow the device to be shared
usbipd attach --wsl --busid <BUSID> --auto-attach
```

Use `--auto-attach` and leave that PowerShell window open. A phone that reboots
disconnects from USB and connects again as a new device. Without `--auto-attach`
it reconnects to Windows instead of WSL, and `test_reboot_recovery` times out
waiting for it.

If `adb` is also installed on Windows, run `adb kill-server` there first so it
does not hold on to the device.

### 3. WSL: install adb and the project

```bash
sudo apt install adb
git clone https://github.com/VishalVaibhav22/android-device-test-framework.git
cd android-device-test-framework
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Check that the phone is visible. Accept the "Allow USB debugging?" prompt on
the phone the first time:

```bash
adb devices
```

The phone should be listed with state `device`. If it shows `unauthorized`, accept
the prompt on the phone. If it does not appear, repeat step 2.

Put the test APK at `apks/binaryeye.apk`. It is BinaryEye from F-Droid; the APK is
not committed to the repository.

## Running

Run every command from the repository root:

```bash
pytest                       # all scenarios, including the reboot
pytest -m "not slow"         # everything except the reboot, for fast iteration
pytest tests/test_boot.py    # one file
```

Each run writes `reports/junit.xml`.

## Scenarios

| # | Test | File | What it checks |
|---|---|---|---|
| 1 | `test_device_connected` | `test_boot.py` | `adb devices` lists exactly one device in state `device` |
| 2 | `test_boot_completed` | `test_boot.py` | `sys.boot_completed` is `1` |
| 3 | `test_package_manager_responsive` | `test_boot.py` | `pm list packages` is non-empty and includes `android` and `com.android.shell` |
| 4 | `test_install_apk` | `test_app_lifecycle.py` | The test APK installs and appears in the package list |
| 5 | `test_launch_app` | `test_app_lifecycle.py` | Launching with `monkey` starts a process (`pidof` returns a pid) |
| 6 | `test_uninstall_apk` | `test_app_lifecycle.py` | After uninstall, the package is gone from the package list |
| 7 | `test_grant_permission` | `test_permissions.py` | `pm grant` leaves `CAMERA` granted in `dumpsys package` |
| 8 | `test_revoke_permission` | `test_permissions.py` | After grant then `pm revoke`, `CAMERA` is no longer granted |
| 9 | `test_force_stop` | `test_stability.py` | A running app has no pid after `am force-stop` |
| 10 | `test_reboot_recovery` *(slow)* | `test_stability.py` | After `adb reboot` the device comes back, and the app is still installed and launchable |
| – | `test_controlled_crash` | `test_stability.py` | `am crash` kills the app and logcat records the crash. Skips unless the app is debuggable or the device is rooted |

## Sample output

A passing run:

```text
============================= test session starts ==============================
platform linux -- Python 3.14.4, pytest-9.2.0, pluggy-1.7.0 -- /home/vishal/android-device-test-framework/venv/bin/python3
cachedir: .pytest_cache
rootdir: /home/vishal/android-device-test-framework
configfile: pytest.ini
testpaths: tests
collecting ... collected 11 items / 1 deselected / 10 selected

tests/test_app_lifecycle.py::test_install_apk PASSED                     [ 10%]
tests/test_app_lifecycle.py::test_launch_app PASSED                      [ 20%]
tests/test_app_lifecycle.py::test_uninstall_apk PASSED                   [ 30%]
tests/test_boot.py::test_device_connected PASSED                         [ 40%]
tests/test_boot.py::test_boot_completed PASSED                           [ 50%]
tests/test_boot.py::test_package_manager_responsive PASSED               [ 60%]
tests/test_permissions.py::test_grant_permission PASSED                  [ 70%]
tests/test_permissions.py::test_revoke_permission PASSED                 [ 80%]
tests/test_stability.py::test_force_stop PASSED                          [ 90%]
tests/test_stability.py::test_controlled_crash SKIPPED (am crash nee...) [100%]

- generated xml file: /home/vishal/android-device-test-framework/reports/junit.xml -
================= 9 passed, 1 skipped, 1 deselected in 44.04s ==================
```

The artifact folder from a failing run:

```text
artifacts/20261215_114349_test_grant_permission/
-rw-r--r-- 1 vishal vishal     868 Dec 15 11:43 device_info.txt
-rw-r--r-- 1 vishal vishal 1470632 Dec 15 11:43 logcat.txt

artifacts/20261215_114734_test_reboot_recovery/
-rw-r--r-- 1 vishal vishal 135 Dec 15 11:48 device_info.txt
-rw-r--r-- 1 vishal vishal  88 Dec 15 11:48 logcat.txt
```

The second folder is a degraded capture: the device had disconnected, so each file
holds the adb error instead of real output, and the original test failure was still reported.

Each failure folder contains `logcat.txt` (the output of `adb logcat -d -v threadtime`)
and `device_info.txt` (manufacturer, model, Android version, SDK level, build
fingerprint and `dumpsys battery`).

## Design notes

**Why does every ADB call have a timeout?**
ADB can wait forever if the device disconnects in the middle of a command. Every call
goes through `run_adb()` in `droidcheck/adb.py`, which gives it a deadline and raises
`AdbTimeout` when the deadline passes. A dead device then shows up as a normal
test failure instead of a frozen terminal.

**Why are artifacts collected only on failure?**
Logcat is large and mostly noise, so saving it for every test would bury the
useful output. The `pytest_runtest_makereport` hook in `tests/conftest.py` checks
each test's result and collects artifacts only when the test body failed. A
green run leaves nothing behind, and each failure gets exactly one folder.

**Why JUnit XML?**
Jenkins, GitHub Actions and most other CI systems read JUnit XML without extra
setup. pytest can write it with one option in `pytest.ini`, so the suite can go
into a pipeline without a custom reporter.

**Why `monkey` instead of `am start`?**
`am start` needs the exact name of the app's main activity, and that name is
different for every app. `monkey -p <package> -c android.intent.category.LAUNCHER 1`
launches whatever the launcher would open, so the framework works with any APK
given only its package name.

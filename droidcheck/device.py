"""Named device operations, so tests read like English instead of shell strings."""
import time

from droidcheck.adb import AdbTimeout, run_adb, run_shell
from droidcheck.config import BOOT_DROP_TIMEOUT


def list_devices() -> list[tuple[str, str]]:
    devices = []
    for line in run_adb(["devices"]).splitlines():
        # skip the "List of devices attached" header and "* daemon started" lines
        if line.startswith("List of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) == 2:
            devices.append((parts[0], parts[1]))
    return devices


def is_boot_completed() -> bool:
    return run_shell("getprop sys.boot_completed") == "1"


def wait_for_boot(timeout: int) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        # while rebooting the device is missing or half-up, so adb errors are expected
        try:
            if is_boot_completed():
                return
        except (RuntimeError, AdbTimeout):
            pass
        time.sleep(2)
    raise AdbTimeout(f"device did not finish booting within {timeout}s")


def list_packages() -> list[str]:
    packages = []
    for line in run_shell("pm list packages").splitlines():
        packages.append(line.strip().removeprefix("package:"))
    return packages


def is_installed(pkg: str) -> bool:
    return pkg in list_packages()


def install(apk_path: str) -> None:
    output = run_adb(["install", "-r", apk_path])
    assert "Success" in output, f"install of {apk_path} failed: {output}"


def uninstall(pkg: str) -> None:
    run_adb(["uninstall", pkg])


def launch(pkg: str) -> None:
    run_shell(f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1")


def pid_of(pkg: str) -> int | None:
    # pidof exits with code 1 when the process is not running
    try:
        output = run_shell(f"pidof {pkg}")
    except RuntimeError:
        return None
    if output == "":
        return None
    return int(output.split()[0])


def force_stop(pkg: str) -> None:
    run_shell(f"am force-stop {pkg}")


def grant(pkg: str, perm: str) -> None:
    run_shell(f"pm grant {pkg} {perm}")


def revoke(pkg: str, perm: str) -> None:
    run_shell(f"pm revoke {pkg} {perm}")


def is_granted(pkg: str, perm: str) -> bool:
    return f"{perm}: granted=true" in run_shell(f"dumpsys package {pkg}")


def reboot() -> None:
    run_adb(["reboot"])
    # the old system keeps reporting boot_completed=1 for a few seconds after
    # "adb reboot", so wait_for_boot would pass too early unless the device goes first
    deadline = time.time() + BOOT_DROP_TIMEOUT
    while time.time() < deadline:
        states = [state for serial, state in list_devices()]
        if "device" not in states:
            return
        time.sleep(1)
    raise AdbTimeout(f"device did not go down within {BOOT_DROP_TIMEOUT}s of reboot")


def crash_app(pkg: str) -> None:
    run_shell(f"am crash {pkg}")


def is_crashable(pkg: str) -> bool:
    # run-as fails with a non-zero exit unless the app is debuggable
    try:
        run_shell(f"run-as {pkg} true")
        return True
    except RuntimeError:
        pass
    return "uid=0" in run_shell("id")


def clear_logcat() -> None:
    run_adb(["logcat", "-c"])


def dump_logcat() -> str:
    return run_adb(["logcat", "-d", "-v", "threadtime"])


def device_info() -> str:
    props = [
        "ro.product.manufacturer",
        "ro.product.model",
        "ro.build.version.release",
        "ro.build.version.sdk",
        "ro.build.fingerprint",
    ]
    lines = []
    for prop in props:
        lines.append(f"{prop}: {run_shell(f'getprop {prop}')}")
    lines.append("")
    lines.append(run_shell("dumpsys battery"))
    return "\n".join(lines)

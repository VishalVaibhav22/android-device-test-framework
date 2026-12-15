import time

import pytest

from droidcheck.config import BOOT_TIMEOUT


def test_force_stop(device, installed_app):
    device.launch(installed_app)
    # monkey returns as soon as the intent is sent, before the process has started
    time.sleep(3)
    assert device.pid_of(installed_app) is not None

    device.force_stop(installed_app)
    # the process takes a moment to be torn down after force-stop returns
    time.sleep(1)
    assert device.pid_of(installed_app) is None


def test_controlled_crash(device, installed_app):
    if not device.is_crashable(installed_app):
        pytest.skip(f"am crash needs a debuggable target or root; {installed_app} is a release build")

    device.launch(installed_app)
    # monkey returns as soon as the intent is sent, before the process has started
    time.sleep(3)
    assert device.pid_of(installed_app) is not None

    device.crash_app(installed_app)
    # give the crash time to reach logcat and the process time to die
    time.sleep(2)
    assert device.pid_of(installed_app) is None

    log = device.dump_logcat()
    process_died = f"Process {installed_app}" in log and "has died" in log
    assert "FATAL EXCEPTION" in log or process_died


# kept last because the reboot takes the device down for any test that runs after it
@pytest.mark.slow
def test_reboot_recovery(device, installed_app):
    assert device.is_installed(installed_app)

    device.reboot()
    device.wait_for_boot(BOOT_TIMEOUT)

    serial, state = device.list_devices()[0]
    assert state == "device"
    assert device.is_installed(installed_app)

    device.launch(installed_app)
    # right after boot the system is still busy, so the app starts slower than usual
    time.sleep(5)
    assert device.pid_of(installed_app) is not None

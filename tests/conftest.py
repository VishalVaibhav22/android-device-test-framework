import pytest

from droidcheck import artifacts
from droidcheck import device as device_module
from droidcheck.config import TEST_APK, TEST_PACKAGE


@pytest.fixture(scope="session")
def device():
    devices = device_module.list_devices()
    assert len(devices) == 1, f"expected exactly one connected device, found {devices}"

    serial, state = devices[0]
    assert state == "device", f"{serial} is '{state}', check that USB debugging is authorised"
    assert device_module.is_boot_completed(), f"{serial} has not finished booting"

    device_module.clear_logcat()
    return device_module


@pytest.fixture
def installed_app(device):
    device.install(TEST_APK)
    yield TEST_PACKAGE
    device.uninstall(TEST_PACKAGE)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    # only the "call" phase is the test body, so setup or teardown errors
    # do not produce artifacts and each real failure gets exactly one folder
    if report.when == "call" and report.failed:
        path = artifacts.collect(item.name)
        print(f"\nartifacts saved to {path}")

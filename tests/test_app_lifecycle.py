import time

from droidcheck.config import TEST_APK, TEST_PACKAGE


def test_install_apk(device, installed_app):
    assert device.is_installed(installed_app)


def test_launch_app(device, installed_app):
    device.launch(installed_app)
    # monkey returns as soon as the intent is sent, before the process has started
    time.sleep(3)
    assert device.pid_of(installed_app) is not None


def test_uninstall_apk(device):
    # not using installed_app here, its teardown would fail uninstalling a second time
    device.install(TEST_APK)
    device.uninstall(TEST_PACKAGE)
    assert not device.is_installed(TEST_PACKAGE)

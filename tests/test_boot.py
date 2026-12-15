def test_device_connected(device):
    devices = device.list_devices()
    assert len(devices) == 1
    serial, state = devices[0]
    assert state == "device"


def test_boot_completed(device):
    assert device.is_boot_completed()


def test_package_manager_responsive(device):
    packages = device.list_packages()
    assert len(packages) > 0
    assert "android" in packages
    assert "com.android.shell" in packages

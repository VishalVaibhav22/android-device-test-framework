from droidcheck.config import PERMISSION_PACKAGE, TEST_PERMISSION


def test_grant_permission(device, installed_app):
    device.grant(PERMISSION_PACKAGE, TEST_PERMISSION)
    assert device.is_granted(PERMISSION_PACKAGE, TEST_PERMISSION)


def test_revoke_permission(device, installed_app):
    # grant first so the revoke is a real change, not a no-op on a fresh install
    device.grant(PERMISSION_PACKAGE, TEST_PERMISSION)
    device.revoke(PERMISSION_PACKAGE, TEST_PERMISSION)
    assert not device.is_granted(PERMISSION_PACKAGE, TEST_PERMISSION)

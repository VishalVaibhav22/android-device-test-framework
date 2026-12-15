"""Saves logcat and device info into a timestamped folder when a test fails."""
from datetime import datetime
from pathlib import Path

from droidcheck import device

ARTIFACTS_DIR = Path("artifacts")


def save_output(file_path: Path, read_output) -> None:
    # the device may be the reason the test failed, so a broken dump is written
    # down instead of raised, otherwise it would hide the real failure
    try:
        text = read_output()
    except Exception as error:
        text = f"could not collect: {error!r}"
    file_path.write_text(text)


def collect(test_name: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = ARTIFACTS_DIR / f"{timestamp}_{test_name}"
    folder.mkdir(parents=True, exist_ok=True)

    save_output(folder / "logcat.txt", device.dump_logcat)
    save_output(folder / "device_info.txt", device.device_info)
    return folder

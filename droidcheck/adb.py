"""The only place in the project that runs a subprocess."""
import subprocess

from droidcheck.config import ADB, DEFAULT_TIMEOUT


class AdbTimeout(Exception):
    pass


def run_adb(args: list[str], timeout: int = DEFAULT_TIMEOUT) -> str:
    command = [ADB] + args
    command_text = " ".join(command)

    # adb hangs forever if the device is unplugged, so every call gets a deadline.
    # errors="replace" because logcat can contain bytes that are not valid UTF-8.
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, errors="replace", timeout=timeout
        )
    except subprocess.TimeoutExpired:
        raise AdbTimeout(f"'{command_text}' did not finish within {timeout}s")

    if result.returncode != 0:
        # some adb shell commands print their error to stdout instead of stderr
        error_text = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(
            f"'{command_text}' failed with exit code {result.returncode}: {error_text}"
        )

    return result.stdout.strip()


def run_shell(command: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    return run_adb(["shell", command], timeout)

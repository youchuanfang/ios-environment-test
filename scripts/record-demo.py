import argparse
import os
from pathlib import Path
import signal
import subprocess
import time


BUNDLE_ID = "com.example.iosenvironmentcheck"
ARTIFACTS = Path("artifacts")


def wait_for_cue(cue, test, timeout, recorder=None):
    deadline = time.monotonic() + timeout
    while not cue.exists():
        if test.poll() is not None:
            raise RuntimeError(f"XCUITest exited with status {test.returncode} before cue {cue.name}")
        if recorder and recorder.poll() is not None:
            raise RuntimeError(f"simctl recordVideo exited with status {recorder.returncode}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for on-device cue {cue.name}")
        time.sleep(0.2)
    print(f"Simulator cue: {cue.name}", flush=True)


def stop_recording(recorder):
    if recorder.poll() is not None:
        raise RuntimeError(f"simctl recordVideo stopped early with status {recorder.returncode}")
    recorder.send_signal(signal.SIGINT)
    try:
        status = recorder.wait(timeout=20)
    except subprocess.TimeoutExpired:
        recorder.kill()
        recorder.wait()
        raise RuntimeError("simctl did not finalize the MP4 after SIGINT")
    print(f"Recorder exited after SIGINT with status {status}", flush=True)
    if status not in (0, 130, -signal.SIGINT):
        raise RuntimeError(f"simctl recordVideo failed with status {status}")


def record(test_command):
    udid = os.environ["SIMULATOR_UDID"]
    simctl = ["xcrun", "simctl"]
    container = Path(subprocess.check_output(
        [*simctl, "get_app_container", udid, BUNDLE_ID, "data"], text=True).strip())
    cues = container / "Documents" / "ci-demo"
    for name in ("ready", "saved", "returned"):
        (cues / name).unlink(missing_ok=True)
    io = [*simctl, "io", udid]
    print(f"Recording and running XCUITest on {udid}", flush=True)
    test = subprocess.Popen(test_command, start_new_session=True)
    recorder = None
    try:
        wait_for_cue(cues / "ready", test, timeout=180)
        recorder = subprocess.Popen([*io, "recordVideo", "--codec=h264", "--force",
                                     str(ARTIFACTS / "demo.mp4")])
        time.sleep(1)
        subprocess.run([*io, "screenshot", str(ARTIFACTS / "home.png")], check=True, timeout=10)
        wait_for_cue(cues / "saved", test, timeout=45, recorder=recorder)
        time.sleep(1.2)
        subprocess.run([*io, "screenshot", str(ARTIFACTS / "notes.png")], check=True, timeout=10)
        wait_for_cue(cues / "returned", test, timeout=21, recorder=recorder)
        time.sleep(4)
    finally:
        try:
            if recorder is not None:
                stop_recording(recorder)
        finally:
            try:
                status = test.wait(timeout=40)
                print(f"Recorded XCUITest exit status: {status}", flush=True)
            except subprocess.TimeoutExpired:
                os.killpg(test.pid, signal.SIGTERM)
                try:
                    test.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(test.pid, signal.SIGKILL)
                    test.wait()
                raise RuntimeError("XCUITest did not finish after capture")
    return status


parser = argparse.ArgumentParser()
parser.add_argument("test_command", nargs=argparse.REMAINDER)
args = parser.parse_args()
raise SystemExit(record(args.test_command))

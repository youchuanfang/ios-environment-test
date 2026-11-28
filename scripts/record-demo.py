import argparse
import os
from pathlib import Path
import re
import signal
import subprocess
import threading
import time


ARTIFACTS = Path("artifacts")
HOME_QUERY = r'Waiting [\d.]+s for "home.count" StaticText to exist'
PHASES = {
    "ready": re.compile(r"CAPTURE_HOME_READY|" + HOME_QUERY),
    "saved": re.compile(r'CAPTURE_NOTE_SAVED|Waiting [\d.]+s for "A fern beside the trail" StaticText to exist'),
    "returned": re.compile(r"CAPTURE_HOME_RETURNED|" + HOME_QUERY),
}


def read_test_log(stream, events):
    # Activity names are stable; the corresponding visible-element waits give the same cues.
    phases = iter(PHASES.items())
    current = next(phases, None)
    for line in stream:
        print(line, end="", flush=True)
        if current and re.match(r"\s*t =\s*[\d.]+s", line) and current[1].search(line):
            events[current[0]].set()
            current = next(phases, None)


def wait_for_cue(name, event, test, log_reader, timeout, recorder=None):
    deadline = time.monotonic() + timeout
    while not event.wait(0.2):
        if test.poll() is not None and not log_reader.is_alive():
            raise RuntimeError(f"XCUITest exited with status {test.returncode} before cue {name}")
        if recorder and recorder.poll() is not None:
            raise RuntimeError(f"simctl recordVideo exited with status {recorder.returncode}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for XCTest activity {name}")
    print(f"Simulator cue: {name}", flush=True)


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
    io = [*simctl, "io", udid]
    print(f"Recording and running XCUITest on {udid}", flush=True)
    events = {name: threading.Event() for name in PHASES}
    test = subprocess.Popen(test_command, start_new_session=True, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log_reader = threading.Thread(target=read_test_log, args=(test.stdout, events), daemon=True)
    log_reader.start()
    recorder = None
    try:
        wait_for_cue("ready", events["ready"], test, log_reader, timeout=180)
        recorder = subprocess.Popen([*io, "recordVideo", "--codec=h264", "--force",
                                     str(ARTIFACTS / "demo.mp4")])
        time.sleep(1)
        subprocess.run([*io, "screenshot", str(ARTIFACTS / "home.png")], check=True, timeout=10)
        wait_for_cue("saved", events["saved"], test, log_reader, timeout=50, recorder=recorder)
        time.sleep(1.2)
        subprocess.run([*io, "screenshot", str(ARTIFACTS / "notes.png")], check=True, timeout=10)
        wait_for_cue("returned", events["returned"], test, log_reader, timeout=24, recorder=recorder)
        time.sleep(4)
    finally:
        try:
            if recorder is not None:
                stop_recording(recorder)
        finally:
            try:
                status = test.wait(timeout=40)
                log_reader.join(timeout=5)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("test_command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    raise SystemExit(record(args.test_command))

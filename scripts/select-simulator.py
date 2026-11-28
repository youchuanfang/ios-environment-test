import json
import os
from pathlib import Path
import re
import subprocess


def output(*command, env=None):
    return subprocess.check_output(command, env=env, text=True).strip()


def version(value):
    return tuple(map(int, re.search(r"\d+(?:\.\d+)*", value).group().split(".")))


def select():
    default = Path(output("xcode-select", "-p")).resolve()
    installs = sorted(Path("/Applications").glob("Xcode_*.app"),
                      key=lambda path: version(path.stem), reverse=True)
    developers = dict.fromkeys([default, *((path / "Contents/Developer").resolve() for path in installs)])
    for developer in developers:
        env = {**os.environ, "DEVELOPER_DIR": str(developer)}
        try:
            sdk = output("xcrun", "--sdk", "iphonesimulator", "--show-sdk-version", env=env)
            runtimes = json.loads(output("xcrun", "simctl", "list", "runtimes", "-j", env=env))["runtimes"]
            devices = json.loads(output("xcrun", "simctl", "list", "devices", "available", "-j", env=env))["devices"]
        except subprocess.CalledProcessError:
            continue
        print(f"{developer}: Simulator SDK {sdk}", flush=True)
        for runtime in sorted(runtimes, key=lambda item: version(item["version"]), reverse=True):
            if not runtime["isAvailable"] or ".iOS-" not in runtime["identifier"]:
                continue
            if version(runtime["version"])[0] != version(sdk)[0] or version(runtime["version"]) > version(sdk):
                continue
            iphones = [item for item in devices.get(runtime["identifier"], [])
                       if item["isAvailable"] and item["name"].startswith("iPhone")]
            if iphones:
                # Prefer a standard-sized numeric iPhone from the installed runtime.
                device = max(iphones, key=lambda item: (
                    bool(re.fullmatch(r"iPhone \d+", item["name"])),
                    version(item["name"]) if re.search(r"\d", item["name"]) else (0,),
                    item["name"],
                ))
                return developer, env, sdk, runtime, device
    raise SystemExit("No available iPhone simulator matched any installed Xcode Simulator SDK.")


developer, env, sdk, runtime, device = select()
details = {
    "runner_label": "macos-15",
    "runner_arch": os.environ.get("RUNNER_ARCH"),
    "runner_image": os.environ.get("ImageVersion"),
    "run_id": os.environ.get("GITHUB_RUN_ID"),
    "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
    "commit": os.environ.get("GITHUB_SHA"),
    "macos": output("sw_vers"),
    "developer_dir": str(developer),
    "xcode": output("xcodebuild", "-version", env=env),
    "swift": output("xcrun", "swift", "--version", env=env),
    "iphoneos_sdk": output("xcrun", "--sdk", "iphoneos", "--show-sdk-version", env=env),
    "iphonesimulator_sdk": sdk,
    "runtime": {key: runtime[key] for key in ("name", "version", "buildversion", "identifier")},
    "device": {key: device[key] for key in ("name", "udid", "deviceTypeIdentifier")},
    "xcodegen": output("xcodegen", "--version"),
    "ffmpeg": output("ffmpeg", "-version").splitlines()[0],
}
report = json.dumps(details, indent=2)
Path("artifacts/environment.json").write_text(report + "\n", encoding="utf-8")
print(report, flush=True)
with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as file:
    file.write(f"DEVELOPER_DIR={developer}\nSIMULATOR_UDID={device['udid']}\n")
subprocess.run(["xcrun", "simctl", "list", "runtimes"], env=env, check=True)
subprocess.run(["xcrun", "simctl", "list", "devices", "available"], env=env, check=True)

"""Builds clapcast-camera.apk without Gradle: python build.py

Needs JDK 17+ and the Android SDK (platform and build-tools) in ANDROID_HOME or C:/Android/sdk.
The signing key lives outside the project, in ~/.clapcast-android. Keep a copy of that folder:
phones accept an update only if it is signed with the same key.
"""
import os
import secrets
import shutil
import subprocess
import zipfile
from pathlib import Path

VERSION_CODE, VERSION = 2, "0.2"
HERE = Path(__file__).resolve().parent
SDK = Path(os.environ.get("ANDROID_HOME") or "C:/Android/sdk")
KEYS = Path(os.environ.get("CLAPCAST_KEYS") or Path.home() / ".clapcast-android")


def newest(folder):
    return max((SDK / folder).iterdir(), key=lambda p: [int(n) for n in p.name.split("-")[-1].split(".")])


def run(*command, **more):
    subprocess.run([str(c) for c in command], cwd=HERE, check=True, **more)     # relative paths: aapt2 needs ASCII


def signing_key():
    store, password = KEYS / "clapcast.p12", KEYS / "password.txt"
    if not store.exists():
        KEYS.mkdir(parents=True, exist_ok=True)
        password.write_text(secrets.token_urlsafe(24), encoding="ascii")
        run("keytool", "-genkeypair", "-keystore", store, "-storetype", "PKCS12", "-storepass:file", password,
            "-alias", "clapcast", "-keyalg", "RSA", "-keysize", "3072", "-validity", "18000",
            "-dname", "CN=Clapcast")
    return store, password


def main():
    tools, jar = newest("build-tools"), newest("platforms") / "android.jar"
    build = HERE / "build"
    shutil.rmtree(build, ignore_errors=True)
    (build / "classes").mkdir(parents=True)
    run(tools / "aapt2", "compile", "--dir", "res", "-o", "build/res.zip")
    run(tools / "aapt2", "link", "-o", "build/raw.apk", "-I", jar, "--manifest", "AndroidManifest.xml",
        "--java", "build/gen", "--min-sdk-version", 26, "--target-sdk-version", 34,
        "--version-code", VERSION_CODE, "--version-name", VERSION, "build/res.zip")
    sources = [p.relative_to(HERE).as_posix() for d in ("src", "build/gen") for p in (HERE / d).rglob("*.java")]
    run("javac", "-nowarn", "-encoding", "UTF-8", "-source", 17, "-target", 17, "-Xlint:-options",
        "-XDstringConcat=inline", "-cp", jar, "-d", "build/classes", *sources)
    classes = [p.relative_to(HERE).as_posix() for p in (build / "classes").rglob("*.class")]
    run("java", "-cp", tools / "lib/d8.jar", "com.android.tools.r8.D8", "--release", "--lib", jar,
        "--min-api", 26, "--output", "build", *classes)
    with zipfile.ZipFile(build / "raw.apk", "a", zipfile.ZIP_DEFLATED) as apk:
        apk.write(build / "classes.dex", "classes.dex")
    run(tools / "zipalign", "-f", 4, "build/raw.apk", "build/clapcast-camera.apk")
    store, password = signing_key()
    run("java", "-jar", tools / "lib/apksigner.jar", "sign", "--ks", store, "--ks-pass", f"file:{password}",
        "--ks-key-alias", "clapcast", "build/clapcast-camera.apk")
    run("java", "-jar", tools / "lib/apksigner.jar", "verify", "build/clapcast-camera.apk")
    done = build / "clapcast-camera.apk"
    print(done, done.stat().st_size)


if __name__ == "__main__":
    main()

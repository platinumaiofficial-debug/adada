"""
build_apk.py
Takes a web project (index.html + assets), an app name, a package name,
and an optional icon, and produces a signed-debug APK using a bundled
Android WebView wrapper template.

Requires on the machine that RUNS this (not on the machine that just
installs the wizard):
  - JDK 17
  - Android SDK (cmdline-tools + platform 34 + build-tools) with
    ANDROID_HOME / ANDROID_SDK_ROOT set, OR the SDK installed at the
    default Android Studio location.
  - Gradle 8.x available on PATH (`gradle -v` must work).

This module has no GUI code so it can be unit-tested or reused headless.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:
    from PIL import Image
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

ICON_SIZES = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}


class BuildError(Exception):
    pass


def resource_path(relative_path):
    """Resolve a path both in dev mode and when frozen by PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


def sanitize_app_name_for_project(app_name):
    safe = re.sub(r"[^A-Za-z0-9_]+", "", app_name.replace(" ", ""))
    return safe or "MyApp"


def validate_package_name(package_name):
    pattern = r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$"
    if not re.match(pattern, package_name):
        raise BuildError(
            "Package name must look like com.example.myapp "
            "(letters, numbers, underscores, at least one dot, "
            "no segment starting with a number)."
        )


def find_android_sdk():
    for var in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        val = os.environ.get(var)
        if val and os.path.isdir(val):
            return val
    guess = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk")
    if os.path.isdir(guess):
        return guess
    return None


def find_gradle():
    gradle_cmd = "gradle.bat" if os.name == "nt" else "gradle"
    path = shutil.which(gradle_cmd) or shutil.which("gradle")
    return path


def make_icons(icon_source_path, dest_res_dir, log):
    if icon_source_path and HAVE_PIL:
        try:
            img = Image.open(icon_source_path).convert("RGBA")
        except Exception as e:
            raise BuildError(f"Could not open icon image: {e}")
        for folder, size in ICON_SIZES.items():
            out_dir = os.path.join(dest_res_dir, folder)
            os.makedirs(out_dir, exist_ok=True)
            resized = img.resize((size, size), Image.LANCZOS)
            resized.save(os.path.join(out_dir, "ic_launcher.png"))
            resized.save(os.path.join(out_dir, "ic_launcher_round.png"))
        log("Icon applied at all densities.")
    else:
        if icon_source_path and not HAVE_PIL:
            log("Pillow not installed - using default icon instead of your custom icon.")
        # Fallback: generate a very simple solid-color icon so the build
        # never fails just because no icon was supplied.
        for folder, size in ICON_SIZES.items():
            out_dir = os.path.join(dest_res_dir, folder)
            os.makedirs(out_dir, exist_ok=True)
            if HAVE_PIL:
                img = Image.new("RGBA", (size, size), (33, 150, 243, 255))
                img.save(os.path.join(out_dir, "ic_launcher.png"))
                img.save(os.path.join(out_dir, "ic_launcher_round.png"))


def replace_tokens_in_file(path, replacements):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    for token, value in replacements.items():
        content = content.replace(token, value)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def build(
    web_root,
    app_name,
    package_name,
    icon_path,
    output_dir,
    build_type="debug",
    log=print,
):
    """
    web_root: folder that contains index.html (and any css/js/img assets)
    app_name: human-readable app name shown under the icon
    package_name: e.g. com.example.myapp
    icon_path: path to a .png (or None)
    output_dir: where the final .apk gets copied
    build_type: "debug" or "release" (release requires a keystore; not
                wired up in this simple version - use debug)
    """
    if not os.path.isfile(os.path.join(web_root, "index.html")):
        raise BuildError("index.html was not found in the selected folder.")

    validate_package_name(package_name)
    app_name_safe = sanitize_app_name_for_project(app_name)

    gradle = find_gradle()
    if not gradle:
        raise BuildError(
            "Gradle was not found on PATH. Install Gradle (or Android "
            "Studio, then add its Gradle to PATH) and try again."
        )

    sdk_dir = find_android_sdk()
    if not sdk_dir:
        raise BuildError(
            "Android SDK not found. Set ANDROID_HOME to your SDK folder "
            "(Android Studio > SDK Manager shows the path)."
        )

    template_dir = resource_path(os.path.join("template", "android_project"))
    if not os.path.isdir(template_dir):
        raise BuildError("Bundled Android template is missing.")

    work_dir = os.path.join(tempfile.gettempdir(), f"html2apk_{int(time.time())}")
    log(f"Preparing build in {work_dir}")
    shutil.copytree(template_dir, work_dir)

    # local.properties tells Gradle where the SDK lives
    with open(os.path.join(work_dir, "local.properties"), "w", encoding="utf-8") as f:
        sdk_dir_escaped = sdk_dir.replace("\\", "\\\\").replace(":", "\\:")
        f.write(f"sdk.dir={sdk_dir_escaped}\n")

    replacements = {
        "__PACKAGE_NAME__": package_name,
        "__APP_NAME__": app_name,
        "__APP_NAME_SAFE__": app_name_safe,
    }

    replace_tokens_in_file(os.path.join(work_dir, "settings.gradle"), replacements)
    replace_tokens_in_file(os.path.join(work_dir, "app", "build.gradle"), replacements)
    replace_tokens_in_file(
        os.path.join(work_dir, "app", "src", "main", "AndroidManifest.xml"),
        replacements,
    )
    replace_tokens_in_file(
        os.path.join(work_dir, "app", "src", "main", "res", "values", "strings.xml"),
        replacements,
    )

    # Place MainActivity.java into the correct package folder
    java_root = os.path.join(work_dir, "app", "src", "main", "java")
    template_java = os.path.join(java_root, "MainActivity.java.template")
    package_path = package_name.replace(".", os.sep)
    dest_java_dir = os.path.join(java_root, package_path)
    os.makedirs(dest_java_dir, exist_ok=True)
    dest_java_file = os.path.join(dest_java_dir, "MainActivity.java")
    shutil.move(template_java, dest_java_file)
    replace_tokens_in_file(dest_java_file, replacements)

    # Copy the user's web assets in
    assets_www = os.path.join(work_dir, "app", "src", "main", "assets", "www")
    if os.path.isdir(assets_www):
        shutil.rmtree(assets_www)
    shutil.copytree(web_root, assets_www)
    log("Web assets copied.")

    # Icons
    res_dir = os.path.join(work_dir, "app", "src", "main", "res")
    make_icons(icon_path, res_dir, log)

    # Build
    log(f"Running Gradle ({build_type}) - this can take a few minutes the first time...")
    task = "assembleDebug" if build_type == "debug" else "assembleRelease"
    proc = subprocess.run(
        [gradle, task, "--no-daemon"],
        cwd=work_dir,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-40:] + proc.stderr.splitlines()[-40:])
        raise BuildError(f"Gradle build failed:\n{tail}")

    apk_dir = os.path.join(work_dir, "app", "build", "outputs", "apk", build_type)
    apks = [f for f in os.listdir(apk_dir) if f.endswith(".apk")] if os.path.isdir(apk_dir) else []
    if not apks:
        raise BuildError("Build finished but no APK was produced.")

    os.makedirs(output_dir, exist_ok=True)
    final_name = f"{app_name_safe}.apk"
    final_path = os.path.join(output_dir, final_name)
    shutil.copy2(os.path.join(apk_dir, apks[0]), final_path)
    log(f"APK ready: {final_path}")

    shutil.rmtree(work_dir, ignore_errors=True)
    return final_path

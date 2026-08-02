# HTML to APK Wizard

A Windows wizard app that wraps an `index.html` project (plus its css/js/img
assets) into a native Android WebView app, lets you set the **app name**,
**package name**, and **icon**, then converts it to a downloadable **.apk** -
no loading screen and no watermark added to the output.

This folder is the full source. Because producing a real, working Android
build requires the actual Android SDK/Gradle toolchain (several GB, and
needs internet to install), it can't be embedded inside a chat sandbox - you
build it once on your own Windows PC, and the result is a normal installer
`.exe` you can hand to anyone.

## What you get after building

- `Output/HTML2APK-Wizard-Setup.exe` - a proper installer wizard (Next / Next
  / Install / Finish, Start Menu + optional desktop shortcut, uninstaller).
- Installed app: a small wizard GUI. Pick a folder with `index.html` → set
  name, package, icon → click **Convert to APK** → get a real `.apk` file.

## One-time setup (on the Windows machine you'll build with)

1. **Python 3.10+** - https://python.org (check "Add to PATH" during install)
2. **JDK 17** - https://adoptium.net
3. **Android SDK command-line tools** - easiest way is installing
   [Android Studio](https://developer.android.com/studio) once, opening its
   SDK Manager, and installing:
   - Android SDK Platform 34
   - Android SDK Build-Tools 34.x
   Then set an environment variable `ANDROID_HOME` to the SDK path shown in
   SDK Manager (typically `C:\Users\<you>\AppData\Local\Android\Sdk`).
4. **Gradle 8.x** on PATH - `choco install gradle` (if you use Chocolatey) or
   download from https://gradle.org/releases and add its `bin` folder to PATH.
   Verify with `gradle -v` in a new terminal.
5. **Inno Setup 6** - https://jrsoftware.org/isdl.php (only needed to build
   the installer `.exe` itself).

## Build steps

```bat
cd html2apk-wizard
build_exe.bat
```

This installs `pyinstaller` + `pillow` and produces `dist\html2apk-wizard.exe`
(the wizard app itself, standalone, no Python needed to run it).

Then open `installer\installer.iss` in Inno Setup and click **Compile**
(or run `iscc installer\installer.iss` from the Inno Setup install folder).
That produces `installer\Output\HTML2APK-Wizard-Setup.exe` - this is the
installer you distribute.

## Using the wizard once installed

1. Launch **HTML to APK Wizard**.
2. Select the folder containing your `index.html`.
3. Set the app name, package name (`com.yourname.appname`), and optionally
   a `.png` icon.
4. Choose where to save the `.apk`.
5. Click **Convert to APK**. The first build is slower (Gradle downloads
   its own dependencies once); later builds are fast.
6. The resulting `.apk` is a plain WebView wrapper around your page - no
   splash screen, no "made with" watermark, nothing added.

## Notes / limitations

- The APK produced is **debug-signed**, which is installable and fully
  functional on any device with "install from unknown sources" allowed, and
  fine for personal use or testing. For Play Store distribution you'd want
  a proper release keystore - `build_apk.py` has a `build_type="release"`
  path already; wiring up a keystore prompt is a small addition if you need
  it later.
- The wizard itself must be *built* on a machine with the Android SDK
  installed, but the *installer* it produces can be handed to someone else
  - though that person's machine also needs the SDK/Gradle/JDK installed
  for the Convert step to work, since that's what actually compiles Android
  apps. There's no way around that requirement - it's the same toolchain
  Android Studio itself uses.

"""
HTML to APK Wizard
A small desktop wizard that wraps an index.html project into a native
Android WebView app and builds it into an installable .apk.

No splash/loading animation is shown during conversion - the Convert
step just runs and reports the result, and the produced APK has no
added watermark or branding of its own.
"""

import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apk  # noqa: E402


APP_TITLE = "HTML to APK Wizard"


class WizardApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("560x420")
        self.resizable(False, False)

        self.web_root = tk.StringVar()
        self.app_name = tk.StringVar(value="My App")
        self.package_name = tk.StringVar(value="com.example.myapp")
        self.icon_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop"))
        self.result_apk_path = None

        container = ttk.Frame(self, padding=16)
        container.pack(fill="both", expand=True)
        self.container = container

        self.frames = {}
        for F in (WelcomePage, SourcePage, DetailsPage, ConvertPage, DonePage):
            frame = F(container, self)
            self.frames[F] = frame
            frame.place(x=0, y=0, relwidth=1, relheight=1)

        self.show(WelcomePage)

    def show(self, page_class):
        frame = self.frames[page_class]
        frame.on_show()
        frame.tkraise()


class WizardPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

    def on_show(self):
        pass

    def nav_buttons(self, back=None, next_label="Next", next_cmd=None, next_enabled=True):
        bar = ttk.Frame(self)
        bar.place(relx=1.0, rely=1.0, anchor="se", x=-4, y=-4)
        if back is not None:
            ttk.Button(bar, text="Back", command=lambda: self.app.show(back)).pack(side="left", padx=4)
        if next_cmd is not None:
            state = "normal" if next_enabled else "disabled"
            ttk.Button(bar, text=next_label, command=next_cmd, state=state).pack(side="left", padx=4)


class WelcomePage(WizardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        ttk.Label(self, text=APP_TITLE, font=("Segoe UI", 18, "bold")).pack(pady=(30, 10))
        ttk.Label(
            self,
            text="Turn an index.html project into an installable Android APK.\n"
                 "Choose your files, set a name, icon and package, then convert.",
            justify="center",
        ).pack(pady=10)
        self.nav_buttons(next_label="Get Started", next_cmd=lambda: app.show(SourcePage))


class SourcePage(WizardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        ttk.Label(self, text="Step 1: Select your web project", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(10, 10))
        ttk.Label(self, text="Choose the folder that contains your index.html").pack(anchor="w")

        row = ttk.Frame(self)
        row.pack(fill="x", pady=8)
        ttk.Entry(row, textvariable=app.web_root, width=52).pack(side="left", padx=(0, 6))
        ttk.Button(row, text="Browse...", command=self.browse).pack(side="left")

        self.nav_buttons(back=WelcomePage, next_cmd=self.go_next)

    def browse(self):
        folder = filedialog.askdirectory(title="Select folder containing index.html")
        if folder:
            self.app.web_root.set(folder)

    def go_next(self):
        folder = self.app.web_root.get().strip()
        if not folder or not os.path.isfile(os.path.join(folder, "index.html")):
            messagebox.showerror(APP_TITLE, "That folder doesn't contain an index.html file.")
            return
        self.app.show(DetailsPage)


class DetailsPage(WizardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        ttk.Label(self, text="Step 2: App details", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(10, 10))

        form = ttk.Frame(self)
        form.pack(fill="x")

        ttk.Label(form, text="App name:").grid(row=0, column=0, sticky="w", pady=6)
        ttk.Entry(form, textvariable=app.app_name, width=40).grid(row=0, column=1, sticky="w")

        ttk.Label(form, text="Package name:").grid(row=1, column=0, sticky="w", pady=6)
        ttk.Entry(form, textvariable=app.package_name, width=40).grid(row=1, column=1, sticky="w")
        ttk.Label(form, text="e.g. com.yourname.appname", foreground="#666").grid(row=2, column=1, sticky="w")

        ttk.Label(form, text="Icon (optional):").grid(row=3, column=0, sticky="w", pady=6)
        icon_row = ttk.Frame(form)
        icon_row.grid(row=3, column=1, sticky="w")
        ttk.Entry(icon_row, textvariable=app.icon_path, width=30).pack(side="left", padx=(0, 6))
        ttk.Button(icon_row, text="Choose...", command=self.browse_icon).pack(side="left")

        ttk.Label(form, text="Save APK to:").grid(row=4, column=0, sticky="w", pady=6)
        out_row = ttk.Frame(form)
        out_row.grid(row=4, column=1, sticky="w")
        ttk.Entry(out_row, textvariable=app.output_dir, width=30).pack(side="left", padx=(0, 6))
        ttk.Button(out_row, text="Choose...", command=self.browse_output).pack(side="left")

        self.nav_buttons(back=SourcePage, next_cmd=self.go_next)

    def browse_icon(self):
        f = filedialog.askopenfilename(title="Choose app icon", filetypes=[("PNG image", "*.png")])
        if f:
            self.app.icon_path.set(f)

    def browse_output(self):
        d = filedialog.askdirectory(title="Choose output folder")
        if d:
            self.app.output_dir.set(d)

    def go_next(self):
        if not self.app.app_name.get().strip():
            messagebox.showerror(APP_TITLE, "Please enter an app name.")
            return
        try:
            build_apk.validate_package_name(self.app.package_name.get().strip())
        except build_apk.BuildError as e:
            messagebox.showerror(APP_TITLE, str(e))
            return
        self.app.show(ConvertPage)


class ConvertPage(WizardPage):
    """No spinner / progress animation - plain status text only."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        ttk.Label(self, text="Step 3: Convert", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(10, 10))
        self.status = tk.Text(self, height=14, width=64, state="disabled")
        self.status.pack(pady=8)
        self.convert_btn = ttk.Button(self, text="Convert to APK", command=self.start_convert)
        self.convert_btn.pack(pady=6)
        self.back_btn = ttk.Button(self, text="Back", command=lambda: app.show(DetailsPage))
        self.back_btn.pack()

    def on_show(self):
        self._set_status("Ready. Click \"Convert to APK\" to begin.\n")

    def _set_status(self, text, append=False):
        self.status.configure(state="normal")
        if not append:
            self.status.delete("1.0", "end")
        self.status.insert("end", text)
        self.status.see("end")
        self.status.configure(state="disabled")

    def log(self, line):
        self._set_status(line + "\n", append=True)
        self.status.update_idletasks()

    def start_convert(self):
        self.convert_btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")
        self._set_status("")
        t = threading.Thread(target=self.run_build, daemon=True)
        t.start()

    def run_build(self):
        app = self.app
        try:
            apk_path = build_apk.build(
                web_root=app.web_root.get().strip(),
                app_name=app.app_name.get().strip(),
                package_name=app.package_name.get().strip(),
                icon_path=app.icon_path.get().strip() or None,
                output_dir=app.output_dir.get().strip(),
                build_type="debug",
                log=self.log,
            )
            app.result_apk_path = apk_path
            self.after(0, lambda: app.show(DonePage))
        except build_apk.BuildError as e:
            self.after(0, lambda: self._fail(str(e)))
        except Exception as e:  # noqa: BLE001
            self.after(0, lambda: self._fail(f"Unexpected error: {e}"))

    def _fail(self, message):
        self.log("FAILED: " + message)
        self.convert_btn.configure(state="normal")
        self.back_btn.configure(state="normal")


class DonePage(WizardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        ttk.Label(self, text="Done", font=("Segoe UI", 18, "bold")).pack(pady=(30, 10))
        self.path_label = ttk.Label(self, text="", wraplength=480, justify="center")
        self.path_label.pack(pady=10)

        row = ttk.Frame(self)
        row.pack(pady=10)
        ttk.Button(row, text="Open Containing Folder", command=self.open_folder).pack(side="left", padx=4)
        ttk.Button(row, text="Convert Another", command=self.restart).pack(side="left", padx=4)

    def on_show(self):
        self.path_label.configure(text=f"Your APK is ready:\n{self.app.result_apk_path}")

    def open_folder(self):
        folder = os.path.dirname(self.app.result_apk_path)
        if os.name == "nt":
            os.startfile(folder)  # noqa: S606
        else:
            subprocess.run(["xdg-open", folder])

    def restart(self):
        self.app.show(SourcePage)


if __name__ == "__main__":
    app = WizardApp()
    app.mainloop()

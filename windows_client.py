"""Portable Windows launcher for a Hermes WebUI hosted on a VPS."""
from __future__ import annotations
import json
import os
import shutil
import subprocess
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

APP_NAME = "Hermes WebUI Connector"
CONFIG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "HermesWebUIConnector"
CONFIG_FILE = CONFIG_DIR / "config.json"

def load_config() -> dict:
    defaults = {"host": "", "username": "", "ssh_port": 22, "remote_port": 8787, "local_port": 8787}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            defaults.update({k: data[k] for k in defaults if k in data})
    except (OSError, ValueError, TypeError):
        pass
    return defaults

def save_config(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

class Connector(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("510x390")
        self.minsize(480, 360)
        self.process: subprocess.Popen | None = None
        self.ssh_path = shutil.which("ssh")
        self.vars = {key: tk.StringVar(value=str(value)) for key, value in load_config().items()}
        self.status = tk.StringVar(value="Disconnected")
        self._build()

    def _build(self) -> None:
        root = ttk.Frame(self, padding=20)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="Hermes WebUI", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(root, text="Securely connect to the WebUI running beside Hermes Agent on your VPS.", wraplength=460).pack(anchor="w", pady=(4, 16))
        grid = ttk.Frame(root)
        grid.pack(fill="x")
        fields = [("VPS hostname / IP", "host"), ("SSH username", "username"), ("SSH port", "ssh_port"), ("Remote WebUI port", "remote_port"), ("Local browser port", "local_port")]
        for row, (label, key) in enumerate(fields):
            ttk.Label(grid, text=label).grid(row=row, column=0, sticky="w", pady=5)
            ttk.Entry(grid, textvariable=self.vars[key], width=34).grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=5)
        grid.columnconfigure(1, weight=1)
        buttons = ttk.Frame(root)
        buttons.pack(fill="x", pady=(18, 10))
        self.connect_button = ttk.Button(buttons, text="Connect", command=self.connect)
        self.connect_button.pack(side="left")
        self.disconnect_button = ttk.Button(buttons, text="Disconnect", command=self.disconnect, state="disabled")
        self.disconnect_button.pack(side="left", padx=8)
        ttk.Button(buttons, text="Open WebUI", command=self.open_webui).pack(side="right")
        ttk.Separator(root).pack(fill="x", pady=8)
        ttk.Label(root, textvariable=self.status, wraplength=460).pack(anchor="w")
        ttk.Label(root, text="Uses your Windows OpenSSH key / ssh-agent. No password or private key is stored.", foreground="#666666", wraplength=460).pack(anchor="w", pady=(10, 0))
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _values(self):
        host, username = self.vars["host"].get().strip(), self.vars["username"].get().strip()
        if not host or not username:
            raise ValueError("Enter both the VPS hostname and SSH username.")
        try:
            ports = [int(self.vars[k].get()) for k in ("ssh_port", "remote_port", "local_port")]
        except ValueError as exc:
            raise ValueError("Ports must be whole numbers.") from exc
        if any(p < 1 or p > 65535 for p in ports):
            raise ValueError("Ports must be between 1 and 65535.")
        return host, username, *ports

    def connect(self) -> None:
        if self.process and self.process.poll() is None:
            return
        if not self.ssh_path:
            messagebox.showerror("OpenSSH not found", "Install or enable the Windows OpenSSH Client, then restart this app.")
            return
        try:
            host, username, ssh_port, remote_port, local_port = self._values()
            save_config({key: var.get().strip() for key, var in self.vars.items()})
        except (ValueError, OSError) as exc:
            messagebox.showerror("Cannot connect", str(exc))
            return
        command = [
            self.ssh_path, "-N", "-T",
            "-L", f"127.0.0.1:{local_port}:127.0.0.1:{remote_port}",
            "-p", str(ssh_port),
            "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=3",
            "-o", "BatchMode=yes",
            f"{username}@{host}",
        ]
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            messagebox.showerror("SSH launch failed", str(exc))
            return
        self.status.set("Starting secure SSH tunnel…")
        self.connect_button.configure(state="disabled")
        self.after(1000, self._confirm_connection)

    def _confirm_connection(self) -> None:
        if not self.process or self.process.poll() is not None:
            self.status.set("SSH connection failed. Check hostname, username, SSH key, and VPS access.")
            self.connect_button.configure(state="normal")
            self.process = None
            return
        self.status.set("Connected. Encrypted SSH tunnel is active.")
        self.disconnect_button.configure(state="normal")
        self.open_webui()

    def open_webui(self) -> None:
        try:
            port = int(self.vars["local_port"].get())
        except ValueError:
            messagebox.showerror("Invalid port", "Enter a valid local port first.")
            return
        webbrowser.open(f"http://127.0.0.1:{port}")

    def disconnect(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None
        self.status.set("Disconnected")
        self.connect_button.configure(state="normal")
        self.disconnect_button.configure(state="disabled")

    def on_close(self) -> None:
        self.disconnect()
        self.destroy()

if __name__ == "__main__":
    Connector().mainloop()

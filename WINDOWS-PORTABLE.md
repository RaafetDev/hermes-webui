# Portable Windows client

This repository's supported remote-access model runs **Hermes Agent and Hermes WebUI together on the VPS**. The Windows executable is a desktop connector: it opens an encrypted SSH local-forward to the WebUI and launches the browser. It does not copy the Agent runtime or its memory to Windows.

## VPS prerequisite

Install and start Hermes WebUI on the same VPS as Hermes Agent, using the official [quick start](README.md#quick-start) and [remote access guide](docs/remote-access.md).

Keep the WebUI bound to 127.0.0.1 on the VPS (default port 8787). Do not expose port 8787 publicly. SSH access to the VPS must be enabled.

## Windows prerequisite

Windows OpenSSH Client must be installed and available as ssh.exe. Configure SSH public-key authentication using Windows OpenSSH / ssh-agent. The app uses BatchMode=yes and will not collect or store an SSH password. Verify in PowerShell that ssh user@your-vps authenticates without an interactive password prompt.

## Build

The GitHub Actions workflow **Build Windows Portable Client** builds a single-file GUI executable on windows-latest. Run it manually from the Actions tab or push a windows-client-v* tag. Download the Hermes-WebUI-Connector-Windows artifact from the completed run.

Local build on Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-windows-client.txt
pyinstaller --noconfirm --clean --onefile --windowed --name Hermes-WebUI-Connector windows_client.py
```

Output: dist\Hermes-WebUI-Connector.exe.

## Use

1. Run the executable.
2. Enter the VPS hostname/IP and SSH username.
3. Leave SSH port 22 and remote WebUI port 8787 unless your server uses different values. Choose an unused local port if 8787 is occupied.
4. Select **Connect**. The app starts the SSH tunnel and opens the remote UI.
5. Select **Disconnect** when finished.

Connection settings are saved under %APPDATA%\HermesWebUIConnector\config.json. No password, private key, or provider credential is saved.

## Scope

This is a portable SSH-tunnel launcher, not a standalone Hermes Agent bundle. It requires the VPS WebUI service to be installed and running alongside the Agent. It uses the Windows OpenSSH client supplied by Windows rather than bundling a second SSH implementation.
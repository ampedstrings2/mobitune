# OVERLAY X — Prototype 0.1

A local Windows telemetry agent with a phone-friendly live dashboard.

## What works in this prototype
- Live system RAM and CPU usage.
- NVIDIA GPU utilisation, temperature and VRAM via NVML or `nvidia-smi`.
- Physical gamepad polling through pygame/SDL when Windows exposes the controller.
- Live dashboard over WebSockets.
- Wi-Fi access from a phone on the same local network.
- USB access using Android Debug Bridge (ADB) reverse.

## Not implemented yet
- FPS and frame-time: explicitly shown as N/A until PresentMon is integrated and validated against games.
- Native Android APK: this first milestone uses a responsive browser dashboard.
- Full controller-specific button mapping: pygame button indices vary by controller; the initial visualiser shows raw button indices as well as a generic button legend.

## Requirements
- Windows 10/11.
- Python 3.12 recommended.
- NVIDIA driver installed for NVIDIA GPU telemetry.
- Android phone and laptop on the same Wi-Fi for Wi-Fi mode.
- For USB mode: install Android SDK Platform Tools, enable Developer options > USB debugging, connect the phone and authorise the computer.

## Run
1. Extract the ZIP.
2. Double-click `run.bat`.
3. Allow Python through Windows Firewall on Private networks if prompted.
4. On the phone, open the Wi-Fi URL printed in the terminal, e.g. `http://192.168.x.x:8765`.

## USB mode
1. Keep the agent running on the laptop.
2. Connect the phone by USB and accept the debugging authorisation prompt.
3. Run `usb_connect.bat`.
4. Open `http://127.0.0.1:8765` in the phone browser.

## Notes
- Keep both devices on a trusted network. This prototype has no authentication or encryption and should not be exposed to the public internet.
- Windows Firewall may need an inbound rule for TCP port 8765 on Private networks.
- If GPU telemetry is unavailable, run `nvidia-smi` in Command Prompt to check the NVIDIA driver tooling.
- The prototype polls telemetry once per second.
- The gamepad backend uses pygame/SDL joystick access. Some controllers or vendor software may expose inputs differently; test with the controller connected directly to Windows.
- FPS needs a separate PresentMon integration. We are not fabricating FPS values when a source is unavailable.

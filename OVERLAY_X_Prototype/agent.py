import asyncio
import json
import socket
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

BASE = Path(__file__).resolve().parent
app = FastAPI(title="OVERLAY X")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

clients = set()
latest = {
    "timestamp": None,
    "cpu_percent": 0,
    "ram_used_gb": 0,
    "ram_total_gb": 0,
    "ram_percent": 0,
    "gpu_name": "Not detected",
    "gpu_percent": None,
    "gpu_temp_c": None,
    "vram_used_mb": None,
    "vram_total_mb": None,
    "fps": None,
    "frame_time_ms": None,
    "controller": {"connected": False, "name": None, "buttons": [], "axes": [], "hats": []},
    "status": {"gpu": "Waiting for NVIDIA telemetry", "fps": "Not integrated yet", "controller": "Waiting for controller"}
}

def get_nvidia_stats():
    # Prefer NVML; fall back to nvidia-smi so no Python binding is mandatory.
    try:
        import pynvml
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        name = pynvml.nvmlDeviceGetName(handle)
        if isinstance(name, bytes):
            name = name.decode(errors="replace")
        util = pynvml.nvmlDeviceGetUtilizationRates(handle).gpu
        temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
        mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
        return {
            "gpu_name": name,
            "gpu_percent": int(util),
            "gpu_temp_c": int(temp),
            "vram_used_mb": round(mem.used / 1024**2),
            "vram_total_mb": round(mem.total / 1024**2),
            "status": "NVML"
        }
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=2, check=True
        )
        row = result.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in row.split(",")]
        return {
            "gpu_name": parts[0],
            "gpu_percent": int(parts[1]),
            "gpu_temp_c": int(parts[2]),
            "vram_used_mb": int(parts[3]),
            "vram_total_mb": int(parts[4]),
            "status": "nvidia-smi"
        }
    except Exception:
        return {"gpu_name": "NVIDIA GPU not detected", "gpu_percent": None,
                "gpu_temp_c": None, "vram_used_mb": None, "vram_total_mb": None,
                "status": "Unavailable (check NVIDIA driver)"}

def get_controller():
    try:
        import pygame
        if not pygame.get_init():
            pygame.init()
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        pygame.event.pump()
        count = pygame.joystick.get_count()
        if count < 1:
            return {"connected": False, "name": None, "buttons": [], "axes": [], "hats": []}, "No controller detected"
        joy = pygame.joystick.Joystick(0)
        if not joy.get_init():
            joy.init()
        buttons = [i for i in range(joy.get_numbuttons()) if joy.get_button(i)]
        axes = [round(joy.get_axis(i), 3) for i in range(joy.get_numaxes())]
        hats = [list(joy.get_hat(i)) for i in range(joy.get_numhats())]
        return {"connected": True, "name": joy.get_name(), "buttons": buttons, "axes": axes, "hats": hats}, "Connected"
    except Exception as exc:
        return {"connected": False, "name": None, "buttons": [], "axes": [], "hats": []}, f"Gamepad backend unavailable: {type(exc).__name__}"

async def telemetry_loop():
    psutil.cpu_percent(interval=None)
    while True:
        vm = psutil.virtual_memory()
        gpu = await asyncio.to_thread(get_nvidia_stats)
        controller, controller_status = await asyncio.to_thread(get_controller)
        latest.update({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_used_gb": round((vm.total - vm.available) / 1024**3, 2),
            "ram_total_gb": round(vm.total / 1024**3, 2),
            "ram_percent": vm.percent,
            "gpu_name": gpu["gpu_name"],
            "gpu_percent": gpu["gpu_percent"],
            "gpu_temp_c": gpu["gpu_temp_c"],
            "vram_used_mb": gpu["vram_used_mb"],
            "vram_total_mb": gpu["vram_total_mb"],
            "controller": controller,
            "status": {"gpu": gpu["status"], "fps": "Not integrated yet", "controller": controller_status}
        })
        payload = json.dumps(latest)
        dead = []
        for ws in list(clients):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.discard(ws)
        await asyncio.sleep(1)

@app.on_event("startup")
async def startup():
    app.state.telemetry_task = asyncio.create_task(telemetry_loop())

@app.on_event("shutdown")
async def shutdown():
    app.state.telemetry_task.cancel()

@app.get("/")
async def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/status")
async def status():
    return latest

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        await ws.send_text(json.dumps(latest))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)
    except Exception:
        clients.discard(ws)

def get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

if __name__ == "__main__":
    ip = get_lan_ip()
    print("\n OVERLAY X // PROTOTYPE 0.1")
    print(f" Laptop: http://127.0.0.1:8765")
    print(f" Phone (same Wi-Fi): http://{ip}:8765")
    print(" USB: after ADB setup, run usb_connect.bat and open http://127.0.0.1:8765 on Android.")
    print(" Keep this window open. Press CTRL+C to stop.\n")
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="warning")

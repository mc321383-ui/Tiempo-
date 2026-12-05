"""Collection and formatting of local computer diagnostics.

The module is intentionally read-only. It does not change system settings,
terminate processes, delete files, or transmit diagnostic data.
"""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import psutil  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - exercised on installations without psutil
    psutil = None  # type: ignore[assignment]


def format_bytes(value: int | float | None) -> str:
    """Return a human-readable byte count, or 'No disponible'."""
    if value is None:
        return "No disponible"
    amount = float(value)
    units = ("B", "KB", "MB", "GB", "TB", "PB")
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.1f} {unit}" if unit != "B" else f"{int(amount)} B"
        amount /= 1024
    return f"{amount:.1f} PB"


def _safe_call(function, default=None):
    try:
        return function()
    except (OSError, RuntimeError, PermissionError):
        return default


def collect_diagnostics() -> dict[str, Any]:
    """Collect a point-in-time, local snapshot of basic system metrics."""
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    data: dict[str, Any] = {
        "app_version": "2.0.0",
        "generated_at": now,
        "privacy": "No se incluyen nombre de usuario, nombre del equipo, direcciones IP, números de serie ni lista de procesos.",
        "system": {
            "operating_system": platform.system() or "No disponible",
            "release": platform.release() or "No disponible",
            "version": platform.version() or "No disponible",
            "architecture": platform.machine() or "No disponible",
            "python": platform.python_version(),
        },
        "cpu": None,
        "memory": None,
        "disks": [],
        "battery": None,
        "limitations": [
            "La temperatura del procesador y el estado SMART de los discos no se consultan porque su disponibilidad depende del fabricante y del sistema.",
            "Las métricas son una captura puntual; no representan un historial ni certifican que el hardware esté libre de fallos.",
        ],
    }

    if psutil is None:
        data["collection_error"] = "Falta psutil. Reinstala PC Checkup o ejecuta su instalador de nuevo para reparar la aplicación."
        return data

    cpu_percent = _safe_call(lambda: psutil.cpu_percent(interval=0.35))
    cpu_count_logical = _safe_call(lambda: psutil.cpu_count(logical=True))
    cpu_count_physical = _safe_call(lambda: psutil.cpu_count(logical=False))
    cpu_freq = _safe_call(lambda: psutil.cpu_freq())
    data["cpu"] = {
        "percent": round(float(cpu_percent), 1) if cpu_percent is not None else None,
        "logical_cores": cpu_count_logical,
        "physical_cores": cpu_count_physical,
        "frequency_mhz": round(cpu_freq.current, 0) if cpu_freq and cpu_freq.current else None,
    }

    virtual_memory = _safe_call(lambda: psutil.virtual_memory())
    if virtual_memory is not None:
        data["memory"] = {
            "total": int(virtual_memory.total),
            "available": int(virtual_memory.available),
            "used": int(virtual_memory.used),
            "percent": round(float(virtual_memory.percent), 1),
        }

    seen_mounts: set[str] = set()
    partitions = _safe_call(lambda: psutil.disk_partitions(all=False), []) or []
    for partition in partitions:
        mountpoint = str(partition.mountpoint)
        if mountpoint in seen_mounts:
            continue
        seen_mounts.add(mountpoint)
        usage = _safe_call(lambda p=mountpoint: psutil.disk_usage(p))
        if usage is None:
            continue
        data["disks"].append({
            "device": str(partition.device),
            "mountpoint": mountpoint,
            "filesystem": str(partition.fstype or "No disponible"),
            "total": int(usage.total),
            "used": int(usage.used),
            "free": int(usage.free),
            "percent": round(float(usage.percent), 1),
        })

    battery_obj = _safe_call(lambda: psutil.sensors_battery())
    if battery_obj is not None:
        data["battery"] = {
            "percent": round(float(battery_obj.percent), 1) if battery_obj.percent is not None else None,
            "plugged": bool(battery_obj.power_plugged) if battery_obj.power_plugged is not None else None,
            "seconds_remaining": int(battery_obj.secsleft)
            if battery_obj.secsleft not in (None, getattr(psutil, "POWER_TIME_UNKNOWN", -1), getattr(psutil, "POWER_TIME_UNLIMITED", -2))
            else None,
        }

    return data



def collect_live_metrics(cpu_interval: float = 0.8) -> dict[str, Any]:
    """Collect frequently refreshed metrics for the live dashboard.

    This function is read-only. It samples CPU usage, RAM, mounted disks and
    battery status. The CPU interval is intentionally short so the UI can
    refresh without blocking its event loop (call it from a worker thread).
    """
    if psutil is None:
        raise RuntimeError("Falta psutil. Reinstala PC Checkup o ejecuta su instalador de nuevo para reparar la aplicación.")

    cpu_value = _safe_call(lambda: psutil.cpu_percent(interval=max(0.1, float(cpu_interval))))
    vm = _safe_call(lambda: psutil.virtual_memory())
    memory = None
    if vm is not None:
        memory = {
            "total": int(vm.total),
            "available": int(vm.available),
            "used": int(vm.used),
            "percent": round(float(vm.percent), 1),
        }

    disks: list[dict[str, Any]] = []
    seen: set[str] = set()
    partitions = _safe_call(lambda: psutil.disk_partitions(all=False), []) or []
    for partition in partitions:
        mount = str(partition.mountpoint)
        if mount in seen:
            continue
        seen.add(mount)
        usage = _safe_call(lambda path=mount: psutil.disk_usage(path))
        if usage is None:
            continue
        disks.append({
            "device": str(partition.device),
            "mountpoint": mount,
            "filesystem": str(partition.fstype or "No disponible"),
            "total": int(usage.total),
            "used": int(usage.used),
            "free": int(usage.free),
            "percent": round(float(usage.percent), 1),
        })

    battery_obj = _safe_call(lambda: psutil.sensors_battery())
    battery = None
    if battery_obj is not None:
        battery = {
            "percent": round(float(battery_obj.percent), 1) if battery_obj.percent is not None else None,
            "plugged": bool(battery_obj.power_plugged) if battery_obj.power_plugged is not None else None,
            "seconds_remaining": int(battery_obj.secsleft)
            if battery_obj.secsleft not in (None, getattr(psutil, "POWER_TIME_UNKNOWN", -1), getattr(psutil, "POWER_TIME_UNLIMITED", -2))
            else None,
        }

    return {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "cpu": {"percent": round(float(cpu_value), 1) if cpu_value is not None else None},
        "memory": memory,
        "disks": disks,
        "battery": battery,
    }

def format_text_report(data: dict[str, Any]) -> str:
    """Render a readable Spanish report suitable for sharing or saving."""
    system = data.get("system") or {}
    cpu = data.get("cpu") or {}
    memory = data.get("memory") or {}
    battery = data.get("battery")
    lines = [
        "PC CHECKUP — INFORME DE DIAGNÓSTICO",
        "=" * 44,
        f"Fecha: {data.get('generated_at', 'No disponible')}",
        "",
        "SISTEMA",
        f"Sistema operativo: {system.get('operating_system', 'No disponible')} {system.get('release', '')}".strip(),
        f"Arquitectura: {system.get('architecture', 'No disponible')}",
        f"Versión de Python: {system.get('python', 'No disponible')}",
        "",
        "PROCESADOR",
        f"Uso medido: {cpu.get('percent', 'No disponible')}%" if cpu.get("percent") is not None else "Uso medido: No disponible",
        f"Núcleos: {cpu.get('physical_cores', 'No disponible')} físicos / {cpu.get('logical_cores', 'No disponible')} lógicos",
        f"Frecuencia actual: {cpu.get('frequency_mhz', 'No disponible')} MHz" if cpu.get("frequency_mhz") is not None else "Frecuencia actual: No disponible",
        "",
        "MEMORIA RAM",
        f"Total: {format_bytes(memory.get('total'))}",
        f"En uso: {format_bytes(memory.get('used'))}",
        f"Disponible: {format_bytes(memory.get('available'))}",
        f"Uso: {memory.get('percent', 'No disponible')}%",
        "",
        "ALMACENAMIENTO",
    ]
    disks = data.get("disks") or []
    if disks:
        for disk in disks:
            lines.extend([
                f"Unidad: {disk.get('mountpoint', 'No disponible')} ({disk.get('filesystem', 'No disponible')})",
                f"  Usado: {format_bytes(disk.get('used'))} / {format_bytes(disk.get('total'))} ({disk.get('percent', 'No disponible')} %)",
                f"  Libre: {format_bytes(disk.get('free'))}",
            ])
    else:
        lines.append("No se pudieron consultar unidades.")

    lines.extend(["", "BATERÍA"])
    if battery is None:
        lines.append("No se detectó batería o el equipo no informa este dato.")
    else:
        lines.append(f"Carga: {battery.get('percent', 'No disponible')} %")
        plugged = battery.get("plugged")
        lines.append(f"Conectada a corriente: {'Sí' if plugged is True else 'No' if plugged is False else 'No disponible'}")
        if battery.get("seconds_remaining") is not None:
            minutes = battery["seconds_remaining"] // 60
            lines.append(f"Autonomía estimada: {minutes // 60} h {minutes % 60} min")

    lines.extend([
        "",
        "PRIVACIDAD Y LIMITACIONES",
        data.get("privacy", "No disponible"),
    ])
    for note in data.get("limitations", []):
        lines.append(f"- {note}")
    if data.get("collection_error"):
        lines.extend(["", f"Aviso: {data['collection_error']}"])
    lines.extend(["", "Este informe es orientativo y no sustituye un diagnóstico técnico profesional."])
    return "\n".join(lines)


def save_json_report(data: dict[str, Any], destination: str | Path) -> None:
    path = Path(destination)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

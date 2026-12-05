"""Entry point for PC Checkup, with persistent startup diagnostics."""
from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from pathlib import Path

_INSTANCE_MUTEX_HANDLE = None


def _acquire_single_instance() -> bool:
    """Prevent a second PC Checkup GUI process from creating duplicate windows."""
    global _INSTANCE_MUTEX_HANDLE
    if os.name != "nt":
        return True
    try:
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        handle = kernel32.CreateMutexW(None, 1, "Local\\PCCheckup_SingleInstance")
        if not handle:
            return True  # Do not block startup if Windows cannot create the mutex.
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(ctypes.c_void_p(handle))
            return False
        _INSTANCE_MUTEX_HANDLE = handle  # Keep the handle alive for the process lifetime.
        return True
    except Exception:
        return True

from pc_diagnostics.core import collect_diagnostics, format_text_report


def _log_directory() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        return Path(base) / "PC Checkup" / "logs"
    return Path.home() / ".pc-checkup" / "logs"


def _write_app_log(message: str) -> None:
    """Append a timestamped lifecycle message without exposing personal data."""
    try:
        folder = _log_directory()
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / "application.log"
        from datetime import datetime
        with destination.open("a", encoding="utf-8") as handle:
            handle.write(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}\n")
    except OSError:
        pass


def _write_crash_log(exc: BaseException) -> Path | None:
    try:
        folder = _log_directory()
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / "startup-error.log"
        with destination.open("a", encoding="utf-8") as handle:
            handle.write("\n" + "=" * 72 + "\n")
            handle.write(traceback.format_exc())
        return destination
    except OSError:
        return None


def _show_startup_error(exc: BaseException, log_path: Path | None) -> None:
    detail = f"{type(exc).__name__}: {exc}"
    if log_path:
        detail += f"\n\nSe guardó el registro del error en:\n{log_path}"
    try:
        import tkinter as tk
        from tkinter import messagebox

        dialog_root = tk.Tk()
        dialog_root.withdraw()
        messagebox.showerror(
            "PC Checkup no pudo iniciar",
            "La aplicación encontró un problema y no se cerró silenciosamente.\n\n"
            + detail
            + "\n\nComparte una captura de este mensaje o el archivo de registro para corregirlo.",
            parent=dialog_root,
        )
        dialog_root.destroy()
    except Exception:
        # A pythonw.exe process has no console streams; the crash log remains available.
        if sys.stderr is not None:
            print("\nPC CHECKUP - ERROR DE INICIO\n" + detail, file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="PC Checkup: monitor local, de solo lectura y en tiempo real.")
    parser.add_argument("--report", metavar="ARCHIVO", help="Guarda un informe de texto en la ruta indicada.")
    parser.add_argument("--json", metavar="ARCHIVO", help="Guarda los datos del diagnóstico en formato JSON.")
    parser.add_argument("--cli", action="store_true", help="Muestra el informe en la terminal, sin abrir la interfaz gráfica.")
    args = parser.parse_args()

    if args.report or args.json or args.cli:
        data = collect_diagnostics()
        if args.report:
            Path(args.report).write_text(format_text_report(data), encoding="utf-8")
            print(f"Informe guardado: {args.report}")
        if args.json:
            Path(args.json).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"JSON guardado: {args.json}")
        if args.cli:
            print(format_text_report(data))
        return 0

    if not _acquire_single_instance():
        _write_app_log("Se omitió una segunda instancia; la aplicación ya está abierta.")
        return 0
    _write_app_log("Inicio solicitado: interfaz grafica")
    from pc_diagnostics.gui import launch
    launch()
    _write_app_log("Interfaz grafica finalizada normalmente")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:
        _write_app_log(f"ERROR FATAL: {type(exc).__name__}: {exc}")
        log_path = _write_crash_log(exc)
        _show_startup_error(exc, log_path)
        raise SystemExit(1)

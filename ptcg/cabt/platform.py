from __future__ import annotations

import ctypes
import platform
import sys
from pathlib import Path


class CabtNativeLibError(RuntimeError):
    """Raised when CABT's native battle engine cannot load on this host."""


def _cabt_native_lib_path() -> Path:
    import kaggle_environments

    pkg_root = Path(kaggle_environments.__file__).resolve().parent
    return pkg_root / "envs" / "cabt" / "cg" / "libcg.so"


def inspect_cabt_native_lib() -> dict:
    lib_path = _cabt_native_lib_path()
    dylib_dir = lib_path.parent
    dylib_candidates = list(dylib_dir.glob("*.dylib"))

    info: dict = {
        "sys_platform": sys.platform,
        "machine": platform.machine(),
        "lib_path": str(lib_path),
        "lib_exists": lib_path.exists(),
        "dylib_candidates": [str(p) for p in dylib_candidates],
    }

    if not lib_path.exists():
        info["loadable"] = False
        info["reason"] = "missing"
        return info

    header = lib_path.read_bytes()[:20]
    is_elf = header[:4] == b"\x7fELF"
    is_macho = header[:4] in (
        b"\xfe\xed\xfa\xce",
        b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf",
        b"\xcf\xfa\xed\xfe",
    )
    info.update(
        {
            "magic_hex": header[:4].hex(),
            "is_elf": is_elf,
            "is_macho": is_macho,
            "elf_class": header[4] if is_elf else None,
            "size_bytes": lib_path.stat().st_size,
        }
    )

    if sys.platform == "darwin" and is_elf and not dylib_candidates:
        info["loadable"] = False
        info["reason"] = "linux_elf_on_darwin"
        return info

    try:
        ctypes.cdll.LoadLibrary(str(lib_path))
        info["loadable"] = True
        info["reason"] = "ok"
    except OSError as exc:
        info["loadable"] = False
        info["reason"] = "dlopen_failed"
        info["load_error"] = str(exc)

    return info


def ensure_cabt_native_lib() -> None:
    info = inspect_cabt_native_lib()

    if info.get("loadable"):
        return

    reason = info.get("reason")
    if reason == "linux_elf_on_darwin":
        raise CabtNativeLibError(
            "CABT's native engine (libcg.so) is a Linux x86-64 library and cannot run "
            "natively on macOS. kaggle-environments does not ship a macOS .dylib.\n\n"
            "Run the simulation in Linux instead, for example:\n"
            "  ./scripts/run_battle_docker.sh"
        )

    if reason == "dlopen_failed":
        raise CabtNativeLibError(
            "CABT native library failed to load:\n"
            f"  {info['lib_path']}\n"
            f"  {info.get('load_error', 'unknown error')}"
        )

    raise CabtNativeLibError(
        "CABT native library is unavailable on this host.\n"
        f"  path: {info['lib_path']}\n"
        f"  reason: {reason}"
    )

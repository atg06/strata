"""OZ-010: analizör hattı. Her analizör `run(ctx) -> dict` sağlar."""
from __future__ import annotations

from . import complexity, core, defects, health, knowledge, modules, story, timeline
from .context import Context

PIPELINE = [core, modules, timeline, knowledge, defects, complexity, health, story]


def run_pipeline(ctx: Context, pipeline=None) -> dict:
    """Analizörleri sırayla çalıştırır; sonuçlar ctx.data'ya birleşir.

    Bir analizör hata verirse rapor çökmez: uyarı data["warnings"]'e eklenir.
    """
    ctx.data.setdefault("warnings", [])
    for mod in (PIPELINE if pipeline is None else pipeline):
        name = getattr(mod, "__name__", str(mod)).rsplit(".", 1)[-1]
        try:
            out = mod.run(ctx) or {}
            if not isinstance(out, dict):
                raise TypeError("run() must return a dict")
            ctx.data.update(out)
        except Exception as e:  # noqa: BLE001 - tasarım gereği geniş yakalama
            ctx.data["warnings"].append(f"{name}: {type(e).__name__}: {e}")
    return ctx.data

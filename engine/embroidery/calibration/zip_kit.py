"""Empacota o kit num ZIP em memoria: arquivos de maquina + previews + manifest + ficha."""
from __future__ import annotations

import base64
import io
import json
import zipfile

_SAFE = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."


def _slug(s: str) -> str:
    return "".join(c if c in _SAFE else "-" for c in s)


def montar_zip(kit: dict) -> bytes:
    manifest = kit["manifest"]
    buf = io.BytesIO()
    # zipfile e deterministico se fixarmos date_time
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        raiz = f"{manifest['calibration_version']}-{_slug(manifest['fabric'])}-{manifest['format']}"

        def _w(nome: str, data: bytes):
            zi = zipfile.ZipInfo(f"{raiz}/{nome}")
            zi.date_time = (1980, 1, 1, 0, 0, 0)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)

        _w("manifest.json", json.dumps(manifest, indent=2, sort_keys=True, default=str).encode())
        _w("ficha.html", kit["ficha_html"].encode("utf-8"))

        for s in kit["samples"]:
            grp = _slug(s["group"])
            base = f"{grp}/{s['test_id']}"
            if s.get("file_bytes_base64"):
                _w(f"{base}/{_slug(s['filename'])}", base64.b64decode(s["file_bytes_base64"]))
            if s.get("final_preview_png_base64"):
                _w(f"{base}/preview.png", base64.b64decode(s["final_preview_png_base64"]))
            if s.get("tech_preview_global_png_base64"):
                _w(f"{base}/preview-tecnico.png",
                   base64.b64decode(s["tech_preview_global_png_base64"]))

    return buf.getvalue()

"""Klien OnlyOffice Document Server (DS) utk mode hybrid (docs/rencana-office-hybrid.md, Fase 3). Tanpa dependensi luar.

Env (per tenant):
  CMS_OFFICE_URL         alamat DS yang dibuka BROWSER (mis. https://office.sdrive.fyi) — memuat /web-apps/apps/api/documents/api.js
  CMS_OFFICE_INTERNAL    alamat DS dari sisi APP (Command Service, unduh hasil); bawaan = CMS_OFFICE_URL
  CMS_OFFICE_APP_URL     alamat APP dari sisi DS (jaringan internal; DS mengunduh fragmen & memanggil callback ke sini)
  CMS_OFFICE_JWT_SECRET  rahasia JWT bersama DS (DS: JWT_ENABLED=true, JWT_SECRET sama). WAJIB; tanpa ini fitur tak aktif
  CMS_OFFICE_MAX         batas editor Office bersamaan UNTUK TENANT INI (bawaan 20 = batas Community Edition utk SELURUH DS;
                         bila satu DS dipakai beberapa tenant, bagi: mis. 4 per tenant utk 5 tenant)
  CMS_OFFICE_KEY_PREFIX  awalan unik per tenant utk document.key DS. WAJIB bila satu DS dipakai banyak tenant: id check-out mulai dari 1
                         di tiap tenant, tanpa awalan `co1-s0` milik dua tenant dianggap SATU dokumen oleh DS (isi tertukar)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import time
import urllib.request
from urllib.parse import urlparse

SEEN_TTL = 300            # detik: check-out dianggap "sedang dibuka di editor" bila heartbeat/callback sejak itu
FILE_TTL = 900            # umur token unduh fragmen
MAX_DOWNLOAD = 100 * 1024 * 1024


def cfg() -> dict:
    e = os.environ
    url = (e.get("CMS_OFFICE_URL") or "").rstrip("/")
    return {"url": url, "internal": (e.get("CMS_OFFICE_INTERNAL") or url).rstrip("/"),
            "app_url": (e.get("CMS_OFFICE_APP_URL") or "").rstrip("/"), "secret": e.get("CMS_OFFICE_JWT_SECRET") or "",
            "max": int(e.get("CMS_OFFICE_MAX") or 20),
            "key_prefix": re.sub(r"[^0-9A-Za-z._=]", "", e.get("CMS_OFFICE_KEY_PREFIX") or "")[:40]}


def ready() -> bool:
    c = cfg()
    return bool(c["url"] and c["secret"] and c["app_url"])


_HEALTH = {"t": 0.0, "ok": False, "url": ""}


def healthy(ttl: float = 20.0, timeout: float = 3.0) -> bool:
    """DS benar-benar menjawab (GET <internal>/healthcheck == 'true')? Di-cache `ttl` detik supaya tiap muat halaman tak memukul DS.
    Dipakai UI: tombol Office disembunyikan & office-config menjawab 503 ramah bila DS mati/terputus."""
    c = cfg()
    now = time.time()
    if _HEALTH["url"] == c["internal"] and now - _HEALTH["t"] < ttl:
        return _HEALTH["ok"]
    try:
        with urllib.request.urlopen(c["internal"] + "/healthcheck", timeout=timeout) as r:      # noqa: S310
            ok = r.read(20).decode().strip().lower() == "true"
    except Exception:                                                                   # noqa: BLE001
        ok = False
    _HEALTH.update(t=now, ok=ok, url=c["internal"])
    return ok


# ------------------------------------------------------------------ JWT HS256
def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jwt_encode(payload: dict, secret: str) -> str:
    h = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    p = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{sig}"


def jwt_decode(token: str, secret: str) -> dict:
    """Verifikasi tanda tangan HS256 + exp. ValueError bila tak sah."""
    try:
        h, p, sig = token.split(".")
        hdr = json.loads(_unb64(h))
    except Exception:                                    # noqa: BLE001
        raise ValueError("token tak berbentuk JWT")
    if hdr.get("alg") != "HS256" or not secret:
        raise ValueError("algoritma JWT tak didukung")
    want = _b64(hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(want, sig):
        raise ValueError("tanda tangan JWT salah")
    data = json.loads(_unb64(p))
    if "exp" in data and float(data["exp"]) < time.time():
        raise ValueError("token kedaluwarsa")
    return data


def link_token(co_id: int, purpose: str, ttl: int = FILE_TTL, secret: str | None = None) -> str:
    """Token utk URL yang dipanggil DS (unduh fragmen / callback): terikat check-out & tujuan, berumur pendek."""
    return jwt_encode({"co": co_id, "p": purpose, "exp": time.time() + ttl}, secret or cfg()["secret"])


def check_link_token(token: str, co_id: int, purpose: str, secret: str | None = None) -> None:
    d = jwt_decode(token or "", secret or cfg()["secret"])
    if d.get("co") != co_id or d.get("p") != purpose:
        raise ValueError("token bukan utk check-out/tujuan ini")


def ds_payload(body: dict, auth_header: str, secret: str) -> dict:
    """Callback DS: JWT ada di header Authorization (Bearer, payload dibungkus {"payload":...}) atau di field `token` body.
    Kembalikan payload TERVERIFIKASI (bukan isi body mentah). ValueError bila tak sah/tak ada."""
    tok = ""
    if auth_header and auth_header.lower().startswith("bearer "):
        tok = auth_header[7:].strip()
    elif body.get("token"):
        tok = body["token"]
    if not tok:
        raise ValueError("callback tanpa JWT")
    d = jwt_decode(tok, secret)
    return d.get("payload") if isinstance(d.get("payload"), dict) else d


# ------------------------------------------------------------------ konfigurasi editor
def key_stem(co_id: int) -> str:
    """Bagian tetap document.key utk check-out ini (tanpa nomor sesi): `<awalan-tenant>-co<id>-s`."""
    pre = cfg()["key_prefix"]
    return (f"{pre}-" if pre else "") + f"co{int(co_id)}-s"


def doc_key(co: dict) -> str:
    """Kunci dokumen DS: unik per TENANT + check-out + sesi (sesi bertambah tiap sesi ditutup, lihat BlockStore.co_close_session).
    Karakter diizinkan DS: 0-9 a-z A-Z . = _ -  (maks 128)."""
    return re.sub(r"[^0-9A-Za-z._=-]", "", f"{key_stem(co['id'])}{co.get('rev', 0)}")[:120]


def editor_config(co: dict, user: dict, file_url: str, cb_url: str, lang: str = "id") -> dict:
    """Konfigurasi DocsAPI.DocEditor (ditandatangani JWT). Format lanjutan dimatikan: tanpa track-changes/komentar Word
    (komentar tetap di CMS), tanpa chat; Simpan = forcesave."""
    c = cfg()
    conf = {
        "documentType": "word",
        "document": {"fileType": "docx", "key": doc_key(co), "title": (co.get("title") or "bagian")[:80] + ".docx", "url": file_url,
                     "permissions": {"edit": True, "review": False, "comment": False, "chat": False, "download": True,
                                     "print": True, "copy": True}},
        "editorConfig": {"mode": "edit", "lang": lang, "callbackUrl": cb_url,
                         "user": {"id": str(user["id"]), "name": user.get("username", "")},
                         "customization": {"autosave": True, "forcesave": True, "comments": False, "chat": False, "help": False,
                                           "compactHeader": True, "toolbarNoTabs": False, "hideRightMenu": True,
                                           "plugins": False}},
        "height": "100%", "width": "100%", "type": "desktop",
    }
    conf["token"] = jwt_encode(conf, c["secret"])
    return conf


# ------------------------------------------------------------------ panggilan ke DS
def internalize(url: str) -> str:
    """URL hasil dari DS (callback `url`) -> alamat internal DS. Hanya path+query yang dipakai (cegah SSRF ke host lain)."""
    u = urlparse(url)
    base = cfg()["internal"]
    if not base:
        raise ValueError("CMS_OFFICE_INTERNAL/URL belum diset")
    return base + u.path + (("?" + u.query) if u.query else "")


def download(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(internalize(url))
    if cfg()["secret"]:
        req.add_header("Authorization", "Bearer " + jwt_encode({"url": url}, cfg()["secret"]))
    with urllib.request.urlopen(req, timeout=timeout) as r:                     # noqa: S310  (host dikunci ke DS internal)
        data = r.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("hasil dari Office terlalu besar")
    return data


def command(body: dict, timeout: int = 15) -> dict:
    """Command Service DS (forcesave, drop, info). Return JSON jawaban DS ({"error":0,...})."""
    c = cfg()
    body = dict(body)
    payload = json.dumps(dict(body, token=jwt_encode(body, c["secret"]))).encode()
    req = urllib.request.Request(c["internal"] + "/command", data=payload, method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + jwt_encode(body, c["secret"])})
    with urllib.request.urlopen(req, timeout=timeout) as r:                     # noqa: S310
        return json.loads(r.read().decode() or "{}")


def forcesave(co: dict) -> dict:
    return command({"c": "forcesave", "key": doc_key(co), "userdata": f"co{co['id']}"})


def drop_session(co: dict) -> dict:
    """Keluarkan semua penyunting dari sesi DS (setelah selesai/ambil alih) — best effort."""
    return command({"c": "drop", "key": doc_key(co)})

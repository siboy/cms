"""Integrasi OnlyOffice Document Server utk check-out bagian (docs/rencana-office-hybrid.md, Fase 3).

Alur: UI buka /office/<id> -> GET office-config (JWT + kuota) -> DS mengunduh fragmen dari /api/office/file/<id>?t= ->
penyunting bekerja (co-editing bawaan DS) -> DS memanggil /api/office/callback/<id>?t= (status 1 sedang edit, 6 forcesave,
2 sesi ditutup, 4 tutup tanpa perubahan) -> hasil digabung ke blok lewat utils/office_merge (atomik, bisa diurungkan).
Rute file & callback TANPA sesi login: dijaga token tertanda tangan terikat check-out (+ JWT DS pada callback)."""
from __future__ import annotations

import os
import tempfile
import time

from flask import Blueprint, abort, current_app, g, jsonify, request, send_file

from cmsapp import auth
from cmsapp.api import _co_manage, _co_or_404, _co_public, S, body, emit, jn
from utils import modules as mods
from utils.blockstore import CheckoutError, ConflictError, LockedError
from utils import office_ds as ods
from utils import office_merge as om

bp = Blueprint("office", __name__, url_prefix="/api")


@bp.errorhandler(KeyError)
def _nf(e):
    return jsonify(error=str(e).strip("'\"")), 404


@bp.errorhandler(ValueError)
def _bad(e):
    return jsonify(error=str(e)), 400


@bp.errorhandler(LockedError)
def _locked(e):
    return jsonify(error=str(e), code="checkout" if isinstance(e, CheckoutError) else "locked"), 423


@bp.errorhandler(403)
def _forbidden(e):
    return jsonify(error=getattr(e, "description", "dilarang")), 403


def office_dir() -> str:
    """Folder data Office (berkas cadangan gabung gagal): CMS_OFFICE_DIR, atau <DATA_DIR>/office (ikut backup volume /data tenant).
    Aman dipanggil tanpa konteks Flask (worker)."""
    base = os.environ.get("CMS_OFFICE_DIR")
    if not base:
        try:
            data = current_app.config.get("DATA_DIR")
        except RuntimeError:                                  # di luar konteks aplikasi (worker)
            from cmsapp.config import Config
            data = getattr(Config, "DATA_DIR", None)
        base = os.path.join(data or tempfile.gettempdir(), "office")
    os.makedirs(os.path.join(base, "rescue"), exist_ok=True)
    return base


def _not_ready():
    if not mods.office_on():
        return jsonify(error=mods.locked_message("office_edit"), code="module_locked", module="office_edit"), 403
    if not ods.ready():
        return jsonify(error="Document Server belum dikonfigurasi (CMS_OFFICE_URL / CMS_OFFICE_APP_URL / CMS_OFFICE_JWT_SECRET)",
                       code="office_unconfigured"), 503
    if not ods.healthy():
        return jsonify(error="Editor Office online sedang tidak tersedia (Document Server tidak menjawab). Coba lagi sebentar lagi, atau "
                             "gunakan jalur Unduh/Unggah di dialog \"Bagian di Office\".", code="office_down"), 503
    return None


def _editor_ok(co: dict) -> bool:
    """Pemilik, pengelola outline, atau yang berhak mengedit judul akar (PIC bagian ini) boleh membuka editor — co-editing bawaan DS."""
    return _co_manage(co) or auth.can_edit(co["doc_id"], co["root_id"])


# ------------------------------------------------------------------ konfigurasi editor (browser)
@bp.get("/checkouts/<int:co_id>/office-config")
@auth.require()
def office_config(co_id):
    bad = _not_ready()
    if bad:
        return bad
    co = _co_or_404(co_id)
    if co["status"] != "active":
        raise KeyError(f"check-out {co_id} tidak aktif")
    if not _editor_ok(co):
        abort(403, description="Anda tidak ditugaskan pada bagian ini")
    c = ods.cfg()
    people, _ids = S().co_open_people(exclude_id=0)
    mine = {x for x in (co.get("editors") or "").split(",") if x}
    if people >= c["max"] and str(g.user["id"]) not in mine:
        return jsonify(error=f"Kuota editor Office penuh ({c['max']} orang membuka editor bersamaan). Coba lagi sebentar lagi, "
                             f"atau gunakan jalur unduh-unggah.", code="office_quota"), 503
    S().co_seen(co_id, user=g.user["id"])
    cur = S().get_checkout(co_id)
    f_url = f"{c['app_url']}/api/office/file/{co_id}?t={ods.link_token(co_id, 'file')}"
    cb_url = f"{c['app_url']}/api/office/callback/{co_id}?t={ods.link_token(co_id, 'cb', ttl=86400)}"
    conf = ods.editor_config(cur, g.user, f_url, cb_url)
    return jsonify(docServer=c["url"], config=conf, title=co["title"], owner=co["created_by"], is_owner=co["created_by"] == g.user["username"], can_finish=_co_manage(co),
                   doc_id=co["doc_id"], last_error=cur.get("last_error"))


# ------------------------------------------------------------------ DS mengunduh fragmen
@bp.get("/office/file/<int:co_id>")
def office_file(co_id):
    if not ods.ready():
        abort(404)
    try:
        ods.check_link_token(request.args.get("t", ""), co_id, "file")
        h = request.headers.get("Authorization", "")
        if h.lower().startswith("bearer "):                                  # DS menyertakan JWT-nya; bila ada harus sah
            ods.jwt_decode(h[7:].strip(), ods.cfg()["secret"])
    except ValueError:
        abort(403)
    co = S().get_checkout(co_id)
    if co["status"] != "active":
        abort(404)
    tmp = os.path.join(tempfile.mkdtemp(prefix="co_dl_"), "bagian.docx")
    om.export_fragment(S(), co, tmp)
    resp = send_file(tmp, as_attachment=True, download_name="bagian.docx",
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ------------------------------------------------------------------ callback DS
def _delta_authors(cur: dict, chg: list | None):
    """Penyunting yang punya perubahan SEJAK gabungan terakhir = entri history.changes DS di luar `chg_seen`. DS mengirim daftar kumulatif sejak
    sesi dimulai (tiap entri: {created, user:{id,name}}). Return (nama berurutan, total entri). Tanpa riwayat -> (None, None)."""
    if not chg:
        return None, None
    seen = int(cur.get("chg_seen") or 0)
    new = chg[seen:] if len(chg) >= seen else chg           # daftar lebih pendek dari yang sudah dihitung = sesi baru
    names: list[str] = []
    for c in new:
        u = c.get("user") or {}
        n = str(u.get("name") or u.get("id") or "").strip()
        if n and n not in names:
            names.append(n)
    return names, len(chg)


def _merge_bytes(co: dict, data: bytes, keep: bool = True, chg: list | None = None) -> dict:
    """Gabungkan .docx hasil DS sebagai pemilik check-out. Gagal -> berkas disimpan sbg cadangan & galat dicatat di baris check-out."""
    wd = tempfile.mkdtemp(prefix="co_cb_")
    path = os.path.join(wd, "hasil.docx")
    with open(path, "wb") as f:
        f.write(data)
    # Callback DS bisa tiba hampir bersamaan (mis. forcesave lalu sesi ditutup): yang kedua membaca BASE yang sudah diganti
    # penggabungan pertama -> dulu gagal & hanya tersisa di berkas cadangan. Kini BASE disegarkan dan direncanakan ulang
    # (snapshot DS selalu lengkap, jadi selisihnya terhadap BASE baru tetap benar); menyerah setelah beberapa kali.
    last = None
    for attempt in range(5):
        try:
            cur = S().get_checkout(co["id"])
            if cur["status"] != "active":
                return {"sama": 0, "diubah": 0, "baru": 0, "dihapus": 0, "pin": 0, "peringatan": ["check-out sudah selesai"]}
            plan = om.plan_merge(S(), cur, path, os.path.join(wd, f"media{attempt}"))
            authors, total = _delta_authors(cur, chg)
            res = om.apply_merge(S(), cur, plan, cur["created_by"], keep=keep, expect_mrev=cur["mrev"],
                                 authors=authors, via="office", chg_total=total)
            last = None
            break
        except (om.MergeError, ConflictError) as e:                          # konflik BASE/mrev/versi blok (dua gabungan menulis blok sama) -> coba lagi dgn BASE segar
            last = e
            time.sleep(0.2 * (attempt + 1))
        except Exception as e:                                               # noqa: BLE001
            last = e
            break
    if last is not None:
        e = last
        keep_path = os.path.join(office_dir(), "rescue", f"co{co['id']}-last.docx")
        with open(keep_path, "wb") as f:
            f.write(data)
        S().co_set_error(co["id"], f"gabung gagal: {e}"[:480] + " (berkas Office diselamatkan, bisa diunduh)")
        raise last
    rp = plan["report"]
    if res["upd"] or res["ins"] or res["del"]:
        uid = S().user_id_by_name(co["created_by"])
        g.user = {"id": uid or 0, "username": co["created_by"]}
        who = ", ".join(res.get("authors") or [co["created_by"]])
        label = (f'Office: bagian “{jn.snip(co["title"] or "", 50)}” disimpan oleh {who} — {rp["diubah"]} diubah, {rp["baru"]} baru, '
                 f'{rp["dihapus"]} dihapus')
        if uid:
            try:
                jn.record(S(), co["doc_id"], g.user, "office_merge", label, res)
            except Exception as e:                                           # noqa: BLE001
                current_app.logger.warning("journal office_merge: %s", e)
        emit(co["doc_id"], "checkout", force_global=True, id=co["root_id"], co=co["id"], log_action="doc.office_merge", log_summary=label)
    return rp


@bp.post("/office/callback/<int:co_id>")
def office_callback(co_id):
    if not ods.ready():
        return jsonify(error=1, message="office tak aktif"), 503
    try:
        ods.check_link_token(request.args.get("t", ""), co_id, "cb")
        p = ods.ds_payload(request.get_json(silent=True) or {}, request.headers.get("Authorization", ""), ods.cfg()["secret"])
    except ValueError as e:
        return jsonify(error=1, message=str(e)), 403
    try:
        co = S().get_checkout(co_id)
    except KeyError:
        return jsonify(error=0)
    status = int(p.get("status") or 0)
    try:                                                # metadata callback utk diagnosis (level info; tanpa url/token)
        h = p.get("history") or {}
        chg = h.get("changes") or []
        current_app.logger.info("[office-cb] co=%s status=%s users=%s actions=%s forcesavetype=%s lastsave=%s history_keys=%s n_changes=%s change_users=%s",
                                   co_id, status, p.get("users"), p.get("actions"), p.get("forcesavetype"), p.get("lastsave"), sorted(h.keys()),
                                   len(chg), sorted({(c.get("user") or {}).get("name", "?") for c in chg}))
    except Exception as e:                              # noqa: BLE001
        current_app.logger.warning("[office-cb] gagal membaca metadata: %r", e)
    if not str(p.get("key", "")).startswith(ods.key_stem(co_id)):                 # kunci bukan milik check-out ini
        return jsonify(error=1, message="key tak cocok"), 403
    if co["status"] != "active":
        current_app.logger.warning("office callback status %s utk check-out %s yang sudah %s — diabaikan", status, co_id, co["status"])
        return jsonify(error=0)
    if status == 1:                                                           # sedang diedit; `users` = id penyunting yang terhubung
        us = p.get("users")
        S().co_seen(co_id, users=us if isinstance(us, list) else None)
    elif status in (2, 6):                                                    # 2 = semua penyunting menutup; 6 = forcesave
        try:
            _merge_bytes(co, ods.download(p["url"]), keep=True, chg=(p.get("history") or {}).get("changes"))
        except Exception as e:                                               # noqa: BLE001
            current_app.logger.warning("office callback merge check-out %s: %r", co_id, e)
        if status == 2:
            S().co_close_session(co_id)
    elif status == 4:                                                         # ditutup tanpa perubahan
        S().co_close_session(co_id)
    elif status in (3, 7):                                                    # galat penyimpanan di DS
        S().co_set_error(co_id, f"Document Server gagal menyimpan (status {status}); lakukan Simpan lagi atau unduh bagiannya")
    return jsonify(error=0)


# ------------------------------------------------------------------ simpan / selesai
WAIT_S = 20.0          # tunggu callback DS setelah forcesave (uji menurunkannya)


def _wait_merge(co_id: int, mrev0: int, timeout: float | None = None) -> bool:
    timeout = WAIT_S if timeout is None else timeout
    t0 = time.time()
    while time.time() - t0 < timeout:
        if S().get_checkout(co_id)["mrev"] != mrev0:
            return True
        time.sleep(0.5)
    return False


@bp.post("/checkouts/<int:co_id>/save")
@auth.require()
def office_save(co_id):
    """Perintah forcesave ke DS -> callback status 6 -> merge. Return {saved: bool} setelah menunggu merge (maks 20 dtk)."""
    bad = _not_ready()
    if bad:
        return bad
    co = _co_or_404(co_id)
    if not _editor_ok(co):
        abort(403, description="Anda tidak ditugaskan pada bagian ini")
    if co["status"] != "active":
        raise KeyError(f"check-out {co_id} tidak aktif")
    r = ods.forcesave(co)
    if r.get("error") == 4:                                                   # DS: tak ada perubahan sejak simpan terakhir
        return jsonify(saved=False, unchanged=True, last_error=co.get("last_error"))
    if r.get("error"):
        return jsonify(error=f"Document Server menolak perintah simpan (kode {r.get('error')})", code="office_command"), 502
    ok = _wait_merge(co_id, co["mrev"])
    cur = S().get_checkout(co_id)
    return jsonify(saved=ok, last_error=cur.get("last_error"), report=None)


@bp.post("/checkouts/<int:co_id>/finish")
@auth.require()
def office_finish(co_id):
    """Selesai: simpan terakhir (forcesave + merge), keluarkan penyunting dari sesi DS, lepas kunci (status merged).
    Ditolak 409 bila ada galat gabung yang belum teratasi (kecuali {force:true}) agar pekerjaan tak hilang diam-diam."""
    co = _co_or_404(co_id)
    if not _co_manage(co):
        abort(403, description="hanya pemilik check-out atau pengelola outline")
    if co["status"] != "active":
        raise KeyError(f"check-out {co_id} tidak aktif")
    force = bool(body().get("force"))
    if ods.ready() and mods.office_on():
        try:
            r = ods.forcesave(co)
            if not r.get("error"):
                _wait_merge(co_id, co["mrev"])
        except Exception as e:                                               # noqa: BLE001  (DS mati: lanjut, galat dicatat di bawah)
            current_app.logger.warning("finish forcesave %s: %r", co_id, e)
    cur = S().get_checkout(co_id)
    if cur.get("last_error") and not force:
        return jsonify(error=cur["last_error"], code="merge_error", can_force=True), 409
    if ods.ready():
        try:
            ods.drop_session(cur)
        except Exception as e:                                               # noqa: BLE001
            current_app.logger.warning("finish drop %s: %r", co_id, e)
    done = S().end_checkout(co_id, g.user["username"], "merged" if not cur.get("last_error") else "released")
    emit(done["doc_id"], "checkout", force_global=True, id=done["root_id"], co=co_id, log_action="doc.checkout",
         log_summary=f'selesai check-out "{done["title"]}"')
    return jsonify(checkout=_co_public(done))


@bp.get("/checkouts/<int:co_id>/rescue")
@auth.require()
def office_rescue(co_id):
    """Berkas Office terakhir yang GAGAL digabung (diselamatkan agar tak hilang)."""
    co = _co_or_404(co_id)
    if not _co_manage(co):
        abort(403, description="hanya pemilik check-out atau pengelola outline")
    p = os.path.join(office_dir(), "rescue", f"co{co_id}-last.docx")
    if not os.path.isfile(p):
        raise KeyError("tidak ada berkas cadangan")
    return send_file(p, as_attachment=True, download_name=f"cadangan-{co_id}.docx")


# ------------------------------------------------------------------ panel "Lihat perubahan"
def word_diff(old: str, new: str) -> list[dict]:
    """Beda per kata: [{t:'eq'|'del'|'ins', s:teks}] (spasi ikut token supaya hasil bisa disambung kembali)."""
    import difflib
    import re
    a, b = re.findall(r"\s+|\S+", old or ""), re.findall(r"\s+|\S+", new or "")
    out: list[dict] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            out.append({"t": "eq", "s": "".join(a[i1:i2])})
        else:
            if i2 > i1:
                out.append({"t": "del", "s": "".join(a[i1:i2])})
            if j2 > j1:
                out.append({"t": "ins", "s": "".join(b[j1:j2])})
    return out


def _can_see_merges() -> bool:
    from cmsapp.api import view_restricted
    return not view_restricted()          # pengguna yang hanya boleh melihat bagian tugasnya tak melihat riwayat gabungan seluruh dokumen


@bp.get("/docs/<int:doc_id>/office-changes")
@auth.require()
def office_changes(doc_id):
    """Daftar penggabungan Office dokumen ini (terbaru dulu): siapa (penyunting + pemilik check-out), kapan, bagian mana, ringkasan jumlah."""
    if not _can_see_merges():
        return jsonify(merges=[])
    lim = max(1, min(int(request.args.get("limit", 30)), 100))
    return jsonify(merges=S().list_office_merges(doc_id, lim, root_id=request.args.get("root_id", type=int)))


@bp.get("/office-changes/<int:merge_id>")
@auth.require()
def office_change_detail(merge_id):
    """Rincian satu gabungan: per blok teks lama -> baru (beda per kata untuk blok yang diubah), blok baru, blok dihapus."""
    m = S().get_office_merge(merge_id)
    if not auth.can_view_doc(m["doc_id"]) or not _can_see_merges():
        abort(404, description=f"gabungan Office {merge_id} tidak ada")
    d = m["detail"]
    for u in d.get("upd", []):
        u["diff"] = word_diff(u.get("old", ""), u.get("new", ""))
    return jsonify(merge=m)


# ------------------------------------------------------------------ penyapu (worker)
def prune_rescue(max_age_days: int = 30, base: str | None = None) -> int:
    """Hapus berkas cadangan Office (gabung gagal) yang lebih tua dari `max_age_days` hari. Return jumlah yang dihapus."""
    d = os.path.join(base or office_dir(), "rescue")
    n, lim = 0, time.time() - max_age_days * 86400
    if os.path.isdir(d):
        for fn in os.listdir(d):
            p = os.path.join(d, fn)
            try:
                if os.path.isfile(p) and os.path.getmtime(p) < lim:
                    os.remove(p); n += 1
            except OSError:
                pass
    return n


def sweep(store, wait_s: float = 15.0) -> list[int]:
    """Check-out yang lewat masa berlaku: coba forcesave+merge dulu (bila DS aktif & editor pernah terbuka), lalu tandai 'expired'.
    Dipanggil periodik oleh cmsapp/worker.py. Return id yang ditutup."""
    due = store.due_checkouts()
    for co in due:
        if ods.ready() and co.get("seen_at"):
            try:
                r = ods.forcesave(co)
                if not r.get("error"):
                    t0 = time.time()
                    while time.time() - t0 < wait_s and store.get_checkout(co["id"])["mrev"] == co["mrev"]:
                        time.sleep(0.5)
                ods.drop_session(co)
            except Exception:                                                # noqa: BLE001
                pass
    return [r["id"] for r in store.expire_checkouts()]

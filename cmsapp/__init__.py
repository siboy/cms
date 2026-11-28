"""Aplikasi CMS kolaborasi:  gunicorn -k gevent 'cmsapp:create_app()'"""
import os

from flask import Flask, jsonify, send_from_directory

from cmsapp.config import Config
from cmsapp.realtime import Hub, RedisLocks, make_redis
from utils import blockstore


def create_app(cfg=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(cfg)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("CMS_SECRET_KEY wajib diisi")
    app.config["MAX_CONTENT_LENGTH"] = app.config["UPLOAD_MAX_MB"] * 1024 * 1024

    r = make_redis(app.config["REDIS_URL"])
    locks = RedisLocks(r)
    app.extensions["cms_redis"] = r
    app.extensions["cms_locks"] = locks
    app.extensions["cms_hub"] = Hub(app.config["REDIS_URL"])
    app.extensions["cms_store"] = blockstore.open_mysql(
        app.config["DB_HOST"], app.config["DB_USER"], app.config["DB_PASS"], app.config["DB_NAME"],
        app.config["DB_PORT"], pool_size=app.config["DB_POOL"], locks=locks)

    from utils import accounts
    accounts.ensure(app.extensions["cms_store"])          # kolom profil pendaftaran + tabel cms_companies + grup 'mandiri' (idempoten)

    from cmsapp.api import bp
    app.register_blueprint(bp)

    from cmsapp.projects_api import bp as projects_bp
    app.register_blueprint(projects_bp)

    from cmsapp.kd_api import bp as kd_bp
    app.register_blueprint(kd_bp)

    from cmsapp.templates_api import bp as tpl_bp
    app.register_blueprint(tpl_bp)

    from cmsapp.modules_api import bp as mod_bp
    app.register_blueprint(mod_bp)

    from cmsapp.proj_site_api import bp as psite_bp
    app.register_blueprint(psite_bp)

    from cmsapp.office_api import bp as office_bp
    app.register_blueprint(office_bp)

    from cmsapp.act_api import bp as act_bp
    app.register_blueprint(act_bp)

    from cmsapp.license_api import bp as lic_bp
    app.register_blueprint(lic_bp)

    from cmsapp.journal_api import bp as journal_bp
    app.register_blueprint(journal_bp)

    from cmsapp.account_api import bp as account_bp
    app.register_blueprint(account_bp)

    @app.after_request
    def _security_headers(resp):
        h = resp.headers
        h.setdefault("X-Content-Type-Options", "nosniff")      # jangan tebak-tebak MIME (cegah sniffing upload jadi HTML)
        h.setdefault("X-Frame-Options", "DENY")
        h.setdefault("Referrer-Policy", "same-origin")
        h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        # SPA satu file dgn script/style inline -> 'unsafe-inline' memang perlu; selebihnya dikunci ke origin sendiri
        h.setdefault("Content-Security-Policy",
                     "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                     "img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; "
                     "form-action 'self'; frame-ancestors 'none'")
        return resp

    @app.get("/")
    def ui():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "index.html")
        # SPA satu file: wajib revalidasi tiap buka (perubahan UI sering; tanpa ini browser bisa
        # menahan versi lama berhari-hari dan fitur/perbaikan baru "tidak muncul")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/cms.apk")
    def apk_download():
        """Unduh APK Android (tombol 📱 APK di header). File ditaruh `make apk` ke /data/cms.apk
        (volume app). Publik tanpa login — APK = klien generik tanpa rahasia (server dipilih user
        saat pertama buka); kalau belum dibangun -> 404 dgn petunjuk."""
        p = os.environ.get("CMS_APK_PATH", os.path.join(app.config["DATA_DIR"], "cms.apk"))
        if not os.path.isfile(p):
            return jsonify(error="APK belum tersedia — jalankan 'make apk' di server"), 404
        from flask import send_file
        return send_file(p, as_attachment=True, download_name="sdrive.apk",
                         mimetype="application/vnd.android.package-archive")

    @app.get("/manifest.webmanifest")
    def pwa_manifest():
        return send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "manifest.webmanifest")

    @app.get("/office/<int:co_id>")
    def office_page(co_id):
        """Halaman editor OnlyOffice utk satu check-out. Login & izin dicek oleh /api/checkouts/<id>/office-config.
        CSP khusus: mengizinkan skrip/iframe/WebSocket ke Document Server (CMS_OFFICE_URL) saja."""
        ds = (os.environ.get("CMS_OFFICE_URL") or "").rstrip("/")
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "office.html")
        resp.headers["Cache-Control"] = "no-cache"
        wss = ds.replace("https://", "wss://").replace("http://", "ws://")
        resp.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self' 'unsafe-inline' {ds}; style-src 'self' 'unsafe-inline' {ds}; "
            f"img-src 'self' data: blob: {ds}; font-src 'self' data: {ds}; connect-src 'self' {ds} {wss}; frame-src {ds}; "
            f"object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
        return resp

    @app.get("/howto")
    def howto_page():
        """Panduan interaktif pasang & pakai aplikasi Android (termasuk mode offline). Publik, tanpa login."""
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "howto.html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/install-apk")
    def install_apk_guide():
        """Halaman instruksi instal APK Android (izinkan sumber tak dikenal) - ditautkan dari tombol 📱 APK."""
        return send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "install-apk.html")

    @app.get("/data-desa")
    def data_desa_page():
        """Halaman data desa Kemendagri (indikator, grafik, peta, proyeksi 5 tahun). Login dicek oleh /api/kd/*."""
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "data-desa.html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/alat")
    def alat_page():
        """Menu "Tools Simulator" (di bawah Data Desa): pustaka rumus AMDAL/UKL-UPL + simulasi lingkungan. Berkas yang sama dengan /data-desa,
        mode halaman dipilih dari path (lihat PAGE di data-desa.html). Login dicek oleh /api/kd/*."""
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "data-desa.html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/data-desa/sim.js")
    def data_desa_sim_js():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "sim-ui.js", mimetype="text/javascript")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/offline.js")
    def offline_js():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "offline.js", mimetype="text/javascript")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/act-ui.js")
    def act_ui_js():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "act-ui.js", mimetype="text/javascript")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/proj-site.js")
    def proj_site_js():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "proj-site.js", mimetype="text/javascript")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/templates")
    def templates_page():
        """Halaman template outline laporan AMDAL/UKL-UPL. Login & izin template_use dicek oleh /api/templates/*."""
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "templates.html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/store-assets/qris.jpg")
    def store_qris():
        """Gambar QRIS pembayaran lisensi (sama dengan QRIS di mobilegames). Hanya untuk pengguna yang sudah login."""
        from flask import session
        if not session.get("uid"):
            return jsonify(error="belum login"), 401
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui", "img"), "qris.jpg", mimetype="image/jpeg")
        resp.headers["Cache-Control"] = "private, max-age=3600"
        return resp

    @app.get("/store")
    def store_page():
        """Toko Engine hitung/simulasi (lisensi per engine, berjangka). Login dicek oleh /api/license/*."""
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "store.html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/privacy-policy")
    def privacy_policy():
        """Kebijakan privasi — wajib ditautkan di Play Console (Data safety) kalau app dirilis publik."""
        return send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "privacy-policy.html")

    @app.get("/app-icon.svg")
    def app_icon():
        resp = send_from_directory(os.path.join(os.path.dirname(__file__), "ui"), "app-icon.svg")
        resp.headers["Cache-Control"] = "public, max-age=86400"
        return resp

    @app.get("/health")
    def health():
        try:
            r.ping()
            app.extensions["cms_store"].list_documents()
            return jsonify(ok=True)
        except Exception as e:                      # noqa: BLE001
            return jsonify(ok=False, error=str(e)[:200]), 503

    return app

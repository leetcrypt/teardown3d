"""teardown3d app server (run it on the GPU host; keep it on a private network such as a tailnet).

Serves the phone app's web UI, a read-only library of finished runs (viewer, renders, parts + order links),
and a job queue: a photo POSTed from the app becomes a job that a headless Claude Code agent runs through the
pipeline (01 → 09) in its own working copy, one job at a time.

  python app/server/t3d_server.py            # binds T3D_BIND (default 127.0.0.1:8810)

Auth: every route except /health needs the token from ~/.config/t3d/token, sent as the cookie `t3d=<token>`
or the header `Authorization: Bearer <token>`. The Android app sets the cookie before loading the UI.
"""
import hmac, io, json, mimetypes, os, re, secrets, shutil, signal, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                   # the workspace copy on the GPU host
RUNS = ROOT / "runs"; PRODUCTS = ROOT / "products"
JOBS = Path(os.environ.get("T3D_JOBS", ROOT.parent / "teardown3d-jobs"))
WEB = HERE / "web"
BIND = os.environ.get("T3D_BIND", "127.0.0.1:8810")
CLAUDE = os.environ.get("T3D_CLAUDE", str(Path.home() / ".local/bin/claude"))
JOB_TIMEOUT = int(os.environ.get("T3D_JOB_TIMEOUT", str(3 * 3600)))
TOKEN_FILE = Path(os.environ.get("T3D_TOKEN_FILE", Path.home() / ".config/t3d/token"))
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
JOBID = re.compile(r"^j[0-9]{8}-[0-9]{6}-[a-f0-9]{4}$")
STAGES = ["01-identify", "02-dork", "03-harvest", "04-extract", "05-model-parts", "06-assemble", "07-viewer", "08-render", "09-qa-deliver"]
MAX_UPLOAD = 25 * 1024 * 1024
TG = os.environ.get("T3D_TG", "0") == "1"                      # Telegram summary + album when a job ends (opt-in)
TG_BOT, TG_TO = os.environ.get("T3D_TG_BOT", ""), os.environ.get("T3D_TG_TO", "")   # names in the $TG_REGISTRY file


def token():
    if not TOKEN_FILE.exists():
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(secrets.token_urlsafe(32) + "\n"); TOKEN_FILE.chmod(0o600)
    return TOKEN_FILE.read_text().strip()


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


# ---------------------------------------------------------------- library (finished runs)

def viewer_path(slug):
    for p in (RUNS / slug / "09-qa-deliver" / f"{slug}.html", RUNS / slug / "07-viewer" / "viewer.html"):
        if p.exists():
            return p


def images(slug):
    """name -> path of every picture the app may show for a run."""
    out = {}
    cand = {"photo": RUNS / slug / "01-identify" / "photo.jpg",
            "assembled": RUNS / slug / "08-render" / "assembled.png",
            "exploded": RUNS / slug / "08-render" / "exploded.png"}
    for m in ("solid", "exploded", "xray", "section", "drawing", "card", "phone"):
        cand["shot-" + m] = RUNS / "shots" / f"{slug}-{m}.png"
    for k, p in cand.items():
        if p.exists():
            out[k] = p
    return out


def summary(slug):
    ident = jload(RUNS / slug / "01-identify" / "identity.json", {}) or {}
    bom = jload(RUNS / slug / "04-extract" / "parts.json", {}) or {}
    qa = jload(RUNS / slug / "09-qa-deliver" / "qa.json")
    prod = bom.get("product", {})
    parts = bom.get("parts", [])
    imgs = images(slug)
    thumb = next((k for k in ("assembled", "shot-solid", "photo") if k in imgs), None)
    return {"slug": slug, "name": prod.get("name") or f"{ident.get('brand', '')} {ident.get('model', '')}".strip() or slug,
            "brand": prod.get("brand") or ident.get("brand"), "model": prod.get("model") or ident.get("model"),
            "category": ident.get("category"), "confidence": ident.get("confidence"),
            "parts": len([p for p in parts if p.get("kind", "part") == "part"]),
            "part_numbers": len([p for p in parts if p.get("part_number")]),
            "qa": None if qa is None else {"ok": not qa.get("errors"), "errors": qa.get("errors", []), "basis": qa.get("basis", {}),
                                           "warnings": qa.get("warnings", [])},
            "viewer": viewer_path(slug) is not None, "images": sorted(imgs), "thumb": thumb,
            "mtime": int(max((p.stat().st_mtime for p in (RUNS / slug).glob("*")), default=0))}


def library():
    out = []
    for d in sorted(RUNS.iterdir()) if RUNS.exists() else []:
        if d.is_dir() and SLUG.match(d.name) and (d / "01-identify").exists():
            out.append(summary(d.name))
    return sorted(out, key=lambda s: -s["mtime"])


def detail(slug):
    s = summary(slug)
    bom = jload(RUNS / slug / "04-extract" / "parts.json", {}) or {}
    src = (jload(RUNS / slug / "03-harvest" / "sources.json", {}) or {}).get("sources", [])
    ident = jload(RUNS / slug / "01-identify" / "identity.json", {}) or {}
    rec = jload(PRODUCTS / slug / "recognition.json", {}) or {}
    s.update({"product": bom.get("product", {}), "bom": bom.get("parts", []), "units": bom.get("units"),
              "sources": [{k: x.get(k) for k in ("id", "url", "title", "intent", "relevance")} for x in src],
              "identity_notes": ident.get("notes"), "photo_credit": rec.get("photo_credit"),
              "files": [n for n, p in files(slug).items()]})
    return s


def files(slug):
    d = RUNS / slug / "09-qa-deliver"
    return {n: d / f"{slug}.{n}" for n in ("step", "FCStd", "blend") if (d / f"{slug}.{n}").exists()} | \
        ({"glb": RUNS / slug / "06-assemble" / "assembly.glb"} if (RUNS / slug / "06-assemble" / "assembly.glb").exists() else {})


# ---------------------------------------------------------------- jobs

LOCK = threading.Lock()
WAKE = threading.Event()
CURRENT = {"id": None, "proc": None}


def job_dir(jid):
    return JOBS / jid


def job_state(jid):
    d = job_dir(jid)
    j = jload(d / "job.json", {}) or {}
    slug = (d / "slug.txt").read_text().strip() if (d / "slug.txt").exists() else None
    if slug and not SLUG.match(slug):
        slug = None
    j["slug"] = slug
    j["progress"] = (d / "progress.log").read_text(errors="replace").splitlines()[-60:] if (d / "progress.log").exists() else []
    j["result"] = jload(d / "result.json")
    j["stages"] = [s for s in STAGES if slug and (RUNS / slug / s).exists() and any((RUNS / slug / s).iterdir())]
    j["product"] = summary(slug) if slug and (RUNS / slug).exists() else None
    return j


def save_job(jid, **kw):
    p = job_dir(jid) / "job.json"
    with LOCK:
        j = jload(p, {}) or {}
        j.update(kw)
        tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(j, indent=1)); tmp.replace(p)
    return j


def all_jobs():
    if not JOBS.exists():
        return []
    return [job_state(d.name) for d in sorted(JOBS.iterdir(), reverse=True) if JOBID.match(d.name) and (d / "job.json").exists()]


def new_job(photo_bytes, hint):
    from PIL import Image, ImageOps  # venv
    im = Image.open(io.BytesIO(photo_bytes))
    im = ImageOps.exif_transpose(im).convert("RGB")      # honour rotation, then drop EXIF/GPS
    im.thumbnail((2048, 2048))
    jid = time.strftime("j%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
    d = job_dir(jid); d.mkdir(parents=True)
    im.save(d / "photo.jpg", quality=90)
    save_job(jid, id=jid, hint=hint[:200], status="queued", created=int(time.time()))
    WAKE.set()
    return jid


def prepare_workdir(jid):
    """A private copy of the workspace code for the agent (like the git-worktree pattern); runs/ is shared."""
    wd = job_dir(jid) / "ws"
    ign = shutil.ignore_patterns("runs", "__pycache__", "node_modules", ".git", "teardown3d-jobs", ".gradle", "build")
    shutil.copytree(ROOT, wd, ignore=ign, symlinks=True)
    (wd / "runs").symlink_to(RUNS)
    return wd


def run_job(jid):
    d = job_dir(jid)
    hint = (jload(d / "job.json", {}) or {}).get("hint", "")
    try:
        wd = prepare_workdir(jid)
    except Exception as e:
        save_job(jid, status="failed", error=f"workdir: {e}", finished=int(time.time())); return
    brief = (HERE / "brief.md").read_text().replace("__JOB__", jid).replace("__JOBDIR__", str(d)) \
        .replace("__WD__", str(wd)).replace("__HINT__", hint.replace('"', "'").replace("\n", " "))
    (d / "brief.md").write_text(brief)
    env = dict(os.environ, PATH=f"{Path.home()}/opt/teardown3d/.venv/bin:{Path.home()}/.local/bin:{os.environ.get('PATH', '')}",
               XDG_RUNTIME_DIR="/run/user/%d" % os.getuid())
    save_job(jid, status="running", started=int(time.time()))
    (d / "progress.log").open("a").write("Started: a Claude agent is looking at your photo.\n")
    with open(d / "agent.jsonl", "wb") as log:
        p = subprocess.Popen([CLAUDE, "-p", brief, "--permission-mode", "bypassPermissions",
                              "--output-format", "stream-json", "--verbose"],
                             cwd=wd, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True)
        CURRENT.update(id=jid, proc=p)
        try:
            rc = p.wait(timeout=JOB_TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM); rc = "timeout"
        CURRENT.update(id=None, proc=None)
    st = job_state(jid)
    if (jload(d / "job.json", {}) or {}).get("status") == "cancelled":
        shutil.rmtree(wd, ignore_errors=True); return
    res = st.get("result") or {}
    slug = st.get("slug")
    ok = res.get("status") == "done" and slug and viewer_path(slug)
    if slug and (wd / "products" / slug).exists():               # keep the product inputs with the main copy
        dst = PRODUCTS / slug
        if not dst.exists():
            shutil.copytree(wd / "products" / slug, dst, ignore=shutil.ignore_patterns("__pycache__"))
    save_job(jid, status="done" if ok else "failed", finished=int(time.time()), rc=rc,
             error=None if ok else (res.get("summary") or f"agent exited ({rc}) without a finished teardown"))
    # the code copy is big and disposable; keep products + logs only
    shutil.rmtree(wd, ignore_errors=True)
    notify(jid)


def notify(jid):
    """Telegram: what the app shows, for when the phone isn't open (summary text + screenshot album)."""
    if not TG:
        return
    try:
        sys.path.insert(0, str(HERE)); import tg_album
        st = job_state(jid); res = st.get("result") or {}; slug = st.get("slug")
        name = res.get("name") or (st.get("product") or {}).get("name") or slug or "your photo"
        lines = [f"Teardown3D: {name} - {st.get('status')}"]
        if res.get("summary"): lines.append(res["summary"])
        if st.get("status") != "done" and st.get("error"): lines.append("Reason: " + str(st["error"]))
        if res.get("problems"): lines.append("Problems:\n- " + "\n- ".join(res["problems"][:6]))
        lines.append(f"Open the Teardown3D app for the 3D viewer, parts and order links (job {jid}).")
        imgs = [job_dir(jid) / "photo.jpg"]
        if slug:
            im = images(slug)
            imgs += [im[k] for k in ("assembled", "exploded", "shot-solid", "shot-exploded", "shot-xray", "shot-section",
                                     "shot-drawing", "shot-card", "shot-phone") if k in im]
        sent = tg_album.send(TG_BOT, TG_TO, "\n\n".join(lines), name, imgs)
        save_job(jid, telegram=all(sent))
    except Exception as e:
        save_job(jid, telegram=f"failed: {e}")


def worker():
    while True:
        WAKE.wait(30); WAKE.clear()
        for j in sorted(all_jobs(), key=lambda j: j.get("created", 0)):
            if j.get("status") == "queued":
                try:
                    run_job(j["id"])
                except Exception as e:
                    save_job(j["id"], status="failed", error=f"server: {e}", finished=int(time.time()))


def recover():
    """A restart while a job ran leaves it 'running': mark it failed (its agent died with us)."""
    for j in all_jobs():
        if j.get("status") == "running":
            save_job(j["id"], status="failed", error="server restarted during the job", finished=int(time.time()))


def cancel(jid):
    j = jload(job_dir(jid) / "job.json", {}) or {}
    if j.get("status") == "queued":
        save_job(jid, status="cancelled", finished=int(time.time())); return True
    if j.get("status") == "running" and CURRENT["id"] == jid and CURRENT["proc"]:
        save_job(jid, status="cancelled", finished=int(time.time()))
        os.killpg(CURRENT["proc"].pid, signal.SIGTERM); return True
    return False


# ---------------------------------------------------------------- http

class H(BaseHTTPRequestHandler):
    server_version = "t3d/1"

    def log_message(self, fmt, *a):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % a))

    def authed(self):
        tok = token()
        c = self.headers.get("Cookie", "")
        m = re.search(r"(?:^|;\s*)t3d=([^;]+)", c)
        given = m.group(1) if m else (self.headers.get("Authorization", "")[7:] if self.headers.get("Authorization", "").startswith("Bearer ") else "")
        q = parse_qs(urlparse(self.path).query).get("t", [""])[0]
        if q and hmac.compare_digest(q, tok):           # one-time login link: set the cookie
            self._set_cookie = tok
            return True
        return bool(given) and hmac.compare_digest(given, tok)

    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if ctype == "application/json" or ctype.startswith("text/html") else "max-age=300")
        if getattr(self, "_set_cookie", None):
            self.send_header("Set-Cookie", f"t3d={self._set_cookie}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def file(self, p, download=None):
        ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        if p.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        extra = {"Content-Disposition": f'attachment; filename="{download}"'} if download else None
        self.send(200, p.read_bytes(), ctype, extra)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urlparse(self.path); path = u.path
        if path == "/health":
            return self.send(200, {"ok": True})
        if not self.authed():
            return self.send(401, {"error": "token required"})
        parts = [x for x in path.split("/") if x]
        if path in ("/", "/index.html"):
            return self.file(WEB / "index.html")
        if parts[:1] == ["static"] and len(parts) == 2 and re.match(r"^[\w.-]+$", parts[1]) and (WEB / parts[1]).is_file():
            return self.file(WEB / parts[1])
        if path == "/api/library":
            return self.send(200, library())
        if path == "/api/jobs":
            return self.send(200, all_jobs())
        if parts[:2] == ["api", "jobs"] and len(parts) == 3 and JOBID.match(parts[2]) and (job_dir(parts[2]) / "job.json").exists():
            return self.send(200, job_state(parts[2]))
        if parts[:2] == ["api", "jobs"] and len(parts) == 4 and parts[3] == "photo" and JOBID.match(parts[2]) and (job_dir(parts[2]) / "photo.jpg").exists():
            return self.file(job_dir(parts[2]) / "photo.jpg")
        if parts[:1] == ["p"] and len(parts) >= 2 and SLUG.match(parts[1]) and (RUNS / parts[1]).is_dir():
            slug = parts[1]
            if len(parts) == 2:
                return self.send(200, detail(slug))
            if parts[2:] == ["viewer"] and viewer_path(slug):
                return self.file(viewer_path(slug))
            if len(parts) == 4 and parts[2] == "img" and parts[3] in images(slug):
                return self.file(images(slug)[parts[3]])
            if len(parts) == 4 and parts[2] == "file" and parts[3] in files(slug):
                p = files(slug)[parts[3]]
                return self.file(p, download=f"{slug}{p.suffix}")
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path); parts = [x for x in u.path.split("/") if x]
        if not self.authed():
            return self.send(401, {"error": "token required"})
        n = int(self.headers.get("Content-Length") or 0)
        if u.path == "/api/jobs":
            if not 0 < n <= MAX_UPLOAD:
                return self.send(413, {"error": "photo missing or over 25 MB"})
            body = self.rfile.read(n)
            if not (body[:3] == b"\xff\xd8\xff" or body[:8] == b"\x89PNG\r\n\x1a\n" or body[8:12] == b"WEBP"):
                return self.send(415, {"error": "send a JPEG, PNG or WebP photo"})
            hint = parse_qs(u.query).get("hint", [""])[0]
            try:
                jid = new_job(body, hint)
            except Exception as e:
                return self.send(400, {"error": f"could not read the photo: {e}"})
            return self.send(201, job_state(jid))
        if parts[:2] == ["api", "jobs"] and len(parts) == 4 and parts[3] == "cancel" and JOBID.match(parts[2]):
            return self.send(200, {"cancelled": cancel(parts[2])})
        return self.send(404, {"error": "not found"})


def main():
    token(); JOBS.mkdir(parents=True, exist_ok=True); recover()
    threading.Thread(target=worker, daemon=True).start(); WAKE.set()
    host, port = BIND.rsplit(":", 1)
    srv = ThreadingHTTPServer((host, int(port)), H)
    print(f"t3d server on http://{BIND}  runs={RUNS}  jobs={JOBS}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()

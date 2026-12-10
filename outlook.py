import base64, hashlib, http.server, json, os, re, secrets, sys, threading, time, urllib.parse, urllib.request, webbrowser
from html import unescape

DEFECTOS = {
    "client_id": "185bb6d7-566e-4575-9381-76670d550a8a",
    "tenant": "consumers",
    "scopes": ["offline_access", "https://graph.microsoft.com/Mail.Read"],
    "redirect_base": "http://127.0.0.1",
    "puertos": [53682, 53683, 53684, 53685],
}

def _cfg():
    cfg = dict(DEFECTOS)
    for b in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(sys.executable))):
        r = os.path.join(b, "config.json")
        if os.path.exists(r):
            try:
                cfg.update(json.load(open(r, encoding="utf-8")))
            except Exception:
                pass
            break
    return cfg

CFG = _cfg()
BASE = f"https://login.microsoftonline.com/{CFG['tenant']}/oauth2/v2.0"
BASE_REDIRECT = CFG.get("redirect_base", "http://127.0.0.1")
PUERTOS = CFG.get("puertos", [53682, 53683, 53684, 53685])
PATRON = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,24}")
BASURA = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg")

def limpiar_texto(html: str) -> str:
    texto = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    texto = re.sub(r"<[^>]+>", " ", texto)
    return unescape(texto)

def direcciones_en_texto(html: str):
    vistos = set()
    for m in PATRON.findall(limpiar_texto(html or "")):
        d = m.strip(".,;:()<>[]").lower()
        if d.endswith(BASURA) or d in vistos or len(d) > 120:
            continue
        vistos.add(d)
        yield d

class _Callback(http.server.BaseHTTPRequestHandler):
    codigo = None
    error = None

    def do_GET(self):
        ruta = urllib.parse.urlparse(self.path)
        if ruta.path not in ("/callback", "/"):
            self.send_response(204)
            self.end_headers()
            return
        q = urllib.parse.parse_qs(ruta.query)
        if q.get("code"):
            _Callback.codigo = q["code"][0]
        if q.get("error_description"):
            _Callback.error = q["error_description"][0]
        if _Callback.codigo:
            cuerpo = ("<html><body style='background:#0b0b0b;color:#eee;font-family:system-ui;"
                      "text-align:center;padding-top:80px'><h2>Sesión autorizada</h2>"
                      "<p>Ya puedes cerrar esta ventana y volver al extractor.</p></body></html>")
        else:
            cuerpo = f"<html><body><h2>Error</h2><p>{_Callback.error}</p></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(cuerpo.encode())

    def log_message(self, *a):
        pass

def _abrir_servidor():
    for p in PUERTOS:
        try:
            return http.server.HTTPServer(("127.0.0.1", p), _Callback), p
        except OSError:
            continue
    raise RuntimeError("Sin puertos libres. Cierra alguna instancia del extractor.")

def autorizar(cancelar=None):
    _Callback.codigo = None
    _Callback.error = None
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).decode().rstrip("=")
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")

    http.server.HTTPServer.allow_reuse_address = True
    srv, puerto = _abrir_servidor()
    redirect = f"{BASE_REDIRECT}:{puerto}/callback"
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    params = {
        "client_id": CFG["client_id"], "response_type": "code",
        "redirect_uri": redirect, "response_mode": "query",
        "scope": " ".join(CFG["scopes"]), "code_challenge": challenge,
        "code_challenge_method": "S256", "prompt": "select_account",
    }
    webbrowser.open(f"{BASE}/authorize?" + urllib.parse.urlencode(params))

    limite = time.time() + 1200
    while time.time() < limite and not _Callback.codigo and not _Callback.error:
        if cancelar and cancelar.is_set():
            srv.shutdown()
            return None
        time.sleep(0.4)
    srv.shutdown()

    if not _Callback.codigo:
        raise RuntimeError(_Callback.error or "Autorización cancelada o caducada.")

    datos = urllib.parse.urlencode({
        "grant_type": "authorization_code", "client_id": CFG["client_id"],
        "code": _Callback.codigo, "redirect_uri": redirect,
        "code_verifier": verifier}).encode()
    with urllib.request.urlopen(BASE + "/token", datos) as r:
        return json.loads(r.read())

class Graph:
    def __init__(self, token):
        self.token = token

    def _get(self, url):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self.token})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    def carpetas(self):
        cola = ["https://graph.microsoft.com/v1.0/me/mailFolders?$top=250&includeHiddenFolders=true"]
        salida = []
        while cola:
            d = self._get(cola.pop())
            for f in d.get("value", []):
                salida.append(f)
                cola.append(f"https://graph.microsoft.com/v1.0/me/mailFolders/{f['id']}/childFolders?$top=250")
        return salida

    def mensajes(self, carpeta_id):
        campos = ("from,sender,replyTo,toRecipients,ccRecipients,bccRecipients,"
                  "subject,receivedDateTime,body")
        url = (f"https://graph.microsoft.com/v1.0/me/mailFolders/{carpeta_id}/messages"
               f"?$top=100&$select={campos}")
        while url:
            d = self._get(url)
            for m in d.get("value", []):
                yield m
            url = d.get("@odata.nextLink")
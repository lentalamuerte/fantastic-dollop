import hashlib, hmac, json, os, platform, sys, uuid, urllib.request, base64, time

DEFECTOS = {
    "api_base": "https://licensesss.onrender.com",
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
API = CFG["api_base"]
FIRMA = "7701cf0794c263314d27f9ede4d7d377"
CACHE = os.path.join(os.environ["APPDATA"], "ExtractorJSC0D3R", "licencia.json")

def hwid() -> str:
    partes = [platform.node(), platform.machine(), str(uuid.getnode())]
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography",
                            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            partes.append(winreg.QueryValueEx(k, "MachineGuid")[0])
    except OSError:
        pass
    h = hashlib.sha256("|".join(partes).encode()).hexdigest().upper()[:20]
    return "-".join(h[i:i+5] for i in range(0, 20, 5))

def _post(ruta, cuerpo):
    req = urllib.request.Request(API + ruta, json.dumps(cuerpo).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"estado": "invalida", "mensaje": f"HTTP {e.code}"}
    except Exception as e:
        return {"estado": "red", "mensaje": f"Sin conexión: {e}"}

def validar(clave):
    r = _post("/api/v1/validar", {"clave": clave, "hwid": hwid()})
    if r.get("estado") == "activa":
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        json.dump({"token": r["token"], "expira": r["expira"]}, open(CACHE, "w"))
    return r

def cache_valida(horas_gracia=12):
    try:
        d = json.load(open(CACHE))
        payload, sig = d["token"].split(".")
        esperado = hmac.new(FIRMA.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, esperado):
            return None
        datos = json.loads(base64.urlsafe_b64decode(payload))
        if datos["exp"] + horas_gracia * 3600 < time.time():
            return None
        return datos
    except Exception:
        return None
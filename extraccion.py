from PySide6.QtCore import QThread, Signal
import outlook as OUT

FUENTES = [("from", "remitente"), ("sender", "remitente"), ("replyTo", "responder-a"),
           ("toRecipients", "destinatario"), ("ccRecipients", "cc"), ("bccRecipients", "cco")]

class Extractor(QThread):
    avance = Signal(int, int, int, int, str)
    direccion = Signal(dict)
    terminado = Signal(str)

    def __init__(self, graph):
        super().__init__()
        self.graph = graph
        self._cancelar = False
        self._vistos = set()

    def cancelar(self):
        self._cancelar = True

    def _anotar(self, correo, nombre, origen, carpeta, asunto, fecha):
        correo = (correo or "").strip().lower()
        if not correo or "@" not in correo or correo in self._vistos:
            return 0
        self._vistos.add(correo)
        self.direccion.emit({"direccion": correo, "nombre": nombre or "",
                             "origen": origen, "carpeta": carpeta,
                             "asunto": (asunto or "")[:120], "fecha": (fecha or "")[:10]})
        return 1

    def run(self):
        revisados = encontrados = 0
        try:
            carpetas = self.graph.carpetas()
            total = len(carpetas)
            for i, carpeta in enumerate(carpetas, 1):
                if self._cancelar:
                    self.terminado.emit("Extracción cancelada."); return
                nombre_carpeta = carpeta.get("displayName", "?")
                self.avance.emit(i, total, revisados, encontrados, nombre_carpeta)
                try:
                    for m in self.graph.mensajes(carpeta["id"]):
                        if self._cancelar:
                            self.terminado.emit("Extracción cancelada."); return
                        revisados += 1
                        asunto = m.get("subject", "")
                        fecha = m.get("receivedDateTime", "")
                        for campo, origen in FUENTES:
                            valor = m.get(campo)
                            if not valor:
                                continue
                            lista = valor if isinstance(valor, list) else [valor]
                            for item in lista:
                                ea = item.get("emailAddress", item) if isinstance(item, dict) else {}
                                encontrados += self._anotar(ea.get("address"), ea.get("name"),
                                                            origen, nombre_carpeta, asunto, fecha)
                        cuerpo = (m.get("body") or {}).get("content") or ""
                        for correo in OUT.direcciones_en_texto(cuerpo):
                            encontrados += self._anotar(correo, "", "cuerpo", nombre_carpeta, asunto, fecha)
                        if revisados % 10 == 0:
                            self.avance.emit(i, total, revisados, encontrados, nombre_carpeta)
                except Exception:
                    continue
            self.terminado.emit(f"Finalizado · {encontrados} direcciones únicas en {revisados} mensajes.")
        except Exception as e:
            self.terminado.emit(f"Error: {e}")
import sys, json, csv, os
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox, QFileDialog
from PySide6.QtGui import QGuiApplication
from PySide6.QtCore import QTimer, QThread, Signal
import licencia as LIC
import outlook as OUT
from vista import Ventana
from extraccion import Extractor

class HiloAuth(QThread):
    listo = Signal(dict)
    fallo = Signal(str)

    def run(self):
        try:
            t = OUT.autorizar()
            if t:
                self.listo.emit(t)
            else:
                self.fallo.emit("Autorización cancelada.")
        except Exception as e:
            self.fallo.emit(str(e))

class App(Ventana):
    def __init__(self):
        super().__init__()
        self.graph = None; self.extractor = None; self.filas = []; self.clave = None
        self.hilo_auth = None
        self.senal_conectar.connect(self.conectar)
        self.senal_extraer.connect(self.extraer)
        self.senal_detener.connect(self.detener)
        self.senal_guardar.connect(self.guardar)
        self.senal_copiar.connect(self.copiar)
        self.senal_licencia.connect(self.pedir_clave)
        self.senal_refrescar.connect(self.revalidar)
        self.timer = QTimer(self); self.timer.timeout.connect(self.revalidar)
        self.timer.start(900000)
        QTimer.singleShot(300, self.licencia_inicial)

    def licencia_inicial(self):
        datos = LIC.cache_valida()
        if datos:
            self.clave = datos["clave"]
            self.lbl_lic.setText("LICENCIA: CACHÉ VÁLIDA")
            self.lbl_lic.setStyleSheet("color:#c9a227;font-weight:600;font-size:10px;")
            self.revalidar()
        else:
            self.lbl_lic.setText(f"LICENCIA: SIN CONEXIÓN · {LIC.hwid()}")
            self.pedir_clave()

    def pedir_clave(self):
        clave, ok = QInputDialog.getText(self, "Licencia", f"HWID: {LIC.hwid()}\n\nIntroduce tu clave:")
        if not ok or not clave.strip():
            return
        r = LIC.validar(clave.strip().upper())
        if r.get("estado") == "activa":
            self.clave = clave.strip().upper()
            self.lbl_lic.setText(f"LICENCIA: ACTIVA · {r['dias']} DÍAS")
            self.lbl_lic.setStyleSheet("color:#39c46b;font-weight:600;font-size:10px;")
        else:
            QMessageBox.warning(self, "Licencia", r.get("mensaje", "Licencia no válida."))

    def revalidar(self):
        if not self.clave:
            return
        r = LIC.validar(self.clave)
        if r.get("estado") == "activa":
            self.lbl_lic.setText(f"LICENCIA: ACTIVA · {r['dias']} DÍAS")
            self.lbl_lic.setStyleSheet("color:#39c46b;font-weight:600;font-size:10px;")

    def conectar(self):
        if not self.clave:
            return self.pedir_clave()
        self.estado("Abriendo el navegador para autorizar la cuenta...", "#c9a227")
        self.hilo_auth = HiloAuth()
        self.hilo_auth.listo.connect(self.auth_ok)
        self.hilo_auth.fallo.connect(self.auth_error)
        self.hilo_auth.start()

    def auth_ok(self, tokens):
        self.graph = OUT.Graph(tokens["access_token"])
        self.lbl_usuario.setText("Usuario: sesión iniciada · Graph API")
        self.estado("Conectado. Pulsa ▶ para extraer todo el buzón.", "#39c46b")

    def auth_error(self, texto):
        carpeta = os.path.join(os.environ["APPDATA"], "ExtractorJSC0D3R")
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, "registro.txt"), "a", encoding="utf-8") as f:
            f.write(texto + "\n")
        self.estado(f"Error de conexión: {texto[:80]}", "#e03b3b")
        QMessageBox.critical(self, "Error de conexión", texto)

    def extraer(self):
        if not self.graph:
            return self.estado("Primero conecta una cuenta.", "#e03b3b")
        self.lista.clear(); self.filas.clear()
        self.v_stats["revisados"].setText("0"); self.v_stats["encontrados"].setText("0")
        self.v_stats["carpetas"].setText("0 / 0")
        self.progreso(0)
        self.estado("Iniciando recorrido de todas las carpetas...", "#c9a227")
        self.extractor = Extractor(self.graph)
        self.extractor.direccion.connect(self.nueva_direccion)
        self.extractor.avance.connect(self.avance)
        self.extractor.terminado.connect(self.fin)
        self.extractor.start()

    def nueva_direccion(self, d):
        self.filas.append(d); self.agregar_direccion(d)

    def avance(self, i, total, revisados, encontrados, carpeta):
        self.v_stats["carpeta"].setText(carpeta[:22])
        self.v_stats["carpetas"].setText(f"{i} / {total}")
        self.v_stats["revisados"].setText(str(revisados))
        self.v_stats["encontrados"].setText(str(encontrados))
        self.barra.setValue(int(i / max(total, 1) * 100))
        self.estado(f"{carpeta} · {revisados} mensajes · {encontrados} direcciones")

    def fin(self, texto):
        self.estado(texto, "#39c46b"); self.progreso(0)

    def detener(self):
        if self.extractor and self.extractor.isRunning():
            self.extractor.cancelar()

    def guardar(self):
        if not self.filas:
            return
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar", "direcciones.csv", "CSV (*.csv);;JSON (*.json)")
        if not ruta:
            return
        if ruta.endswith(".json"):
            json.dump(self.filas, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        else:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(self.filas[0].keys()))
                w.writeheader(); w.writerows(self.filas)
        self.estado(f"Guardado: {os.path.basename(ruta)} · {len(self.filas)} direcciones", "#39c46b")

    def copiar(self):
        unicos = sorted({f["direccion"] for f in self.filas})
        QGuiApplication.clipboard().setText("\n".join(unicos))
        self.estado(f"{len(unicos)} direcciones copiadas.", "#39c46b")

if __name__ == "__main__":
    app = QApplication(sys.argv); w = App(); w.show(); sys.exit(app.exec())
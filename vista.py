import os, sys
from PySide6.QtCore import Qt, Signal, QSize, QRect
from PySide6.QtGui import QFont, QPainter, QPen, QColor, QPainterPath, QPixmap, QImage
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
                               QListWidget, QListWidgetItem, QProgressBar, QToolButton, QSizePolicy)

NEGRO, PANEL, BORDE = "#0a0a0a", "#111111", "#262626"
TEXTO, GRIS, ROJO, VERDE = "#eaeaea", "#8a8a8a", "#e03b3b", "#39c46b"

def _base():
    for b in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(sys.executable))):
        if os.path.isdir(os.path.join(b, "recursos")):
            return b
    return os.path.dirname(os.path.abspath(__file__))

BASE = _base()
RECURSOS = os.path.join(BASE, "recursos")

def _buscar(*nombres):
    for n in nombres:
        r = os.path.join(RECURSOS, n)
        if os.path.exists(r):
            return r
    return None

RUTA_LOGO = _buscar("logo.png", "logo.jpg", "logo.jpeg", "logo.webp", "logo.bmp")
RUTA_ICONO = _buscar("icono.ico", "icono.png", "logo.png")

def _sin_fondo(ruta, tam=420):
    if not ruta:
        return None
    img = QImage(ruta)
    if img.isNull():
        return None
    img = img.scaled(tam, tam, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    img = img.convertToFormat(QImage.Format_ARGB32)
    fondo = img.pixelColor(0, 0)
    for y in range(img.height()):
        for x in range(img.width()):
            c = img.pixelColor(x, y)
            if abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue()) < 46:
                c.setAlpha(0)
                img.setPixelColor(x, y, c)
    return QPixmap.fromImage(img)

LIMPIADO = None

def logo_limpio():
    global LIMPIADO
    if LIMPIADO is None:
        LIMPIADO = _sin_fondo(RUTA_LOGO) or QPixmap()
    return LIMPIADO

class Titulo(QWidget):
    def __init__(self, texto):
        super().__init__()
        self.texto = texto
        self.setMinimumHeight(58)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(700, 58)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        f = QFont("Bahnschrift SemiBold Condensed", 31, QFont.Bold)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 2.0); p.setFont(f)
        ruta = QPainterPath(); ruta.addText(4, 42, f, self.texto)
        p.setPen(QPen(QColor(TEXTO), 1.5)); p.setBrush(QColor("#0d0d0d")); p.drawPath(ruta)
        p.end()

class Marca(QWidget):
    def __init__(self, padre):
        super().__init__(padre)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, _):
        pix = logo_limpio()
        if pix.isNull():
            return
        p = QPainter(self); p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(0.10)
        lado = max(min(self.width(), self.height()) - 40, 80)
        img = pix.scaled(lado, lado, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        p.drawPixmap((self.width() - img.width()) // 2, (self.height() - img.height()) // 2, img)
        p.end()

class Ventana(QWidget):
    senal_conectar = Signal()
    senal_extraer = Signal()
    senal_detener = Signal()
    senal_guardar = Signal()
    senal_copiar = Signal()
    senal_licencia = Signal()
    senal_refrescar = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Extractor By JSC0D3R")
        if RUTA_ICONO:
            self.setWindowIcon(QPixmap(RUTA_ICONO))
        self.resize(1160, 680)
        self.setStyleSheet(f"""
            QWidget {{ background:{NEGRO}; color:{TEXTO}; font-family:'Segoe UI'; font-size:12px; }}
            QFrame#panel, QFrame#lista {{ background:{PANEL}; border:1px solid {BORDE}; border-radius:8px; }}
            QToolButton {{ background:#f2f2f2; color:#111; border:none; border-radius:3px;
                          font-size:17px; font-weight:700; padding:9px 0; min-width:56px; }}
            QToolButton:hover {{ background:#ffffff; }}
            QToolButton:pressed {{ background:#cfcfcf; }}
            QPushButton#principal {{ background:#1a1a1a; border:1px solid #333; border-radius:4px;
                                    padding:10px 20px; letter-spacing:1px; font-size:11px; }}
            QPushButton#principal:hover {{ background:#242424; border-color:#555; }}
            QPushButton#hwid {{ background:#1a1a1a; border:1px solid #333; border-radius:4px;
                               padding:6px 14px; font-size:10px; font-weight:600; letter-spacing:1px; }}
            QPushButton#hwid:hover {{ background:#242424; }}
            QLabel#logo {{ background:#151515; border:1px solid #2a2a2a; border-radius:4px; color:#eee; font-size:24px; }}
            QListWidget {{ background:transparent; border:none; font-family:Consolas; font-size:11px; }}
            QListWidget::item {{ padding:3px 6px; border-bottom:1px solid #1a1a1a; }}
            QListWidget::item:selected {{ background:#1e1e1e; }}
            QProgressBar {{ background:#1a1a1a; border:none; border-radius:0px; height:6px; }}
            QProgressBar::chunk {{ background:#d8d8d8; }}
        """)
        self._construir()

    def _construir(self):
        v = QVBoxLayout(self); v.setContentsMargins(16, 12, 16, 8); v.setSpacing(10)

        cab = QHBoxLayout(); cab.setSpacing(14)
        self.logo = QLabel(); self.logo.setObjectName("logo")
        self.logo.setFixedSize(56, 56); self.logo.setAlignment(Qt.AlignCenter)
        pix = logo_limpio()
        if not pix.isNull():
            self.logo.setPixmap(pix.scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.logo.setText("🃏")
        cab.addWidget(self.logo)
        cab.addWidget(Titulo("EXTRACTOR BY JSC0D3R"), 1)

        der = QVBoxLayout(); der.setSpacing(4)
        self.lbl_lic = QLabel("LICENCIA: SIN CONEXIÓN")
        self.lbl_lic.setStyleSheet(f"color:{ROJO}; font-weight:600; font-size:10px;")
        self.lbl_lic.setAlignment(Qt.AlignRight)
        der.addWidget(self.lbl_lic)
        fila = QHBoxLayout(); fila.setSpacing(6)
        self.btn_hwid = QPushButton("HWID"); self.btn_hwid.setObjectName("hwid")
        self.btn_hwid.clicked.connect(self.senal_licencia.emit)
        self.btn_ref = QPushButton("⟳"); self.btn_ref.setObjectName("hwid")
        self.btn_ref.setFixedWidth(40); self.btn_ref.clicked.connect(self.senal_refrescar.emit)
        fila.addWidget(self.btn_hwid); fila.addWidget(self.btn_ref)
        der.addLayout(fila)
        cab.addLayout(der)
        v.addLayout(cab)

        self.lbl_usuario = QLabel("Usuario: No conectado")
        self.lbl_usuario.setStyleSheet(f"color:{TEXTO}; font-weight:600;"); v.addWidget(self.lbl_usuario)

        stats = QFrame(); stats.setObjectName("panel"); hs = QHBoxLayout(stats)
        hs.setContentsMargins(14, 10, 14, 10)
        self.v_stats = {}
        for clave, etiqueta in [("carpeta", "CARPETA ACTUAL"), ("carpetas", "CARPETAS"),
                                ("revisados", "MENSAJES REVISADOS"), ("encontrados", "CORREOS ENCONTRADOS")]:
            caja = QVBoxLayout(); caja.setSpacing(2)
            rot = QLabel(etiqueta); rot.setStyleSheet(f"color:{GRIS}; font-size:10px; font-weight:600;")
            val = QLabel("Esperando..." if clave == "carpeta" else "0 / 0" if clave == "carpetas" else "0")
            val.setStyleSheet("font-size:18px; font-weight:600;")
            caja.addWidget(rot); caja.addWidget(val); self.v_stats[clave] = val
            hs.addLayout(caja, 1)
        v.addWidget(stats)

        barra = QHBoxLayout(); barra.setSpacing(8)
        for glifo, senal, tip in [("🔌", self.senal_conectar, "Conectar (F2)"),
                                  ("▶", self.senal_extraer, "Extraer (F5)"),
                                  ("■", self.senal_detener, "Detener (Esc)"),
                                  ("💾", self.senal_guardar, "Guardar (Ctrl+S)"),
                                  ("📋", self.senal_copiar, "Copiar (Ctrl+C)")]:
            b = QToolButton(); b.setText(glifo); b.setToolTip(tip); b.clicked.connect(senal.emit)
            b.setFixedHeight(40); barra.addWidget(b)
        barra.addSpacing(6)
        self.btn_extraer = QPushButton("✉  EXTRAER OTRO CORREO ELECTRÓNICO")
        self.btn_extraer.setObjectName("principal"); self.btn_extraer.setFixedHeight(40)
        self.btn_extraer.clicked.connect(self.senal_conectar.emit)
        barra.addWidget(self.btn_extraer); barra.addStretch()
        self.lbl_estado = QLabel("Esperando para extraer...")
        self.lbl_estado.setStyleSheet(f"color:{TEXTO}; font-weight:600;")
        barra.addWidget(self.lbl_estado)
        v.addLayout(barra)

        self.marco = QFrame(); self.marco.setObjectName("lista")
        self.agua = Marca(self.marco)
        ml = QVBoxLayout(self.marco); ml.setContentsMargins(1, 1, 1, 1)
        self.lista = QListWidget(); self.lista.viewport().setAutoFillBackground(False)
        ml.addWidget(self.lista); v.addWidget(self.marco, 1)
        self.lista.raise_()

        self.barra = QProgressBar(); self.barra.setTextVisible(False)
        self.barra.setRange(0, 100); self.barra.setValue(0)
        v.addWidget(self.barra)

    def resizeEvent(self, e):
        self.agua.setGeometry(self.marco.rect())
        super().resizeEvent(e)

    def agregar_direccion(self, d):
        texto = (f"{d['direccion'][:40]:<40} {d['origen'][:12]:<12} "
                 f"{d['carpeta'][:16]:<16} {d['asunto'][:36]:<36} {d['fecha']}")
        self.lista.addItem(QListWidgetItem(texto))

    def estado(self, texto, color=TEXTO):
        self.lbl_estado.setText(texto); self.lbl_estado.setStyleSheet(f"color:{color}; font-weight:600;")

    def progreso(self, valor):
        self.barra.setValue(valor)
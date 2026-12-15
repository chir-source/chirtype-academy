# PyInstaller spec: ChirType Academy for Windows (onedir, windowed).
# Build (on Windows):  pyinstaller --noconfirm --clean packaging/windows/typing-academy.spec
# Output: dist/ChirTypeAcademy/ChirTypeAcademy.exe (+ _internal/)
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
WIN = os.path.join(ROOT, "packaging", "windows")

datas = [
    (os.path.join(ROOT, "app", "curriculum", "content"),
     os.path.join("app", "curriculum", "content")),
    (os.path.join(ROOT, "app", "assets"), os.path.join("app", "assets")),
    (os.path.join(ROOT, "LICENSE"), "."),
    (os.path.join(ROOT, "README.md"), "."),
    (os.path.join(ROOT, "USER_MANUAL.md"), "."),
    (os.path.join(WIN, "README-WINDOWS.txt"), "."),
]

# The app uses QtCore/QtGui/QtWidgets only. Sound on Windows uses
# winsound, so QtMultimedia (and its codecs) is excluded on purpose,
# as are QML/Quick/WebEngine and other unused Qt modules.
excludes = [
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebChannel", "PySide6.QtNetwork", "PySide6.QtSql",
    "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtPositioning",
    "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtTest",
    "PySide6.QtXml", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.Qt3DCore", "tkinter", "pytest",
]

a = Analysis(
    [os.path.join(WIN, "launcher.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

# Drop heavy unused Qt binaries if a hook pulled them in anyway.
_DROP = ("Qt6WebEngine", "Qt6Quick", "Qt6Qml", "Qt6Multimedia",
         "Qt6Pdf", "Qt6Charts", "Qt6DataVisualization", "Qt6_3D",
         "opengl32sw")
a.binaries = [b for b in a.binaries
              if not any(part in os.path.basename(b[0]) for part in _DROP)]
a.datas = [d for d in a.datas
           if "translations" not in d[0].replace("\\", "/")
           or d[0].replace("\\", "/").endswith("qtbase_en.qm")]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ChirTypeAcademy",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(WIN, "typing-academy.ico"),
    version=os.path.join(WIN, "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ChirTypeAcademy",
)

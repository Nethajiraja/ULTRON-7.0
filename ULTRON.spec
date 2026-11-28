
# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

datas = [('assets', 'assets')]
binaries = []
hiddenimports = [
    'pyttsx3.drivers',
    'pyttsx3.drivers.sapi5',
    'comtypes',
    'comtypes.client',
    'comtypes.stream',
    'comtypes.gen.SpeechLib',
    'pythoncom',
    'pywintypes',
    'win32com',
    'win32com.client',
    'PIL._tkinter_finder',
    'sounddevice',
    '_sounddevice_data',
    'speech_recognition',
    'groq',
    'requests',
    'psutil',
    'dotenv',
]

for pkg in ('customtkinter', 'speech_recognition', 'PIL'):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

datas += collect_data_files('_sounddevice_data')
hiddenimports += [
    m for m in collect_submodules('comtypes')
    if not m.startswith('comtypes.test')
]

excludes = [
    'torch',
    'torchaudio',
    'torchvision',
    'sympy',
    'matplotlib',
    'scipy',
    'sklearn',
    'onnx',
    'onnxruntime',
    'openwakeword',
    'wakeword_trainer',
    'tavily',
    'openai',
    'IPython',
    'pytest',
]

a = Analysis(
    ['launcher.py'],
    pathex=['.'],
    binaries=binaries,
    datas=datas,
    hiddenimports=list(dict.fromkeys(hiddenimports)),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ULTRON',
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
    icon='assets/ultron.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='ULTRON_7.0',
)

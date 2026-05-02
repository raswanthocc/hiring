# nimblehire.spec
import spacy, os

# Path to the spacy model data
spacy_en_path = "/Users/raswanthappu/Library/Python/3.9/lib/python/site-packages/en_core_web_sm"

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=[
        (spacy_en_path, "en_core_web_sm"),  # Bundle the SpaCy model
        ('serviceAccountKey.json', '.'),      # Bundle the Firebase Key
    ],
    hiddenimports=[
        'spacy', 'en_core_web_sm',
        'imapclient', 'IMAPClient', 'imapclient.imapclient',
        'docx', 'pypdf',
        'smtplib', 'email',
        'dotenv',
        'PySide6.QtWidgets', 'PySide6.QtCore', 'PySide6.QtGui',
        'firebase_admin', 'firebase_admin.firestore',
        'google.cloud.firestore', 'google.cloud.firestore_v1', 
        'google.cloud.firestore_v1.services.firestore.client',
        'google.cloud.firestore_v1.gapic',
        'google.auth', 'google.auth.transport.requests',
        'grpc', 'grpc._cython.cygrpc',
        'google.api_core', 'google.api_core.operations_v1', 'google.api_core.grpc_helpers'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PySide6.QtWebEngineWidgets'],   # Exclude Chromium
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='NimbleHire',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,    # No terminal window
    icon=None,        
)

coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False, upx=True,
    upx_exclude=[],
    name='NimbleHire',
)

app = BUNDLE(
    coll,
    name='NimbleHire.app',
    icon=None,         
    bundle_identifier='com.nimblehire.app',
    info_plist={
        'NSPrincipalClass': 'NSApplication',
        'NSAppleScriptEnabled': False,
        'CFBundleDocumentTypes': [],
        'CFBundleShortVersionString': '1.0.0',
    },
)

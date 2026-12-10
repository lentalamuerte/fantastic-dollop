#define MiApp "Extractor JSC0D3R"
#define MiVersion "1.0.0"

[Setup]
AppId={{8F3A1C64-27B4-4D19-9E55-A1C0D3R00001}
AppName={#MiApp}
AppVersion={#MiVersion}
AppPublisher=JSC0D3R
DefaultDirName={autopf}\Extractor JSC0D3R
DefaultGroupName={#MiApp}
OutputBaseFilename=Instalador_ExtractorJSC0D3R_{#MiVersion}
SetupIconFile=recursos\icono.ico
UninstallDisplayIcon={app}\ExtractorJSC0D3R.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
MinVersion=10.0
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\ExtractorJSC0D3R\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MiApp}"; Filename: "{app}\ExtractorJSC0D3R.exe"
Name: "{autodesktop}\{#MiApp}"; Filename: "{app}\ExtractorJSC0D3R.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ExtractorJSC0D3R.exe"; Description: "Abrir {#MiApp}"; Flags: nowait postinstall skipifsilent
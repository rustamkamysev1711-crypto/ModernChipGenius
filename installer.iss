[Setup]
AppName=Modern ChipGenius
AppVersion=3.0.0
AppPublisher=ModernChipGenius Project
DefaultDirName={autopf}\ModernChipGenius
DefaultGroupName=Modern ChipGenius
AllowNoIcons=yes
OutputDir=Output
OutputBaseFilename=ModernChipGenius_Setup_v3.0
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
WizardStyle=modern

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
[Setup]
AppName=Modern ChipGenius
AppVersion=5.0.0
AppPublisher=ModernChipGenius Project
DefaultDirName={autopf}\ModernChipGenius
DefaultGroupName=Modern ChipGenius
AllowNoIcons=yes
OutputDir=Output
OutputBaseFilename=ModernChipGenius_Setup_v5.0
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\ModernChipGenius\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}"; Permissions: users-modify

[Icons]
Name: "{group}\Modern ChipGenius"; Filename: "{app}\ModernChipGenius.exe"
Name: "{group}\{cm:UninstallProgram,Modern ChipGenius}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Modern ChipGenius"; Filename: "{app}\ModernChipGenius.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ModernChipGenius.exe"; Description: "{cm:LaunchProgram,Modern ChipGenius}"; Flags: nowait postinstall skipifsilent

[Dirs]
Name: "{app}"; Permissions: users-modify

[Icons]
Name: "{group}\Modern ChipGenius"; Filename: "{app}\ModernChipGenius.exe"
Name: "{group}\{cm:UninstallProgram,Modern ChipGenius}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Modern ChipGenius"; Filename: "{app}\ModernChipGenius.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ModernChipGenius.exe"; Description: "{cm:LaunchProgram,Modern ChipGenius}"; Flags: nowait postinstall skipifsilent

; SPDX-License-Identifier: Apache-2.0
; Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
; Official Inno Setup 6 installer script for MCNX v1.1.2

#define MyAppName "MCNX"
#ifndef MyAppVersion
  #define MyAppVersion "1.1.2"
#endif
#define MyAppPublisher "istefanexo"
#define MyAppURL "https://github.com/istefanexo/MCNX"
#define MyAppExeName "MCNX.exe"

[Setup]
AppId={{8E9F4D1A-2B74-4E53-9C8A-5C6D2E7F1A01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
AppComments=MCNX - Minecraft: Java Edition + Bedrock (Vanilla)
AppContact=https://github.com/istefanexo
AppCopyright=Copyright (c) 2026 {#MyAppPublisher} ({#MyAppURL}) — Apache License 2.0
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
InfoAfterFile=..\NOTICE
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\release
OutputBaseFilename=MCNX-Setup-{#MyAppVersion}
SetupIconFile=..\mcnx.ico
WizardImageFile=mcnx_wizard.bmp
WizardSmallImageFile=mcnx_wizard_small.bmp
WizardStyle=modern
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2/max
SolidCompression=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}
VersionInfoVersion=1.1.2.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=Copyright (c) 2026 {#MyAppPublisher}

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
brazilianportuguese.VisitGitHub=Visitar o GitHub do MCNX (opcional)
english.VisitGitHub=Visit MCNX on GitHub (optional)

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\NOTICE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.pt-BR.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "MCNX - Minecraft sem launcher"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "MCNX - Minecraft sem launcher"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
Filename: "{#MyAppURL}"; Description: "{cm:VisitGitHub}"; Flags: shellexec postinstall skipifsilent unchecked

[Code]
function IsPtBr: Boolean;
begin
  Result := (Pos('brazil', Lowercase(ActiveLanguage)) > 0) or (Pos('portug', Lowercase(ActiveLanguage)) > 0);
end;

procedure InitializeWizard;
begin
  if IsPtBr then
  begin
    WizardForm.WelcomeLabel1.Caption := 'Bem-vindo ao MCNX';
    WizardForm.WelcomeLabel2.Caption :=
      'O launcher leve para Minecraft: Java Edition e Bedrock (Vanilla).' + #13#10 + #13#10 +
      'Clique em Avançar para instalar o MCNX. Em poucos segundos está tudo pronto.';
  end
  else
  begin
    WizardForm.WelcomeLabel1.Caption := 'Welcome to MCNX';
    WizardForm.WelcomeLabel2.Caption :=
      'The lightweight launcher for Minecraft: Java Edition and Bedrock (Vanilla).' + #13#10 + #13#10 +
      'Click Next to install MCNX. It only takes a few seconds.';
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then
  begin
    if IsPtBr then
    begin
      WizardForm.FinishedHeadingLabel.Caption := 'MCNX instalado com sucesso';
      WizardForm.FinishedLabel.Caption :=
        'Tudo pronto! Abra o MCNX pelo atalho criado e escolha sua versão ou a aba Bedrock (Vanilla).';
    end
    else
    begin
      WizardForm.FinishedHeadingLabel.Caption := 'MCNX installed successfully';
      WizardForm.FinishedLabel.Caption :=
        'All set! Open MCNX from the shortcut and pick your version or the Bedrock (Vanilla) tab.';
    end;
  end;
end;

; -- 腐蚀防护系统质量等级评价 安装包脚本 --
; 1. 保存此文件为 setup.iss，放在项目根目录
; 2. 用 Inno Setup Compiler 打开，按 F9 编译
; 3. 输出在 installer/ 目录

#define MyAppName "腐蚀防护系统质量等级评价"
#define MyAppVersion "0.0.0"
#define MyAppPublisher "成渝特检"
#define MyAppURL "https://github.com/Gyow450/corrosion-protection-system-calculation"
#define MyAppExeName "CPSCEval.exe"    ; ← 关键：必须与实际编译的 exe 文件名一致

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; 安装目录
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=no

; 输出设置
OutputDir=installer
OutputBaseFilename=腐蚀防护系统质量等级评价_Setup_v{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

; 版本信息（右键安装包 → 属性 → 详细信息）
VersionInfoCompany={#MyAppPublisher}
VersionInfoProductName={#MyAppName}
VersionInfoVersion=0.0.0.0

; 权限（推荐：所有用户安装，需管理员权限）
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
;ArchitecturesInstallIn64BitMode=x64compatible   ; ← 修正：避免 x64 警告

; 如果有图标文件，取消注释下面这行
; SetupIconFile=icon.ico

[Languages]
;Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
; 如果编译时提示找不到 ChineseSimplified.isl，就注释掉上面这行，使用默认英文界面

[Files]
; 主程序及所有依赖（递归包含子目录）
Source: "dist\main.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; 开始菜单快捷方式
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"

; 桌面快捷方式（可选，由用户勾选）
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式(&D)"; GroupDescription: "附加任务:"

[Run]
; 安装完成后可选"立即运行"
Filename: "{app}\{#MyAppExeName}"; Description: "立即运行(&R)"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 卸载时删除用户数据（如果 JSON 是用户配置且放在安装目录，建议注释掉这行保留用户数据）
; Type: files; Name: "{app}\19285-2026.json"
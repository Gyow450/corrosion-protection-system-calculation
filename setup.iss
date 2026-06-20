; -- 腐蚀系统评价 安装包脚本 --
; 1. 保存此文件为 setup.iss，放在项目根目录
; 2. 用 Inno Setup Compiler 打开，按 F9 编译
; 3. 输出在 installer/ 目录

[Setup]
; 基本信息
AppName=腐蚀系统评价
AppVersion=0.0.0
AppPublisher=成渝特检
AppPublisherURL=https://github.com/Gyow450/corrosion-protection-system-calculation


; 安装目录
DefaultDirName={autopf}\腐蚀系统评价
DefaultGroupName=腐蚀系统评价
DisableProgramGroupPage=no

; 输出设置
OutputDir=installer
OutputBaseFilename=腐蚀系统评价_Setup_v0.0.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

; 版本信息（右键安装包 → 属性 → 详细信息）
VersionInfoCompany=成渝特检
VersionInfoProductName=腐蚀系统评价
VersionInfoVersion=0.0.0.0

; 权限（推荐：所有用户安装，需管理员权限）
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

;[Languages]
;Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
; 主程序及所有依赖（递归包含子目录）
Source: "dist\main.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; 开始菜单快捷方式
Name: "{group}\腐蚀系统评价"; Filename: "{app}\腐蚀系统评价.exe"
Name: "{group}\卸载 腐蚀系统评价"; Filename: "{uninstallexe}"

; 桌面快捷方式（可选，由用户勾选）
Name: "{autodesktop}\腐蚀系统评价"; Filename: "{app}\腐蚀系统评价.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式(&D)"; GroupDescription: "附加任务:"

[Run]
; 安装完成后可选"立即运行"
Filename: "{app}\腐蚀系统评价.exe"; Description: "立即运行 MyTool(&R)"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 卸载时删除用户数据（如果 JSON 是用户配置且放在安装目录，建议注释掉这行保留用户数据）
; Type: files; Name: "{app}\19285-2026.json"
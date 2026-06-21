import subprocess
import sys
import shutil
import os

APP_NAME = "CPSCEval"
DISPLAY_NAME = "腐蚀防护系统质量等级评价"
ENTRY = "main.py"
JSON_FILE = "19285-2026.json"
ICON_FILE = "icon.ico"  # 如果有图标文件；没有就删掉这行和下面引用

def clean():
    """清理旧的编译产物"""
    # dist/ 目录内所有内容（Nuitka 输出目录）
    paths = [
        "dist",
        # 根目录下的残留（如果之前没加 --output-dir 编译过）
        "main.build",
        "main.dist",
        "main.exe",
        "main.onefile-build",
        f"{APP_NAME}.build",
        f"{APP_NAME}.dist",
        f"{APP_NAME}.exe",
        f"{APP_NAME}.onefile-build",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                if os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    os.remove(p)
            except Exception as e:
                print(f"[!] 清理 {p} 失败: {e}")
    print("[√] 已清理旧产物")

def build():
    """执行 Nuitka 编译"""
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",
        "--windows-console-mode=disable",
        "--enable-plugin=pyside6",
        f"--include-data-files={JSON_FILE}={JSON_FILE}",
        "--output-dir=dist",
        f"--output-filename={APP_NAME}",
        "--remove-output",
        "--windows-company-name=成渝特检",
        f"--windows-product-name={DISPLAY_NAME}",
        "--windows-file-version=1.0.0.0",
        "--jobs=0",                     # 自动检测 CPU 核心数并行编译
        ENTRY,
    ]
    
    # 如果有图标文件就加上
    if os.path.exists(ICON_FILE):
        cmd.insert(-1, f"--windows-icon-from-ico={ICON_FILE}")
    
    print(f"[→] 开始构建 {DISPLAY_NAME}...")
    result = subprocess.run(cmd, check=True)
    print(f"[√] 构建完成: dist\\main.dist\\{APP_NAME}.exe")

if __name__ == "__main__":
    clean()
    build()
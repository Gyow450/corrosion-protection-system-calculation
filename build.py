import subprocess
import sys
import shutil
import os

APP_NAME = "腐蚀防护系统质量等级评价"          # 修改为你的程序名
ENTRY = "main.py"            # 入口文件
JSON_FILE = "19285-2026.json"  # 数据文件

def clean():
    """清理旧的编译产物"""
    paths = [
        "dist",
        "main.build",
        "main.dist",
        "main.exe",
        "main.onefile-build",
    ]
    for p in paths:
        if os.path.exists(p):
            if os.path.isdir(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
    print("[√] 已清理旧产物")

def build():
    """执行 Nuitka 编译"""
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",
        # "--onefile",
        "--windows-disable-console",
        "--enable-plugin=pyside6",
        f"--include-data-files={JSON_FILE}={JSON_FILE}",
        "--output-dir=dist",
        f"--output-filename={APP_NAME}",
        "--remove-output",
        "--windows-company-name=成渝特检",  # 修改为你的公司/组织名
        f"--windows-product-name={APP_NAME}",
        "--windows-file-version=0.0.0.0",
        ENTRY,
    ]
    
    print(f"[→] 开始构建 {APP_NAME}...")
    subprocess.run(cmd, check=True)
    print(f"[√] 构建完成: dist/{APP_NAME}.exe")

if __name__ == "__main__":
    clean()
    build()
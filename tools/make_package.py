"""打包可直接安装的发行版。

GitHub 自动生成的 source code 包含 Docs / tests / conftest.py 等开发脚手架，
装插件的人一样都用不上。这里只挑运行时真正需要的文件，压成一个解压即用的包。

用法：
    python tools/make_package.py [输出目录]      # 默认输出到 dist/
产物：
    <输出目录>/maya-stair-generator-<版本>.zip
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from stair_generator import __version__

# 运行时必需的条目；其余（Docs / tests / conftest.py / .gitignore）一律不进包
INCLUDE = ("install.mel", "LICENSE", "icons", "plug-ins", "scripts")

SKIP_DIRS = {"__pycache__", ".pytest_cache"}
SKIP_SUFFIXES = (".pyc", ".pyo")

INSTALL_NOTE = """# 楼梯生成器 v%s —— 安装说明

## 安装

1. 把这个文件夹解压到任意位置（**路径可以含空格**，已实测）。
2. 把里面的 `install.mel` 用鼠标**拖进 Maya 视口**。
3. 看到「安装完成」对话框即可，当前 shelf 会多出一个台阶图标按钮。

安装采用 Maya 的模块描述文件（`.mod`）指向这个文件夹，**不会复制文件**。
所以**解压后请不要移动或删除本文件夹**，否则重启 Maya 后插件会找不到。

## 使用

点 shelf 上的 `stairGen` 按钮打开面板 → 「创建楼梯」→ 选梯型、调参数 → 「烘焙定型」转为普通模型。

面板标题栏右上角的 `EN` 按钮可切换中英文界面。

## 卸载

1. 删除 `<我的文档>/maya/modules/stairGenerator.mod`
2. 删除 shelf 上的 stairGen 按钮
3. 删除本文件夹

## 环境

Maya 2026（Python 3 / PySide6）。

许可证见 LICENSE（MIT）。
""" % __version__


def _files_under(path):
    """遍历目录，跳过缓存目录与编译产物"""
    for base, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            if not name.endswith(SKIP_SUFFIXES):
                yield os.path.join(base, name)


def build(out_dir):
    stem = "maya-stair-generator-%s" % __version__
    os.makedirs(out_dir, exist_ok=True)
    zip_path = os.path.join(out_dir, stem + ".zip")

    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for entry in INCLUDE:
            src = os.path.join(ROOT, entry)
            if not os.path.exists(src):
                raise SystemExit("缺少条目：%s" % src)
            paths = [src] if os.path.isfile(src) else list(_files_under(src))
            for path in paths:
                # 包内统一带一层顶层目录，解压出来不会散落一地
                arc = os.path.join(stem, os.path.relpath(path, ROOT))
                z.write(path, arc.replace("\\", "/"))
                count += 1
        z.writestr(stem + "/安装说明.md", INSTALL_NOTE)
        count += 1

    size = os.path.getsize(zip_path)
    print("已打包 %d 个文件 -> %s（%.1f KB）" % (count, zip_path, size / 1024.0))
    return zip_path


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist"))

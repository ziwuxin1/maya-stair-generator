"""安装逻辑：.mod 模块文件（重启持久化）+ 当前会话立即可用 + shelf 按钮"""
import os

import maya.cmds as cmds

from . import shelf


def install(source_dir):
    source_dir = source_dir.replace("\\", "/").rstrip("/")
    # 1) 模块描述文件：重启后 plug-ins/scripts/icons 自动入路径
    mod_dir = os.path.join(cmds.internalVar(userAppDir=True), "modules")
    if not os.path.isdir(mod_dir):
        os.makedirs(mod_dir)
    with open(os.path.join(mod_dir, "stairGenerator.mod"), "w", encoding="utf-8") as f:
        f.write("+ stairGenerator 1.0 %s\n" % source_dir)
    # 2) 当前会话：加载插件（scripts 路径由 install.mel 注入）
    plugin = source_dir + "/plug-ins/stairGeneratorPlugin.py"
    loaded = cmds.pluginInfo("stairGeneratorPlugin", query=True, loaded=True) \
        if cmds.pluginInfo("stairGeneratorPlugin", query=True, exists=True) else False
    if not loaded:
        cmds.loadPlugin(plugin)
    # 3) shelf 按钮
    shelf.create_button(source_dir + "/icons")
    cmds.confirmDialog(title="楼梯生成器", button=["好"],
                       message="安装完成！点击 shelf 上的 stairGen 按钮开始。")

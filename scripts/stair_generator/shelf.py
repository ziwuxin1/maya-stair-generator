"""shelf 按钮：放在当前选中的 shelf 页上，重复安装先清旧按钮"""
import maya.cmds as cmds
import maya.mel as mel

BUTTON_LABEL = "stairGen"
COMMAND = "import stair_generator.ui.panel as _sp\n_sp.show()"


def create_button(icon_dir=""):
    shelf = mel.eval("tabLayout -q -selectTab $gShelfTopLevel")
    for b in cmds.shelfLayout(shelf, query=True, childArray=True) or []:
        if cmds.shelfButton(b, query=True, exists=True) and \
                cmds.shelfButton(b, query=True, label=True) == BUTTON_LABEL:
            cmds.deleteUI(b)
    icon = (icon_dir.rstrip("/") + "/stairGen.png") if icon_dir else "commandButton.png"
    cmds.shelfButton(parent=shelf, label=BUTTON_LABEL, annotation="打开楼梯生成器面板",
                     image=icon, image1=icon, sourceType="python", command=COMMAND)

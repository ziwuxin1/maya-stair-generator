"""插件入口：注册 stairGenerator 节点 + stairGenCreate 命令。"""
import maya.api.OpenMaya as om

maya_useNewAPI = True


def initializePlugin(obj):
    from stair_generator.create_cmd import StairGenCreateCmd
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj, "MAXs", "1.0", "Any")
    plugin.registerNode(StairGeneratorNode.TYPE_NAME, StairGeneratorNode.TYPE_ID,
                        StairGeneratorNode.creator, StairGeneratorNode.initialize)
    plugin.registerCommand(StairGenCreateCmd.NAME, StairGenCreateCmd.creator)


def uninitializePlugin(obj):
    from stair_generator.create_cmd import StairGenCreateCmd
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj)
    plugin.deregisterCommand(StairGenCreateCmd.NAME)
    plugin.deregisterNode(StairGeneratorNode.TYPE_ID)

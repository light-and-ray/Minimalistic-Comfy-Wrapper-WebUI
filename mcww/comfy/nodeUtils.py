from dataclasses import dataclass
from mcww.comfy.comfyFile import ComfyFile
import json, requests, os, threading
from gradio.data_classes import ImageData
from gradio.components.video import VideoData
from gradio import FileData
from mcww import opts
from mcww.utils import (DataType, read_string_from_file, save_string_to_file, saveLogError,
    isImageExtension, isAudioExtension, isVideoExtension,
)
from mcww.comfy.comfyFile import ComfyFile, getUploadedComfyFile
from mcww.comfy.comfyUtils import isComfyIsNotAvailable, getHttpComfyPathUrl


@dataclass
class Field:
    name: str
    type: DataType
    defaultValue: str


def isInputOptional(classType: str, inputKey: str) -> bool:
    if '.' in inputKey:
        inputKey = inputKey.split('.')[0]
    inOptional = inputKey in objectInfo()[classType]["input"].get("optional", {})
    if inOptional:
        return True
    requiredInput = objectInfo()[classType]["input"].get("required", {}).get(inputKey, None)
    if isinstance(requiredInput, list) and len(requiredInput) >= 2:
        inputValue = requiredInput[1]
        if isinstance(inputValue, dict) and "lazy" in inputValue:
            return inputValue["lazy"]
    return False


def nullifyLinks(workflow: dict, deleteNodeIndex: int) -> None:
    for nodeIndex, node in workflow.items():
        for inputKey in node["inputs"]:
            if (isinstance(node["inputs"][inputKey], list)
                    and node["inputs"][inputKey]
                    and node["inputs"][inputKey][0] == str(deleteNodeIndex)
            ):
                if not isInputOptional(node["class_type"], inputKey):
                    nullifyLinks(workflow, nodeIndex)
                node["inputs"][inputKey] = None


def toGradioPayload(obj):
    if isinstance(obj, dict) and "mime_type" in obj and "path" in obj:
        if obj["mime_type"].startswith("image") or isImageExtension(obj["url"]):
            return ImageData.from_json(obj)
        if obj["mime_type"].startswith("audio") or isAudioExtension(obj["url"]):
            return FileData.from_json(obj)
        if obj["mime_type"].startswith("video") or isVideoExtension(obj["url"]):
            return VideoData(video=FileData.from_json(obj))
    if isinstance(obj, dict) and "video" in obj and "path" in obj["video"]:
        return VideoData.from_json(obj)
    return obj


def injectValueToNode(nodeIndex: int, field: Field, value, workflow: dict) -> None:
    if isinstance(value, ImageData):
        if value.path:
            value = getUploadedComfyFile(value.path).filename
        else:
            value = value.orig_name
    elif isinstance(value, VideoData):
        if value.video.path:
            value = getUploadedComfyFile(value.video.path).filename
    elif isinstance(value, ComfyFile):
        value = value.filename
    elif isinstance(value, FileData):
        value = getUploadedComfyFile(value.path).filename
    elif isinstance(value, dict):
        print("*** dict detected in injectValueToNode:", value)

    workflow[nodeIndex]["inputs"][field.name] = value
    if value is None:
        nullifyLinks(workflow, nodeIndex)


_OBJECT_INFO: dict|None = None
def objectInfo():
    _object_info_backup_path = os.path.join(opts.STORAGE_DIRECTORY, "object_info_backup.json")
    global _OBJECT_INFO
    if _OBJECT_INFO is None:
        try:
            url = getHttpComfyPathUrl("/object_info")
            response = requests.get(url, timeout=opts.REQUESTS_TIMEOUT_NORMAL)
            response.raise_for_status()
            _OBJECT_INFO = response.json()
            if not _OBJECT_INFO:
                raise Exception("Empty response")
            save_string_to_file(json.dumps(_OBJECT_INFO, indent=2), _object_info_backup_path)
        except Exception as e:
            if not isComfyIsNotAvailable(e):
                saveLogError(e, "Error on object info download")
            if os.path.exists(_object_info_backup_path):
                print("*** object info has been loaded from backup")
                _OBJECT_INFO = json.loads(read_string_from_file(_object_info_backup_path))
                def voidTmpObjectInfo():
                    global _OBJECT_INFO
                    _OBJECT_INFO = None
                timer = threading.Timer(10.0, voidTmpObjectInfo)
                timer.start()
            else:
                raise Exception(f"Unable to download object info, and backup doesn't exist") from None
    return _OBJECT_INFO


def _getMediaDefault(value: str):
    if value:
        filename = value
        subfolder = ""
        if '/' in value:
            filename = value.split('/')[-1]
            subfolder = value.removesuffix(filename)
        return ComfyFile(filename, subfolder, "input")


def _getElementFields(apiNode: dict, isInput: bool) -> list[Field]:
    fields = list[Field]()

    classInfo = objectInfo()[apiNode["class_type"]]
    for inputsDict in (classInfo["input"].get("required", {}), classInfo["input"].get("optional", {})):
        for input, inputInfo in inputsDict.items():
            if isinstance(inputInfo, list) and len(inputInfo) > 0:
                if isinstance(inputInfo[0], str) and inputInfo[0] != "COMBO":
                    if inputInfo[0] == "STRING":
                        type = DataType.STRING
                        if apiNode["class_type"] == 'SaveSVGNode':
                            type = DataType.IMAGE
                    elif inputInfo[0] == "INT":
                        type = DataType.INT
                    elif inputInfo[0] == "FLOAT":
                        type = DataType.FLOAT
                    elif inputInfo[0] == "BOOLEAN":
                        type = DataType.BOOLEAN
                    elif not isInput and inputInfo[0] == "IMAGE":
                        type = DataType.IMAGE
                    elif not isInput and inputInfo[0] == "VIDEO":
                        type = DataType.VIDEO
                    elif not isInput and inputInfo[0] == "AUDIO":
                        type = DataType.AUDIO
                    elif not isInput and inputInfo[0] == "*":
                        type = DataType.STRING
                    else:
                        continue
                    default = apiNode["inputs"].get(input, None)
                    if default is not None or not isInput:
                        fields.append(Field(input, type, default))

                elif isinstance(inputInfo[0], str) and inputInfo[0] == "COMBO":
                    # new dropdown
                    if len(inputInfo) > 1 and isinstance(inputInfo[1], dict):
                        comboDict = inputInfo[1]
                        if isInput:
                            type = None
                            if comboDict.get("video_upload", False):
                                type = DataType.VIDEO
                            if comboDict.get("image_upload", False):
                                type = DataType.IMAGE
                            if comboDict.get("audio_upload", False):
                                type = DataType.AUDIO
                            if type:
                                default = _getMediaDefault(apiNode["inputs"].get(input, None))
                                fields.append(Field(input, type, default))

                elif isinstance(inputInfo[0], list):
                    # old dropdown
                    if isInput and input in ("file", "image"): # upload widgets
                        default = _getMediaDefault(apiNode["inputs"].get(input, None))
                        if default and default.getDataType() == DataType.IMAGE:
                            type = DataType.IMAGE
                        else:
                            if input == "image":
                                type = DataType.IMAGE
                            else:
                                type = DataType.VIDEO
                        fields.append(Field(input, type, default))
    return fields


def getElementField(apiNode: dict, isInput: bool) -> Field:
    if apiNode.get("note_value", None) is not None:
        return Field("note value", DataType.NOTE, apiNode["note_value"])
    fields = _getElementFields(apiNode, isInput)
    if not fields:
        return None
    priorityTypes = [DataType.IMAGE, DataType.VIDEO, DataType.AUDIO, DataType.STRING, DataType.BOOLEAN]
    for priorityType in priorityTypes:
        for field in fields:
            if field.type == priorityType:
                return field
    return fields[0]


def _getInputNodes(node: dict) -> list[str]:
    inputNodes = list[str]()
    for input in node["inputs"].values():
        if isinstance(input, list) and len(input) == 2 and isinstance(input[0], str):
            inputNodes.append(input[0])
    return inputNodes


def removeInactiveNodes(workflow: dict[str, dict], initActiveNodes: list[str]) -> None:
    activeNode = set[str]()
    nodes = list(workflow.keys())

    def recursiveAddActiveNodes(node: str):
        if node not in workflow: return
        activeNode.add(node)
        for inputNode in _getInputNodes(workflow[node]):
            recursiveAddActiveNodes(inputNode)

    for elementIndex in initActiveNodes:
        recursiveAddActiveNodes(elementIndex)

    for node in nodes:
        if node in activeNode: continue
        del workflow[node]


def removeNodesFromWorkflow(workflow: dict[str, dict], nodesToRemove: set[str]):
    for nodeToRemove in nodesToRemove:
        del workflow[nodeToRemove]


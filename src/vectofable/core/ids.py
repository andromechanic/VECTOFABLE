"""Generate stable IDs without depending on content or platform."""


def scene_id(index: int) -> str:
    return f"scene-{index + 1}"


def element_id(scene_index: int, element_index: int) -> str:
    return f"{scene_id(scene_index)}-element-{element_index + 1}"

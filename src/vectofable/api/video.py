"""Video authoring entry point."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from ..core.compiler import SceneSource, compile_video
from ..core.config import RenderConfig, ThemeName
from ..core.errors import ValidationError
from ..core.time import seconds
from ..ir import SceneIR
from .scene import Scene


class Video:
    """Compose ordered, timed scenes and compile them to renderer input."""

    def __init__(
        self,
        title: str,
        config: RenderConfig | None = None,
        *,
        theme: ThemeName | None = None,
        project_root: str | Path | None = None,
    ) -> None:
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("A video needs a nonempty title.")
        self.title = title
        self.project_root = Path(project_root or Path.cwd()).resolve()
        self.config = config or RenderConfig()
        if theme is not None:
            self.config = replace(self.config, theme=theme)
        self._scenes: list[SceneSource] = []
        self._active = False

    @contextmanager
    def scene(
        self,
        name: str,
        duration: float | None = None,
        *,
        background: str | None = None,
        transition: tuple[str, float] | None = None,
    ) -> Iterator[Scene]:
        """Open a scene and commit it when the context exits successfully."""
        if self._active:
            raise ValidationError("A scene is already open on this video.")
        if (
            not isinstance(name, str)
            or not name.strip()
            or any(item.name == name for item in self._scenes)
        ):
            raise ValidationError(
                "Scene names must be nonempty and unique within a video."
            )
        if duration is not None and seconds(duration, "duration") == 0:
            raise ValidationError("A scene must have positive duration.")
        source = SceneSource(name, duration, background, transition)
        scene = Scene(source, len(self._scenes), self.config, self.project_root)
        self._active = True
        try:
            yield scene
            self._scenes.append(source)
        finally:
            scene._open = False
            self._active = False

    def validate(self) -> SceneIR:
        """Compile and validate the authored video."""
        if self._active:
            raise ValidationError("Close the open scene before compiling the video.")
        return compile_video(self.title, self.config, self._scenes)

    def export_ir(self, path: str | Path, *, overwrite: bool = False) -> Path:
        """Write a validated Scene IR JSON file."""
        return self.validate().to_json(path, overwrite=overwrite)

    def render(
        self,
        output: str | Path,
        *,
        quality: str = "standard",
        renderer: str = "auto",
        format: str = "mp4",
        overwrite: bool = False,
        progress: Callable[[str], None] | None = None,
    ) -> Path:
        """Render the compiled video to MP4 or a new PNG sequence directory."""
        from ..render.motion_canvas import render

        if renderer not in ("auto", "motion_canvas"):
            raise ValidationError(f"Unsupported renderer {renderer!r}.")
        return render(
            self.validate(),
            output,
            root=self.project_root,
            quality=quality,
            format=format,
            overwrite=overwrite,
            progress=progress,
        )

    def preview(
        self,
        scene: str | None = None,
        *,
        output: str | Path = "preview.mp4",
        overwrite: bool = False,
    ) -> Path:
        """Render the complete video or a named scene using draft encoding."""
        from ..core.ids import scene_id
        from ..render.motion_canvas import render

        if scene is None:
            return self.render(output, quality="draft", overwrite=overwrite)
        for index, source in enumerate(self._scenes):
            if scene in (source.name, scene_id(index)):
                draft = compile_video(
                    self.title, self.config, [replace(source, transition=None)]
                )
                return render(
                    draft,
                    output,
                    root=self.project_root,
                    quality="draft",
                    overwrite=overwrite,
                )
        raise ValidationError(f"Unknown scene {scene!r}.")

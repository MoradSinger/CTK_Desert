from pathlib import Path
from typing import Literal, Self

import customtkinter as ctk
import numpy as np
from PIL import Image, ImageTk


class ImageAsset:
    """
    Stateful wrapper around PIL.Image.Image.

    By default, keeps an untouched copy of the original image while
    allowing chainable transformations on the current image.

    Set keep_original=False when the original is not needed, reducing
    memory usage to a single working image.
    """

    def __init__(self, source: str | Path | Image.Image,
                 pil_mode: Literal["1", "L", "P", "RGB", "RGBA", "CMYK", "YCbCr", "LAB", "HSV", "I", "F", "LA", "PA"] | None = None,
                 *,
                 keep_original: bool = False,
    ):
        self._keep_original = keep_original

        if isinstance(source, (str, Path)):
            with Image.open(source) as image:
                if pil_mode is not None:
                    image = image.convert(pil_mode)

                image = image.copy()

        elif isinstance(source, Image.Image):
            if pil_mode is not None:
                image = source.convert(pil_mode)
            else:
                image = source.copy()

        else:
            raise TypeError(
                "source must be a path or PIL.Image.Image"
            )

        if keep_original:
            self._original = image
            self._image = image.copy()
        else:
            self._original = None
            self._image = image

        # Normal, non-recolored PhotoImage.
        self._photoimage_cache: ImageTk.PhotoImage | None = None

        # Light/dark recolored PhotoImage pair.
        self._photoimages_cache: dict[
            tuple[str, str],
            tuple[
                ImageTk.PhotoImage,
                ImageTk.PhotoImage,
            ],
        ] = {}

        # CTkImage cache:
        #   (size, light_color, dark_color) -> CTkImage
        #
        # Empty strings are used for the non-recolored case.
        self._ctkimage_cache: dict[
            tuple[tuple[int, int], str, str],
            ctk.CTkImage,
        ] = {}

        # Recolored PIL variants:
        #   normalized_color -> PIL.Image.Image
        self._recolored_cache: dict[
            str,
            Image.Image,
        ] = {}


    @property
    def width(self) -> int:
        """Current image width in pixels."""
        return self._image.width

    @property
    def height(self) -> int:
        """Current image height in pixels."""
        return self._image.height

    @property
    def size(self) -> tuple[int, int]:
        """Current image size as (width, height)."""
        return self._image.size

    @property
    def pil_mode(self) -> str:
        """Current PIL image mode, e.g. RGB or RGBA."""
        return self._image.mode

    @property
    def aspect_ratio(self) -> float:
        """Current width-to-height ratio."""
        return self.width / self.height


    def pil(self) -> Image.Image:
        """
        Return the current PIL image.

        The returned image is the internal image itself. Mutating it
        directly bypasses DsrtImage cache invalidation.
        """
        return self._image

    def original(self) -> Image.Image:
        """
        Return a copy of the untouched original image.

        Raises RuntimeError if keep_original=False.
        """
        if self._original is None:
            raise RuntimeError(
                "Original image is not available because "
                "keep_original=False."
            )

        return self._original.copy()


    def _invalidate_cache(self) -> None:
        """Clear all cached representations and variants."""
        self._photoimage_cache = None
        self._photoimages_cache.clear()
        self._ctkimage_cache.clear()
        self._recolored_cache.clear()

    def reset(self) -> Self:
        """
        Restore the current image to the original.

        Raises RuntimeError if keep_original=False.
        """
        if self._original is None:
            raise RuntimeError(
                "Cannot reset because keep_original=False."
            )

        self._image = self._original.copy()
        self._invalidate_cache()

        return self


    def _recolored(self, color: str) -> Image.Image:
        """
        Return a cached recolored variant of the current image.

        RGB values are replaced with the target color while the
        original alpha channel is preserved.
        """
        cache_key = color.lower()

        if cache_key in self._recolored_cache:
            return self._recolored_cache[cache_key]

        image = self._image.convert("RGBA")
        pixels = np.array(image)

        target_rgb = tuple(
            int(color[index:index + 2], 16)
            for index in (1, 3, 5)
        )

        # Replace RGB while preserving alpha exactly.
        pixels[..., :3] = target_rgb

        recolored = Image.fromarray(pixels, "RGBA")

        self._recolored_cache[cache_key] = recolored

        return recolored


    def resize(self, width: int, height: int, *,
               mode: Literal["exact", "fit", "fill"] = "fill",
               from_original: bool = False,
               resample: Image.Resampling = Image.Resampling.LANCZOS,
    ) -> Self:
        """
        Resize the image and return self.

        mode:
            "exact"
                Resize to exactly width x height.
                May distort the image.

            "fit"
                Preserve aspect ratio.
                The entire image remains visible and fits inside
                the requested dimensions.

            "fill"
                Preserve aspect ratio.
                Fill the requested dimensions exactly and crop
                excess from the center.

        from_original:
            If True, resize directly from the untouched original.

            Requires keep_original=True.

            Useful when repeatedly changing sizes without
            accumulating quality loss from an already-resized image.
        """
        if width <= 0 or height <= 0:
            raise ValueError(
                "width and height must be greater than zero"
            )

        if mode not in {"exact", "fit", "fill"}:
            raise ValueError(
                f"Invalid resize mode: {mode!r}. "
                "Expected 'exact', 'fit', or 'fill'."
            )

        if from_original:
            if self._original is None:
                raise RuntimeError(
                    "Cannot use from_original=True because "
                    "keep_original=False."
                )

            source = self._original
        else:
            source = self._image

        if mode == "exact":
            self._image = source.resize(
                (width, height),
                resample=resample,
            )

        elif mode == "fit":
            scale = min(
                width / source.width,
                height / source.height,
            )

            new_size = (
                max(1, round(source.width * scale)),
                max(1, round(source.height * scale)),
            )

            self._image = source.resize(
                new_size,
                resample=resample,
            )

        else:
            source_ratio = source.width / source.height
            target_ratio = width / height

            if source_ratio > target_ratio:
                new_height = height
                new_width = round(height * source_ratio)
            else:
                new_width = width
                new_height = round(width / source_ratio)

            self._image = source.resize(
                (new_width, new_height),
                resample=resample,
            )

            self.crop(
                width,
                height,
                anchor="center",
            )

        self._invalidate_cache()

        return self

    def crop(self, width: int, height: int, *,
             anchor: Literal["nw", "n", "ne", "w", "center", "e", "sw", "s", "se"] = "center",
    ) -> Self:
        """
        Crop the current image to width x height.

        anchor controls which part of the image is preserved:

            nw      n      ne
            w     center    e
            sw      s      se

        "center" is used by default.

        The crop must fit inside the current image.
        """
        if width <= 0 or height <= 0:
            raise ValueError(
                "width and height must be greater than zero"
            )

        if width > self.width or height > self.height:
            raise ValueError(
                f"Crop size {width}x{height} exceeds "
                f"image size {self.width}x{self.height}"
            )

        anchor_offsets = {
            "nw": (0.0, 0.0),
            "n": (0.5, 0.0),
            "ne": (1.0, 0.0),
            "w": (0.0, 0.5),
            "center": (0.5, 0.5),
            "e": (1.0, 0.5),
            "sw": (0.0, 1.0),
            "s": (0.5, 1.0),
            "se": (1.0, 1.0),
        }

        if anchor not in anchor_offsets:
            raise ValueError(
                f"Invalid crop anchor: {anchor!r}. "
                "Expected one of: "
                "'nw', 'n', 'ne', 'w', 'center', 'e', "
                "'sw', 's', 'se'."
            )

        anchor_x, anchor_y = anchor_offsets[anchor]

        left = round((self.width - width) * anchor_x)
        top = round((self.height - height) * anchor_y)

        self._image = self._image.crop(
            (
                left,
                top,
                left + width,
                top + height,
            )
        )

        self._invalidate_cache()

        return self

    def rotate(self, angle: float, *,
               expand: bool = True,
               resample: Image.Resampling = Image.Resampling.BICUBIC,
    ) -> Self:
        """Rotate the current image by angle degrees."""
        self._image = self._image.rotate(
            angle,
            resample=resample,
            expand=expand,
        )

        self._invalidate_cache()

        return self


    def photoimage(self) -> ImageTk.PhotoImage: #? Tkinter
        """
        Return the current image as a cached PhotoImage.

        No recoloring is performed.
        """
        if self._photoimage_cache is None:
            self._photoimage_cache = ImageTk.PhotoImage(
                self._image
            )

        return self._photoimage_cache

    def photoimages(self, *,
                    color: tuple[str, str],
    ) -> tuple[
        ImageTk.PhotoImage,
        ImageTk.PhotoImage,
    ]:
        """
        Return (light, dark) recolored PhotoImage variants.

        The current DsrtImage image is never modified.
        """
        light_key = color[0].lower()
        dark_key = color[1].lower()

        cache_key = (light_key, dark_key)

        if cache_key not in self._photoimages_cache:
            light_image = self._recolored(color[0])
            dark_image = self._recolored(color[1])

            self._photoimages_cache[cache_key] = (
                ImageTk.PhotoImage(light_image),
                ImageTk.PhotoImage(dark_image),
            )

        return self._photoimages_cache[cache_key]


    def ctkimage(self, *,   #? CustomTkinter
                 size: tuple[int, int] | None = None,
                 color: tuple[str, str] | None = None,
                #  light_color: str | None = None,
                #  dark_color: str | None = None,
    ) -> ctk.CTkImage:
        """
        Return a cached CustomTkinter CTkImage.

        If light_color and dark_color are provided, separate recolored
        variants are used while preserving the original alpha channel.

        If no colors are provided, the current image is used directly
        for both light and dark modes.
        """
        size = size or self._image.size

        if color is not None:
            if len(color) != 2:
                raise ValueError(
                    "light_color and dark_color must either both be "
                    "provided or both be None."
                )

            light_key = color[0].lower()
            dark_key = color[1].lower()

            cache_key = (
                size,
                light_key,
                dark_key,
            )

            if cache_key not in self._ctkimage_cache:
                light_image = self._recolored(color[0])
                dark_image = self._recolored(color[1])

                self._ctkimage_cache[cache_key] = ctk.CTkImage(
                    light_image=light_image,
                    dark_image=dark_image,
                    size=size,
                )

        else:
            cache_key = (
                size,
                "",
                "",
            )

            if cache_key not in self._ctkimage_cache:
                self._ctkimage_cache[cache_key] = ctk.CTkImage(
                    light_image=self._image,
                    dark_image=self._image,
                    size=size,
                )

        return self._ctkimage_cache[cache_key]


    def save(self, path: str | Path, **kwargs) -> Self: #TODO: add saving multiple images at a time (light/dark) if recolored. maybe add a save_recolored() method for that.
        """Save the current image and return self."""
        self._image.save(path, **kwargs)

        return self

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"size={self.size}, "
            f"pil_mode={self.pil_mode!r}, "
            f"keep_original={self._keep_original}"
            f")"
        )

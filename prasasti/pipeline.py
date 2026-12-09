from dataclasses import dataclass
from math import isfinite

import cv2
import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class Enhancement:
    grayscale: NDArray[np.uint8]
    contrast: NDArray[np.uint8]
    image: NDArray[np.uint8]


def enhance_inscription(
    image: NDArray[np.uint8],
    *,
    clip_limit: float = 2.0,
    tile_grid: int = 8,
    kernel_size: int = 15,
    strength: float = 0.8,
    polarity: str = "both",
) -> Enhancement:
    """Apply CLAHE and emphasize strokes in a grayscale or RGB uint8 image."""
    if image.dtype != np.uint8 or image.size == 0:
        raise ValueError("Citra harus berisi piksel 8 bit.")
    if image.ndim == 2:
        gray = image
    elif image.ndim == 3 and image.shape[2] == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    else:
        raise ValueError("Gunakan citra grayscale atau RGB.")

    if not isfinite(clip_limit) or clip_limit <= 0:
        raise ValueError("Batas klip CLAHE harus berupa bilangan positif.")
    if tile_grid < 1:
        raise ValueError("Jumlah petak CLAHE minimal 1.")
    if kernel_size < 3 or kernel_size % 2 == 0:
        raise ValueError("Ukuran kernel harus ganjil dan minimal 3.")
    if not isfinite(strength) or not 0 <= strength <= 4:
        raise ValueError("Bobot morfologi harus berada pada rentang 0–4.")
    if polarity not in {"bright", "dark", "both"}:
        raise ValueError("Pilih polaritas bright, dark, atau both.")

    height, width = gray.shape
    grid = (min(tile_grid, width), min(tile_grid, height))
    contrast = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=grid).apply(gray)
    if strength == 0:
        return Enhancement(gray, contrast, contrast)

    size = min(kernel_size, height, width)
    size -= (size + 1) % 2
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    enhanced = contrast.astype(np.float32)
    if polarity in {"bright", "both"}:
        bright_strokes = cv2.morphologyEx(contrast, cv2.MORPH_TOPHAT, kernel)
        enhanced += strength * bright_strokes.astype(np.float32)
    if polarity in {"dark", "both"}:
        dark_strokes = cv2.morphologyEx(contrast, cv2.MORPH_BLACKHAT, kernel)
        enhanced -= strength * dark_strokes.astype(np.float32)

    final = np.rint(enhanced).clip(0, 255).astype(np.uint8)
    return Enhancement(gray, contrast, final)

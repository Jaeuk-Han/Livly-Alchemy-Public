"""Mask helpers: grow / detect / composite / verify. Masks are L images, 255 = edit."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter


def binary(mask: Image.Image) -> Image.Image:
    return mask.convert("L").point(lambda v: 255 if v >= 128 else 0)


def grow(mask: Image.Image, px: int) -> Image.Image:
    """Dilate a binary mask by about `px` pixels."""
    m = binary(mask)
    for _ in range(px // 4):
        m = m.filter(ImageFilter.MaxFilter(9))
    return m


def shrink(mask: Image.Image, px: int) -> Image.Image:
    m = binary(mask)
    for _ in range(px // 4):
        m = m.filter(ImageFilter.MinFilter(9))
    return m


def green_pixels(im: Image.Image) -> Image.Image:
    """Pixels that read as grass green: green clearly above both red and blue."""
    a = np.asarray(im.convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hit = (g - r > 12) & (g - b > 30)
    return Image.fromarray((hit * 255).astype("uint8"), "L")


def foreground(im: Image.Image, tol: int = 14) -> Image.Image:
    """Everything that is not the flat paper background (estimated from the corners)."""
    a = np.asarray(im.convert("RGB")).astype(int)
    corners = np.concatenate([a[:24, :24].reshape(-1, 3), a[:24, -24:].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    hit = np.abs(a - bg).max(axis=2) > tol
    return Image.fromarray((hit * 255).astype("uint8"), "L")


def composite(original: Image.Image, edited: Image.Image, mask: Image.Image, feather: int = 6) -> Image.Image:
    """Edited pixels inside the mask, the original's own pixels everywhere else.

    The blend ramps up inside the mask only (over `feather` px), so every pixel
    outside the binary mask is copied from `original` untouched.
    """
    m = binary(mask)
    a = np.asarray(m).astype(np.float32) / 255.0
    if feather > 0:
        soft = np.asarray(shrink(m, feather).filter(ImageFilter.GaussianBlur(feather / 2))).astype(np.float32) / 255.0
        a = np.minimum(a, soft)
    o = np.asarray(original.convert("RGB")).astype(np.float32)
    e = np.asarray(edited.convert("RGB")).astype(np.float32)
    out = np.rint(o * (1 - a[..., None]) + e * a[..., None]).astype("uint8")
    out[np.asarray(m) == 0] = np.asarray(original.convert("RGB"))[np.asarray(m) == 0]
    return Image.fromarray(out, "RGB")


def diff_stats(a: Image.Image, b: Image.Image, mask: Image.Image) -> dict:
    """Count pixels that differ between two images, split by inside / outside the mask."""
    x = np.asarray(a.convert("RGB")).astype(int)
    y = np.asarray(b.convert("RGB")).astype(int)
    m = np.asarray(binary(mask)) > 0
    changed = (x != y).any(axis=2)
    return {
        "pixels_total": int(m.size),
        "mask_pixels": int(m.sum()),
        "outside_pixels": int((~m).sum()),
        "changed_outside": int((changed & ~m).sum()),
        "changed_inside": int((changed & m).sum()),
        "max_abs_diff_outside": int(np.abs(x - y).max(axis=2)[~m].max()) if (~m).any() else 0,
    }


def novelty(original: Image.Image, edited: Image.Image, region: Image.Image,
            radius: int = 16, tol: int = 36, ignore: Image.Image | None = None) -> Image.Image:
    """Pixels of `edited` (inside `region`) whose colour does not occur in `original` nearby.

    The model redraws the whole picture and shifts contours by a few pixels. A shifted
    contour only moves colours the original already has close by; a new petal or stem
    brings a colour it does not. So this separates new content from redraw drift.
    `ignore` marks original pixels that do not count as "already there" (the material
    being replaced), so a new green stem is not excused by the old green grass.
    """
    reg = np.asarray(binary(region)) > 0
    ys, xs = np.where(reg)
    out = np.zeros(reg.shape, bool)
    if not len(ys):
        return Image.fromarray(out.astype("uint8") * 255, "L")
    y0, y1 = max(0, ys.min() - radius), min(reg.shape[0], ys.max() + radius + 1)
    x0, x1 = max(0, xs.min() - radius), min(reg.shape[1], xs.max() + radius + 1)
    o = np.asarray(original.convert("RGB")).astype(np.int16)[y0:y1, x0:x1].copy()
    if ignore is not None:
        o[(np.asarray(binary(ignore)) > 0)[y0:y1, x0:x1]] = -1000
    e = np.asarray(edited.convert("RGB")).astype(np.int16)[y0:y1, x0:x1]
    best = np.full(o.shape[:2], 255, np.int16)
    pad = np.pad(o, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
    h, w = o.shape[:2]
    for dy in range(0, 2 * radius + 1, 2):
        for dx in range(0, 2 * radius + 1, 2):
            d = np.abs(e - pad[dy:dy + h, dx:dx + w]).max(axis=2)
            np.minimum(best, d, out=best)
    out[y0:y1, x0:x1] = best > tol
    out &= reg
    return Image.fromarray(out.astype("uint8") * 255, "L")


def effective_mask(original: Image.Image, edited: Image.Image, mask: Image.Image,
                   old_material: Image.Image, rim: int = 8) -> Image.Image:
    """The part of the user's mask that actually takes the model's pixels.

    Inside the mask we take the model's output only where it drew something new or
    where the old material stood (each with a small rim). Plain coat and background
    inside the mask stay the original's, so a contour the model redrew slightly
    differently cannot leave a notch or a doubled outline at the mask edge.
    """
    m = np.asarray(binary(mask)) > 0
    new = np.asarray(grow(novelty(original, edited, mask, ignore=grow(old_material, 4)), rim)) > 0
    old = np.asarray(grow(old_material, rim)) > 0
    return Image.fromarray((((new | old) & m) * 255).astype("uint8"), "L")


def crossing_report(original: Image.Image, edited_raw: Image.Image, mask: Image.Image,
                    old_material: Image.Image | None = None, band: int = 12) -> dict:
    """New content the model drew across the mask edge, i.e. what a composite would cut.

    Counts new-content pixels of the raw output in the ring just outside the mask.
    """
    m = np.asarray(binary(mask)) > 0
    ring = (np.asarray(grow(mask, band)) > 0) & ~m
    ring_im = Image.fromarray((ring * 255).astype("uint8"), "L")
    ignore = grow(old_material, 4) if old_material is not None else None
    cross = np.asarray(novelty(original, edited_raw, ring_im, ignore=ignore)) > 0
    return {"band_px": band, "ring_pixels": int(ring.sum()), "crossing_pixels": int(cross.sum()), "_cross": cross}

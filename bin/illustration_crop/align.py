"""Align opaque template details to a scan and project its clean art mask."""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Alignment:
    name: str
    mask: np.ndarray
    score: float
    support: float
    transform: list[list[float]]
    method: str


def contains_text_panel(rgb):
    """Reject a likely rules box, identified by repeated dark glyph rows on paper."""
    scale = min(.75, 500 / max(rgb.shape[:2]))
    sampled = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(sampled, cv2.COLOR_RGB2GRAY)
    background = cv2.medianBlur(gray, 9)
    strokes = ((gray < 135) & (background > 160) &
               (gray.astype(np.int16) + 34 < background.astype(np.int16)))
    _, _, stats, centers = cv2.connectedComponentsWithStats(strokes.astype(np.uint8), connectivity=8)
    points = sorted((float(cy), float(cx)) for (_, _, w, h, area), (cx, cy) in zip(stats[1:], centers[1:])
                    if 2 <= w <= 19 and 4 <= h <= 21 and 6 <= area <= 150)
    rows = []
    first = last = 0
    for y, _ in points:
        while first < len(points) and points[first][0] <= y - 3:
            first += 1
        while last < len(points) and points[last][0] < y + 3:
            last += 1
        if last - first < 8 or (rows and y - rows[-1] < 11):
            continue
        columns = [x for _, x in points[first:last]]
        if max(columns) - min(columns) >= .40 * gray.shape[1]:
            rows.append(y)
    return len(rows) >= 4


def _white_gutter(rgb):
    """Recognize narrow scanner margins. Untrimmed alignment is also evaluated."""
    h, w = rgb.shape[:2]
    neutral = (rgb.min(axis=2) >= 236) & (np.ptp(rgb, axis=2) <= 15)
    # Ignore dark rounded corners at the ends of otherwise blank scan margins.
    cols = neutral[h // 10:h - h // 10].mean(axis=0) >= .97
    rows = neutral[:, w // 10:w - w // 10].mean(axis=1) >= .97

    def edge_count(line):
        nonwhite = np.flatnonzero(~line)
        if nonwhite.size == 0:
            return 0
        length = int(nonwhite[0])
        return length if 2 <= length <= round(len(line) * .12) else 0

    return edge_count(cols), edge_count(rows), w - edge_count(cols[::-1]), h - edge_count(rows[::-1])


def _gradients(rgb):
    gray = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), .62)
    dx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    dy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(dx, dy)
    divisor = np.maximum(magnitude, 24)
    return dx / divisor, dy / divisor, magnitude


def _features(frame):
    opaque = cv2.erode((frame[:, :, 3] >= 245).astype(np.uint8), np.ones((3, 3), np.uint8))
    dx, dy, mag = _gradients(frame[:, :, :3])
    if np.count_nonzero(opaque) < 100:
        return None
    threshold = max(27, np.quantile(mag[opaque != 0], .68))
    weight = np.minimum(mag / 110, 1.5) * (mag >= threshold) * opaque
    ys, xs = np.nonzero(weight)
    if xs.size < 70:
        return None
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    area = np.s_[y0:y1, x0:x1]
    return dx[area] * weight[area], dy[area] * weight[area], weight[area], (x0, y0)


def _search(rgb, frame, bounds):
    width, height = rgb.shape[1], rgb.shape[0]
    ratio = min(1.0, 420 / max(width, height))
    work_width, work_height = round(width * ratio), round(height * ratio)
    small = cv2.resize(rgb, (work_width, work_height), interpolation=cv2.INTER_AREA)
    dx, dy, _ = _gradients(small)
    pad = max(14, round(max(work_width, work_height) * .09))
    dx = np.pad(dx, pad)
    dy = np.pad(dy, pad)
    x0, y0, x1, y1 = bounds
    base_w = (x1 - x0) * ratio
    base_h = (y1 - y0) * ratio
    best = None
    origin_x, origin_y = round(x0 * ratio) + pad, round(y0 * ratio) + pad
    for zoom in (.945, .972, .988, 1., 1.014, 1.033, 1.058):
        tw, th = round(base_w * zoom), round(base_h * zoom)
        if min(tw, th) < 70:
            continue
        resized = cv2.resize(frame, (tw, th), interpolation=cv2.INTER_AREA)
        features = _features(resized)
        if features is None:
            continue
        tx, ty, weight, (left, top) = features
        fw, fh = weight.shape[1], weight.shape[0]
        start_x = origin_x + round((base_w - tw) / 2) + left
        start_y = origin_y + round((base_h - th) / 2) + top
        radius_x = max(4, round(base_w * .041))
        radius_y = max(4, round(base_h * .041))
        xmin = max(0, start_x - radius_x)
        ymin = max(0, start_y - radius_y)
        xmax = min(dx.shape[1] - fw, start_x + radius_x)
        ymax = min(dx.shape[0] - fh, start_y + radius_y)
        if xmin > xmax or ymin > ymax:
            continue
        region = np.s_[ymin:ymax + fh, xmin:xmax + fw]
        scores = (cv2.matchTemplate(dx[region], tx, cv2.TM_CCORR) +
                  cv2.matchTemplate(dy[region], ty, cv2.TM_CCORR)) / float(weight.sum())
        _, value, _, (px, py) = cv2.minMaxLoc(scores)
        if best is not None and value <= best[0]:
            continue
        px += xmin
        py += ymin
        aligned = dx[py:py + fh, px:px + fw] * tx + dy[py:py + fh, px:px + fw] * ty
        # Require evidence across separate template details rather than one medallion.
        tile_scores = []
        for row in np.array_split(np.arange(fh), 3):
            for col in np.array_split(np.arange(fw), 3):
                tile = np.ix_(row, col)
                mass = float(weight[tile].sum())
                if mass >= .045 * weight.sum():
                    tile_scores.append(float(aligned[tile].sum() / mass))
        support = float(np.mean(np.asarray(tile_scores) >= .16)) if len(tile_scores) >= 3 else 0.0
        best = value, support, (tw / ratio, th / ratio), ((px - left - pad) / ratio, (py - top - pad) / ratio)
    return best


def _guard_mask(mask):
    binary = np.ascontiguousarray(mask, dtype=np.uint8)
    if not .015 <= binary.mean() <= .97:
        raise ValueError("模板中未找到可信的独立插画区")
    inset = max(4, round(min(binary.shape) * .017))
    eroded = cv2.erode(binary, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (inset * 2 + 1,) * 2),
                       borderType=cv2.BORDER_CONSTANT, borderValue=0)
    if np.count_nonzero(eroded) < .009 * eroded.size:
        raise ValueError("模板净画窗安全内缩后不足")
    return eroded.astype(bool)


def _project(mask, rgb, position, dimensions):
    matrix = [[dimensions[0] / mask.shape[1], 0.0, position[0]],
              [0.0, dimensions[1] / mask.shape[0], position[1]]]
    mapped = cv2.warpAffine(np.ascontiguousarray(mask, dtype=np.uint8), np.asarray(matrix),
                            (rgb.shape[1], rgb.shape[0]), flags=cv2.INTER_NEAREST,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return _guard_mask(mapped), matrix


def register(candidate, rgb, min_score=.20):
    """Return a sufficiently evidenced alignment in original image pixels."""
    name = candidate["name"]
    frame = np.asarray(candidate["frame"])
    mask = np.asarray(candidate["mask"], dtype=bool)
    if frame.ndim != 3 or frame.shape[2] != 4 or frame.shape[:2] != mask.shape:
        raise ValueError(f"{name} 的 RGBA 模板与净画掩码尺寸不符")
    height, width = rgb.shape[:2]
    source_windows = sorted({(0, 0, width, height), _white_gutter(rgb)})
    matches = []
    for bounds in source_windows:
        x0, y0, x1, y1 = bounds
        card_aspect = (x1 - x0) / max(1, y1 - y0)
        frame_aspect = frame.shape[1] / frame.shape[0]
        if not .91 <= card_aspect / frame_aspect <= 1.09:
            continue
        result = _search(rgb, frame, bounds)
        if result and result[1] >= .50:
            matches.append(result)
    if not matches:
        raise ValueError(f"{name} 未找到分布在多个位置的卡框特征")
    score, support, dimensions, position = max(matches, key=lambda match: match[0])
    if score < min_score:
        raise ValueError(f"{name} 卡框配准可信度 {score:.3f} 低于 {min_score:.3f}")
    safe, matrix = _project(mask, rgb, position, dimensions)
    return Alignment(name, safe, float(score), float(support), matrix, "opaque-frame gradients")


def aligned_mask(mask, rgb):
    """Use an explicit mask in the source coordinate system, including known gutters."""
    h, w = rgb.shape[:2]
    if mask.shape == (h, w):
        safe, matrix = _project(mask, rgb, (0, 0), (w, h))
    else:
        left, top, right, bottom = _white_gutter(rgb)
        width, height = right - left, bottom - top
        if not .985 <= (width / height) / (mask.shape[1] / mask.shape[0]) <= 1.015:
            raise ValueError("显式掩码比例与整卡或白边内画布不一致")
        safe, matrix = _project(mask, rgb, (left, top), (width, height))
    return Alignment("显式掩码", safe, 1., 1., matrix, "supplied mask coordinates")

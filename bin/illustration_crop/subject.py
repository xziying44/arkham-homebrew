"""在已验证的净画掩码内寻找主体，并返回百分之百净区的矩形。"""

from __future__ import annotations

from dataclasses import dataclass
import math
import os
from pathlib import Path
import threading

import cv2 as cv
import numpy as np


@dataclass(frozen=True)
class Region:
    x: int
    y: int
    w: int
    h: int
    strength: float
    kind: str = "region"

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def area(self):
        return self.w * self.h

    def as_list(self):
        return [self.x, self.y, self.w, self.h]


_detector_state = threading.local()


def _model_path(root):
    override = os.environ.get("ARKHAM_CROP_YUNET")
    if override:
        override_path = Path(override).expanduser()
        return override_path if override_path.is_absolute() else root / override_path
    return root / "output" / "插画取景" / "yunet.onnx"


def _integral(mask):
    return cv.integral(np.ascontiguousarray(mask, dtype=np.uint8), sdepth=cv.CV_32S)


def _sum(integral, box):
    return (integral[box.bottom, box.right] - integral[box.y, box.right]
            - integral[box.bottom, box.x] + integral[box.y, box.x])


def _overlap(a, b):
    return max(0, min(a.right, b.right) - max(a.x, b.x)) * max(0, min(a.bottom, b.bottom) - max(a.y, b.y))


def _masked_rgb(rgb, safe):
    # OpenCV 的模型会看见图像边缘，换掉所有印刷层像素以免把字或图标当成人脸。
    canvas = np.empty_like(rgb)
    canvas[:] = np.median(rgb[safe], axis=0).astype(np.uint8)
    canvas[safe] = rgb[safe]
    return canvas


def _faces(rgb, safe, forbidden, root):
    model = _model_path(root)
    if not model.is_file():
        return [], "未配置 YuNet"
    signature = (model.resolve(), model.stat().st_mtime_ns)
    try:
        if getattr(_detector_state, "signature", None) != signature:
            _detector_state.detector = cv.FaceDetectorYN.create(str(model), "", (320, 320), .64, .28, 100)
            _detector_state.signature = signature
        detector = _detector_state.detector
        height, width = safe.shape
        bgr = cv.cvtColor(_masked_rgb(rgb, safe), cv.COLOR_RGB2BGR)
        faces = []
        for side in (480, 704):
            scale = min(side / max(height, width), 1.75)
            resized = cv.resize(bgr, (max(2, round(width * scale)), max(2, round(height * scale))),
                                interpolation=cv.INTER_AREA if scale <= 1 else cv.INTER_LINEAR)
            dy, dx = resized.shape[:2]
            detector.setInputSize((dx, dy))
            detections = detector.detect(resized)[1]
            if detections is None:
                continue
            detections = np.atleast_2d(detections)
            if detections.shape[1] < 15:
                continue
            for detection in detections:
                px, py, w, h = detection[:4]
                x = max(0, math.floor(px * width / dx))
                y = max(0, math.floor(py * height / dy))
                right = min(width, math.ceil((px + w) * width / dx))
                bottom = min(height, math.ceil((py + h) * height / dy))
                box = Region(x, y, right - x, bottom - y, float(detection[-1]), "face")
                if min(box.w, box.h) < max(9, min(width, height) * .035):
                    continue
                if _sum(forbidden, box) or any(_overlap(box, old) > .55 * min(box.area, old.area) for old in faces):
                    continue
                faces.append(box)
            if faces:
                break
        faces.sort(key=lambda f: f.strength * f.area ** .55, reverse=True)
        return faces[:6], "YuNet"
    except (cv.error, OSError):
        return [], "YuNet 加载或推理失败"


def _robust_scale(values, safe, percentile=95):
    scale = float(np.percentile(values[safe], percentile))
    return np.clip(values / max(scale, .002), 0, 2)


def _distances(safe):
    padded = np.pad(safe.astype(np.uint8), 1, constant_values=0)
    return cv.distanceTransform(padded, cv.DIST_L2, 3)[1:-1, 1:-1]


def _attention(rgb, safe):
    # 多尺度遮罩归一化：滤波只统计净画像素，避免安全区边缘的填充色变成显著对象。
    h, w = safe.shape
    scale = min(1.0, 384 / max(h, w))
    work_size = (max(16, round(w * scale)), max(16, round(h * scale)))
    weights = cv.resize(safe.astype(np.float32), work_size, interpolation=cv.INTER_AREA)
    inner = weights >= .995
    if int(inner.sum()) < 24:
        # The selection still uses the full-resolution safety mask. A thin safe weave
        # may disappear at analysis resolution without implying the illustration is blank.
        return np.zeros(safe.shape, dtype=np.float32), []
    filled_rgb = _masked_rgb(rgb, safe)
    source = cv.resize(filled_rgb, work_size, interpolation=cv.INTER_AREA)
    work = cv.cvtColor(source, cv.COLOR_RGB2LAB).astype(np.float32) / 255
    weighted = work * weights[:, :, None]
    detail = np.zeros(inner.shape, dtype=np.float32)
    for sigma, factor in ((2., .25), (6., .38), (15., .37)):
        neighborhood = cv.GaussianBlur(weighted, (0, 0), sigma)
        norm = cv.GaussianBlur(weights, (0, 0), sigma)
        delta = work - neighborhood / np.maximum(norm[:, :, None], .01)
        local = np.sqrt(np.sum(np.square(delta * [1., .78, .78]), axis=2)).astype(np.float32)
        detail += factor * _robust_scale(local, inner)
    distance = _distances(inner)
    aperture = np.clip(distance / 6, .12, 1)
    detail *= aperture
    detail[~inner] = 0
    # 把显著像素先组成有限尺寸物件候选，再用颜色分割从种子向完整物件延伸。
    cutoff = float(np.percentile(detail[inner], 83))
    seeds = inner & (detail >= max(.23, cutoff)) & (distance > 2)
    grouping = cv.morphologyEx(seeds.astype(np.uint8), cv.MORPH_CLOSE,
                               cv.getStructuringElement(cv.MORPH_ELLIPSE, (7, 7))).astype(bool)
    grouping &= inner
    regions = _objects(source, inner, grouping, detail)
    attention = cv.resize(detail, (w, h), interpolation=cv.INTER_LINEAR)
    attention[~safe] = 0
    objects = [
        Region(math.floor(r.x * w / work_size[0]), math.floor(r.y * h / work_size[1]),
               math.ceil(r.right * w / work_size[0]) - math.floor(r.x * w / work_size[0]),
               math.ceil(r.bottom * h / work_size[1]) - math.floor(r.y * h / work_size[1]),
               r.strength)
        for r in regions
    ]
    return attention, objects


def _object_components(binary, detail, limit):
    total = max(float(detail.sum()), .001)
    count, labels, stats, _ = cv.connectedComponentsWithStats(binary.astype(np.uint8))
    masses = np.bincount(labels.ravel(), weights=detail.ravel(), minlength=count)
    regions = []
    for i in range(1, count):
        x, y, w, h, area = map(int, stats[i])
        if area < max(20, binary.size * .0010) or min(w, h) < 5 or w * h > binary.size * .76:
            continue
        mass = float(masses[i]) / total
        if mass < .024:
            continue
        regions.append((mass, i, Region(x, y, w, h, mass)))
    regions.sort(reverse=True)
    return regions[:limit], labels


def _objects(source, safe, grouping, detail):
    candidates, labels = _object_components(grouping, detail, 5)
    if not candidates:
        return []
    regions = [r for _, _, r in candidates]
    mass, anchor, primary = candidates[0]
    if mass < .075 or primary.area > .45 * safe.size:
        return regions
    # One bounded GrabCut iteration on a reduced masked preview.
    # Hard background includes every pixel outside the aperture; no original frame pixels are used.
    scale = min(1., 224 / max(safe.shape))
    size = (max(16, round(safe.shape[1] * scale)), max(16, round(safe.shape[0] * scale)))
    small_src = cv.resize(source, size, interpolation=cv.INTER_AREA)
    small_safe = cv.resize(safe.astype(np.uint8), size, interpolation=cv.INTER_NEAREST).astype(bool)
    core = cv.resize((labels == anchor).astype(np.uint8), size, interpolation=cv.INTER_NEAREST).astype(bool)
    if core.sum() < 12 or (small_safe & ~core).sum() < 24:
        return regions
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (13, 13))
    around = cv.dilate(core.astype(np.uint8), kernel).astype(bool)
    gc = np.zeros(small_safe.shape, np.uint8)
    gc[small_safe] = cv.GC_PR_BGD
    gc[small_safe & around] = cv.GC_PR_FGD
    gc[small_safe & core] = cv.GC_FGD
    try:
        cv.grabCut(small_src, gc, None, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64),
                   1, cv.GC_INIT_WITH_MASK)
    except cv.error:
        return regions
    foreground = np.isin(gc, (cv.GC_FGD, cv.GC_PR_FGD)) & around & small_safe
    foreground = cv.resize(foreground.astype(np.uint8), (safe.shape[1], safe.shape[0]),
                           interpolation=cv.INTER_NEAREST).astype(bool) & safe
    separated, _ = _object_components(foreground, detail, 1)
    if separated and _overlap(separated[0][2], primary) >= .55 * primary.area:
        regions[0] = separated[0][2]
    return regions


def _slender_object(rgb, safe, attention, faces):
    """Propose a nearby slender object from paired contours without classifying it."""
    if not faces:
        return None
    h, w = safe.shape
    scale = min(1., 360 / max(h, w))
    size = (max(19, round(w * scale)), max(19, round(h * scale)))
    sw, sh = size
    gray = cv.cvtColor(cv.resize(_masked_rgb(rgb, safe), size, interpolation=cv.INTER_AREA), cv.COLOR_RGB2GRAY)
    valid = cv.resize(safe.astype(np.float32), size, interpolation=cv.INTER_AREA) >= .995
    interior = _distances(valid) >= 4
    weights = cv.resize(attention, size, interpolation=cv.INTER_AREA)
    edges = cv.Canny(gray, 45, 105)
    edges[~interior] = 0
    line_minimum = max(20, round(min(sw, sh) * .16))
    lines = cv.HoughLinesP(edges, 1, np.pi / 180, max(13, line_minimum // 2),
                          minLineLength=line_minimum, maxLineGap=max(4, line_minimum // 5))
    if lines is None:
        return None
    lines = np.asarray(lines, dtype=np.float32).reshape(-1, 2, 2)
    vectors = lines[:, 1] - lines[:, 0]
    lengths = np.linalg.norm(vectors, axis=1)
    selected = np.argsort(lengths)[-48:]
    lines, lengths, vectors = lines[selected], lengths[selected], vectors[selected]
    directions = vectors / lengths[:, None]
    face = faces[0]
    origin = np.array([(face.x + face.w / 2) * sw / w, (face.y + face.h * .72) * sh / h])
    face_width = face.w * sw / w
    best = None
    for i, segment in enumerate(lines):
        direction = directions[i]
        normal = np.array([-direction[1], direction[0]])
        midway = segment.mean(axis=0)
        if np.linalg.norm(midway - origin) > max(face_width * 3, min(sw, sh) * .52):
            continue
        for j in range(i):
            if abs(float(directions[j] @ direction)) < .96:
                continue
            other = lines[j]
            separation = abs(float((other.mean(axis=0) - midway) @ normal))
            if not 2 <= separation <= max(8, min(sw, sh) * .075):
                continue
            start, end = sorted(segment @ direction)
            other_start, other_end = sorted(other @ direction)
            overlap = min(end, other_end) - max(start, other_start)
            span = max(end, other_end) - min(start, other_start)
            if overlap < .62 * min(lengths[i], lengths[j]) or span < 3.5 * separation:
                continue
            midpoint = (midway + other.mean(axis=0)) / 2
            positions = midpoint + np.linspace(-.43 * span, .43 * span, 15)[:, None] * direction
            sx = np.clip(np.rint(positions[:, 0]).astype(int), 0, sw - 1)
            sy = np.clip(np.rint(positions[:, 1]).astype(int), 0, sh - 1)
            salience = float(weights[sy, sx].mean())
            if not interior[sy, sx].all() or salience < .40:
                continue
            # Nearby contrast and consistent parallel edges only. This does not infer a role or class.
            proximity = np.linalg.norm(midpoint - origin) / min(sw, sh)
            score = salience * span / (1 + proximity)
            if best is None or score > best[0]:
                pair = np.concatenate((segment, other))
                left, top = np.floor((pair.min(axis=0) - 2) * [w / sw, h / sh]).astype(int).tolist()
                right, bottom = np.ceil((pair.max(axis=0) + 2) * [w / sw, h / sh]).astype(int).tolist()
                if left >= 0 and top >= 0 and right <= w and bottom <= h:
                    best = (score, Region(left, top, right - left, bottom - top, .15, "paired contour"))
    return best[1] if best else None


def _nearby_highlights(rgb, safe, attention, faces):
    """Find compact reflective foreground detail near the main figure."""
    if not faces:
        return []
    h, w = safe.shape
    scale = min(1., 420 / max(h, w))
    sw, sh = max(19, round(w * scale)), max(19, round(h * scale))
    source = cv.resize(_masked_rgb(rgb, safe), (sw, sh), interpolation=cv.INTER_AREA)
    work = cv.cvtColor(source, cv.COLOR_RGB2LAB).astype(np.float32)
    valid = cv.resize(safe.astype(np.float32), (sw, sh), interpolation=cv.INTER_AREA) >= .995
    distance = _distances(valid)
    luma = work[:, :, 0]
    light = luma - cv.GaussianBlur(luma, (0, 0), 5.5)
    chroma = np.linalg.norm(work[:, :, 1:] - 128, axis=2)
    cutoff = max(160., float(np.percentile(luma[valid], 74)))
    seed = (luma >= cutoff) & (light > 12) & (chroma < 31) & (distance >= 4)
    seed = cv.morphologyEx(seed.astype(np.uint8), cv.MORPH_CLOSE, np.ones((4, 4), np.uint8)) & valid
    count, labels, stats, centers = cv.connectedComponentsWithStats(seed.astype(np.uint8))
    masses = np.bincount(labels.ravel(), weights=np.maximum(light, 0).ravel(), minlength=count)
    face = faces[0]
    fx = (face.x + face.w / 2) * sw / w
    bottom = face.bottom * sh / h
    fw, fh = face.w * sw / w, face.h * sh / h
    candidates = []
    for i in range(1, count):
        cx, cy = centers[i]
        x, y, bw, bh, area = map(int, stats[i])
        span = max(bw, bh)
        if (area < 14 or not 4 <= min(bw, bh) or bw * bh > fw * fh * .52
                or not .27 * fh <= span <= 1.1 * fh or span < 1.4 * min(bw, bh)
                or abs(cx - fx) > 2.0 * fw or not .52 * fh <= cy - bottom <= 3.2 * fh):
            continue
        left, top = math.floor((x - 2) * w / sw), math.floor((y - 2) * h / sh)
        right, lower = math.ceil((x + bw + 2) * w / sw), math.ceil((y + bh + 2) * h / sh)
        if min(left, top) < 0 or right > w or lower > h:
            continue
        # The compact feature must also be locally salient, avoiding weak white paper texture.
        if float(attention[top:lower, left:right].mean()) < .42:
            continue
        score = float(masses[i] * span / (1 + abs(cx-fx) / max(fw, 1)))
        candidates.append((score, Region(left, top, right - left, lower - top, .165, "reflective detail")))
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return [obj for _, obj in candidates[:2]]


def _padded(region, forbidden, w, h, fractions):
    l, t, r, b = fractions
    for scale in (1., .75, .5, .25, 0.):
        left = max(0, region.x - round(region.w * l * scale))
        top = max(0, region.y - round(region.h * t * scale))
        right = min(w, region.right + round(region.w * r * scale))
        bottom = min(h, region.bottom + round(region.h * b * scale))
        grown = Region(left, top, right - left, bottom - top, region.strength, region.kind)
        if _sum(forbidden, grown) == 0:
            return grown
    return None


def _choose_anchors(faces, objects, forbidden, w, h):
    required = []
    if faces:
        prominent = faces[0]
        for face in faces:
            if face.area >= .36 * prominent.area:
                head = _padded(face, forbidden, w, h, (.12, .09, .12, .15))
                if head:
                    required.append(head)
    bounded = []
    for obj in objects:
        if obj.strength < (.080 if faces else .060):
            continue
        if any(_overlap(obj, other) > .56 * obj.area for other in required):
            continue
        candidate = _padded(obj, forbidden, w, h, (.07, .08, .07, .08))
        if candidate is not None:
            bounded.append(candidate)
    if bounded:
        highest = max(prop.strength for prop in bounded if prop.kind == "region") if any(
            prop.kind == "region" for prop in bounded) else 0.
        required.extend(prop for prop in bounded if prop.kind != "region" or prop.strength >= .43 * highest)
    return required[:5]


def _object_core(box):
    pad_x = round(box.w * .12)
    pad_y = round(box.h * .15)
    return Region(box.x + pad_x, box.y + pad_y, box.w - 2*pad_x, box.h - 2*pad_y, box.strength, box.kind)


def _dimensions(w, h, aspect, required, fallback=False):
    bound_h = min(h, round(w / aspect))
    bound_w = min(w, round(bound_h * aspect))
    if required:
        min_w = max(r.right for r in required) - min(r.x for r in required)
        min_h = max(r.bottom for r in required) - min(r.y for r in required)
    else:
        min_w = min_h = 0
    minimum = max(min_h, min_w / aspect, bound_h * (.36 if fallback else .43))
    if minimum > bound_h + .5:
        return ()
    heights = {round(v) for v in np.linspace(minimum, bound_h, 9)}
    return tuple(sorted({(min(w, round(v * aspect)), v) for v in heights
                         if v >= 19 and min(w, round(v * aspect)) >= 19}, reverse=True))


def _grid_sum(integral, left, top, right, bottom, w, h):
    return (integral[top+h:bottom+h, left+w:right+w] - integral[top:bottom, left+w:right+w]
            - integral[top+h:bottom+h, left:right] + integral[top:bottom, left:right])


def _fit(dimensions, required, forbidden, importance, target_x, target_y, safe_area, min_width):
    h, w = forbidden.shape[0] - 1, forbidden.shape[1] - 1
    attention_sum = max(float(importance[-1, -1]), .001)
    best = None
    for width, height in dimensions:
        if width < min_width or width * height < max(375, safe_area * .092):
            continue
        left, top = 0, 0
        right, bottom = w - width + 1, h - height + 1
        if required:
            left = max(0, max(r.right for r in required) - width)
            top = max(0, max(r.bottom for r in required) - height)
            right = min(right, min(r.x for r in required) + 1)
            bottom = min(bottom, min(r.y for r in required) + 1)
        if right <= left or bottom <= top:
            continue
        allowed = _grid_sum(forbidden, left, top, right, bottom, width, height) == 0
        if not np.any(allowed):
            continue
        context = _grid_sum(importance, left, top, right, bottom, width, height) / attention_sum
        x = (np.arange(left, right) + width / 2 - target_x) / w
        y = (np.arange(top, bottom) + height / 2 - target_y) / h
        scores = (context * .79 + .21 * width * height / safe_area
                  - .21 * (np.square(y[:, None]) + np.square(x[None, :])))
        scores[~allowed] = -np.inf
        j, i = np.unravel_index(int(np.argmax(scores)), scores.shape)
        strength = float(scores[j, i])
        if best is None or strength > best.strength:
            best = Region(left + int(i), top + int(j), width, height, strength)
    return best


def _solve(w, h, aspect, anchors, forbidden, importance, target_x, target_y, area, min_width):
    standard = _fit(_dimensions(w, h, aspect, anchors), anchors, forbidden, importance,
                    target_x, target_y, area, min_width)
    if standard is not None and standard.strength >= .62 and standard.area >= .43 * area:
        return standard, "预设比例"
    ratios = [w / h, 4/3, 3/2, 1., 4/5, 2/3, 1/2, 2.]
    if anchors:
        ratios.insert(0, ((max(r.right for r in anchors) - min(r.x for r in anchors))
                          / (max(r.bottom for r in anchors) - min(r.y for r in anchors))))
    possibilities = [
        _fit(_dimensions(w, h, ratio, anchors, fallback=True), anchors,
             forbidden, importance, target_x, target_y, area, min_width)
        for ratio in dict.fromkeys(round(min(2.6, max(.45, r)), 3) for r in ratios)
        if abs(ratio - aspect) > .015
    ]
    choices = [option for option in possibilities if option is not None]
    if not choices:
        return (standard, "预设比例") if standard is not None else (None, "无安全候选")
    best = max(choices, key=lambda r: r.strength - .035 * abs(math.log(r.w / r.h / aspect)))
    fit_score = best.strength - .035 * abs(math.log(best.w / best.h / aspect))
    if standard is not None and standard.strength + .025 >= fit_score:
        return standard, "预设比例"
    return best, "自适应比例"


def select(rgb: np.ndarray, safe: np.ndarray, root: Path, aspect: float = 16 / 9) -> dict:
    """Return original-image coordinates. Raise ValueError if the crop must cross the mask."""
    if (rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8
            or safe.ndim != 2 or safe.shape != rgb.shape[:2] or safe.dtype != np.bool_):
        raise ValueError("RGB 必须为 uint8 三通道，safe 必须为同尺寸二维 bool")
    if not math.isfinite(aspect) or not .35 <= aspect <= 3:
        raise ValueError("裁切宽高比必须在 0.35 至 3 之间")
    if int(safe.sum()) < 375:
        raise ValueError("净画窗面积不足")
    x, y, w, h = cv.boundingRect(safe.astype(np.uint8))
    if min(w, h) < 19:
        raise ValueError("净画窗过窄")
    rgb = rgb[y:y+h, x:x+w]
    aperture = safe[y:y+h, x:x+w]
    area = int(aperture.sum())
    if area < .13 * w * h:
        raise ValueError("净画区过于分散")
    forbidden = _integral(~aperture)
    attention, objects = _attention(rgb, aperture)
    faces, backend = _faces(rgb, aperture, forbidden, Path(root))
    separate = _nearby_highlights(rgb, aperture, attention, faces)
    if not separate:
        try:
            shape_prop = _slender_object(rgb, aperture, attention, faces)
        except cv.error:
            shape_prop = None
        if shape_prop is not None:
            separate.append(shape_prop)
    for prop in separate:
        if _sum(forbidden, prop) == 0 and not any(
            _overlap(prop, obj) > .8 * prop.area and _sum(forbidden, obj) == 0
            for obj in objects
        ):
            objects.append(prop)
    objects.sort(key=lambda region: region.strength, reverse=True)
    anchors = _choose_anchors(faces, objects, forbidden, w, h)
    for face in faces:
        upper = max(0, face.y - round(face.h * .54))
        lower = min(h, face.bottom + round(face.h * 2.35))
        left = max(0, face.x - round(face.w * 1.95))
        right = min(w, face.right + round(face.w * 1.65))
        context = attention[upper:lower, left:right]
        inside = aperture[upper:lower, left:right]
        # Hair, shoulder and the hand area remain soft weighting so a sloped frame
        # cannot force a very thin crop merely to keep every pixel around the head.
        context += .29 * inside
        cv.rectangle(attention, (face.x, face.y), (face.right - 1, face.bottom - 1),
                     max(1.35, float(attention.max())), thickness=-1)
    if faces:
        face_width = faces[0].w
        min_width = min(round(w * .83), max(round(w * .35), round(face_width * 2.6)))
    else:
        min_width = round(w * .22)
    attention = attention + .035 * aperture
    mass = float(attention.sum())
    target_x = float(attention.sum(axis=0) @ np.arange(w)) / mass
    target_y = float(attention.sum(axis=1) @ np.arange(h)) / mass
    importance = cv.integral(np.ascontiguousarray(attention), sdepth=cv.CV_64F)
    chosen, fitted_aspect = _solve(w, h, aspect, anchors, forbidden, importance, target_x, target_y, area, min_width)
    if chosen is None and faces:
        heads = [anchor for anchor in anchors if anchor.kind == "face"]
        props = [anchor for anchor in anchors if anchor.kind != "face"]
        stable = [anchor for anchor in props if anchor.kind != "region"]
        if stable:
            # A sloping border can prevent a shared rectangle around both complete
            # boxes. Still require the main hand/object core and all prominent faces.
            cores = [_object_core(anchor) for anchor in stable]
            chosen, fitted_aspect = _solve(w, h, aspect, heads + cores, forbidden, importance,
                                           target_x, target_y, area, min_width)
        elif props:
            chosen, fitted_aspect = _solve(w, h, aspect, heads, forbidden, importance,
                                           target_x, target_y, area, min_width)
    if not faces and anchors and (chosen is None or chosen.area < .43 * area):
        # Several decor details are not necessarily distinct required objects. A
        # floor lamp or shelf cannot demand a sliver crop at the expense of a room.
        primary = max(anchors, key=lambda a: a.strength)
        context = [primary] if primary.strength >= .20 and primary.area >= .09 * area else []
        if len(context) < len(anchors):
            broad, label = _solve(w, h, aspect, context, forbidden, importance, target_x, target_y,
                                  area, min_width)
            if broad and (chosen is None or broad.strength > chosen.strength + .035):
                chosen, fitted_aspect = broad, label
    if chosen is None:
        raise ValueError("无法在净画窗内保留主体与物件")
    if faces and faces[0].y - chosen.y < .36 * faces[0].h:
        face = faces[0]
        extra_headroom = _padded(face, forbidden, w, h, (.08, .58, .08, .10))
        other_anchors = [a for a in anchors if a.kind == "face" or
                         _overlap(a, chosen) >= .68 * a.area]
        if extra_headroom and extra_headroom.y < chosen.y:
            headroom, label = _solve(w, h, aspect, [extra_headroom] + other_anchors, forbidden,
                                     importance, target_x, target_y, area, min_width)
            # A modest composition change can retain hair or a hat already visible
            # in the aperture. Never trade away broad shoulder/held-prop coverage for it.
            if (headroom and headroom.w >= .91 * chosen.w and headroom.area >= .86 * chosen.area
                    and headroom.strength >= chosen.strength - .09):
                chosen, fitted_aspect = headroom, label
    if _sum(forbidden, chosen):
        raise ValueError("裁切安全校验失败")
    # Report the center of the attention actually retained by the selected rectangle.
    detail = attention[chosen.y:chosen.bottom, chosen.x:chosen.right]
    mass = float(detail.sum())
    fx = chosen.x + float(detail.sum(axis=0) @ np.arange(chosen.w)) / mass
    fy = chosen.y + float(detail.sum(axis=1) @ np.arange(chosen.h)) / mass

    def original(r):
        return [r.x + x, r.y + y, r.w, r.h]

    fallback = "人脸＋多尺度显著性与前景分割" if faces else "多尺度显著性与前景分割"
    return {"box": original(chosen), "focus": [round(fx + x, 2), round(fy + y, 2)],
            "method": f"{fallback}；{backend}；{fitted_aspect}", "score": round(chosen.strength, 6),
            "faces": [original(face) for face in faces], "objects": [original(obj) for obj in objects]}

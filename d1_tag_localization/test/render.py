"""Draws what a camera would see of one tag, for tests. Not used on the robot."""
import cv2
import numpy as np

from d1_tag_localization import vision

MARGIN_CELLS = 2          # white border drawn round the tag, in tag cells


def render(tag_id, tag_size, T_cam_tag, K, width, height, supersample=3, blur=0.6):
    """Grey image (height x width) of a tag at pose T_cam_tag, seen by a camera with matrix K
    and no lens distortion."""
    cells = vision.CELLS + 2 * MARGIN_CELLS
    px = 40 * cells
    canvas = np.full((px, px), 255, dtype=np.uint8)
    m = 40 * MARGIN_CELLS
    canvas[m:px - m, m:px - m] = vision.tag_image(tag_id, 40 * vision.CELLS)

    half = tag_size * cells / vision.CELLS / 2.0
    corners_tag = np.array([[-half, half, 0, 1], [half, half, 0, 1],
                            [half, -half, 0, 1], [-half, -half, 0, 1]], dtype=float).T
    cam = (T_cam_tag @ corners_tag)[:3]
    if (cam[2] <= 0).any():
        raise ValueError("tag is behind the camera")
    big_K = K.copy()
    big_K[:2] *= supersample
    uv = (big_K @ cam)
    uv = (uv[:2] / uv[2]).T.astype(np.float32)
    src = np.array([[0, 0], [px, 0], [px, px], [0, px]], dtype=np.float32)
    H = cv2.getPerspectiveTransform(src, uv)
    size = (width * supersample, height * supersample)
    scene = np.full((size[1], size[0]), 128, dtype=np.uint8)
    cv2.warpPerspective(canvas, H, size, dst=scene, flags=cv2.INTER_AREA,
                        borderMode=cv2.BORDER_TRANSPARENT)
    image = cv2.resize(scene, (width, height), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(image, (0, 0), blur) if blur > 0 else image

"""Finding AprilTags (family 36h11) in an image and working out where the robot is from them.
Needs OpenCV with its aruco module (python3-opencv on Ubuntu 22.04 has it)."""
import cv2
import numpy as np

from d1_tag_localization import core

CELLS = 8          # a 36h11 tag is 8 cells wide including its black border


def _dictionary():
    return cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)


def make_detector():
    """Returns detect(gray) -> (corners, ids), for both old and new OpenCV aruco APIs.
    Corners are refined to sub-pixel accuracy, which matters for small tags."""
    aruco = cv2.aruco
    dictionary = _dictionary()
    if hasattr(aruco, "ArucoDetector"):                      # OpenCV 4.7+
        params = aruco.DetectorParameters()
        params.cornerRefinementMethod = aruco.CORNER_REFINE_SUBPIX
        detector = aruco.ArucoDetector(dictionary, params)
        return lambda gray: detector.detectMarkers(gray)[:2]
    params = aruco.DetectorParameters_create()               # OpenCV 4.5 (Ubuntu 22.04)
    params.cornerRefinementMethod = aruco.CORNER_REFINE_SUBPIX
    return lambda gray: aruco.detectMarkers(gray, dictionary, parameters=params)[:2]


def tag_image(tag_id, pixels):
    """The tag as a square image, black border included, no white margin."""
    if not 0 <= tag_id < 587:
        raise ValueError("36h11 tag ids run from 0 to 586")
    if hasattr(cv2.aruco, "generateImageMarker"):
        return cv2.aruco.generateImageMarker(_dictionary(), tag_id, pixels)
    return cv2.aruco.drawMarker(_dictionary(), tag_id, pixels)


def object_points(tag_size):
    """Tag corners in the tag frame, in the order the detector returns them: top-left,
    top-right, bottom-right, bottom-left as printed."""
    half = tag_size / 2.0
    return np.array([[-half, half, 0.0], [half, half, 0.0],
                     [half, -half, 0.0], [-half, -half, 0.0]])


def _fit_error(points, pixels, rvec, tvec, K, D):
    projected, _ = cv2.projectPoints(points, rvec, tvec, K, D)
    return float(np.sqrt(np.mean(np.sum((projected.reshape(-1, 2) - pixels) ** 2, axis=1))))


def find_tags(gray, K, D, tag_size, detect):
    """Every tag in the picture: {id: {"solutions": [(T_cam_tag, fit error px), ...] best
    first (a flat square has up to two), "width": tag width in pixels, "corners": 4 x 2}}."""
    corners, ids = detect(np.ascontiguousarray(gray))
    found = {}
    if ids is None:
        return found
    points = object_points(tag_size)
    for tag_corners, tag_id in zip(corners, ids.flatten()):
        c = tag_corners.reshape(4, 2).astype(np.float64)
        result = cv2.solvePnPGeneric(points, c, K, D, flags=cv2.SOLVEPNP_IPPE_SQUARE)
        solutions = [(core.make_T(core.rodrigues(rvec), tvec), _fit_error(points, c, rvec, tvec, K, D))
                     for rvec, tvec in zip(result[1], result[2])]
        if solutions:
            solutions.sort(key=lambda s: s[1])
            width = float(np.mean([np.linalg.norm(c[i] - c[(i + 1) % 4]) for i in range(4)]))
            found[int(tag_id)] = {"solutions": solutions, "width": width, "corners": c}
    return found


def _solve_together(ids, found, tag_map, points, K, D, T_base_cam, starts):
    """One pose from the corners of several tags at once. Returns (T_map_base, error px)."""
    homogeneous = np.c_[points, np.ones(4)].T
    world = np.vstack([(tag_map[i] @ homogeneous)[:3].T for i in ids])
    pixels = np.vstack([found[i]["corners"] for i in ids])
    best, best_error = None, float("inf")
    for T_map_base in starts:
        T_cam_map = core.inverse(T_map_base @ T_base_cam)
        rvec, _ = cv2.Rodrigues(T_cam_map[:3, :3])
        tvec = T_cam_map[:3, 3].reshape(3, 1).copy()
        ok, rvec, tvec = cv2.solvePnP(world, pixels, K, D, rvec, tvec, useExtrinsicGuess=True,
                                      flags=cv2.SOLVEPNP_ITERATIVE)
        if not ok:
            continue
        error = _fit_error(world, pixels, rvec, tvec, K, D)
        if error < best_error:
            T_cam_map = core.make_T(core.rodrigues(rvec), tvec)
            best, best_error = core.inverse(T_cam_map) @ core.inverse(T_base_cam), error
    return best, best_error


def locate(found, tag_map, tag_size, K, D, T_base_cam, prior=None, max_range=3.0,
           max_angle=1.05, min_pixels=45.0, max_error_px=2.0):
    """Where the robot body is in the map, from one picture's tags.

    found     the result of find_tags
    prior     (x, y, yaw) the robot believes now, or None
    Returns None, or a dict: T_map_base, ids (tags used), method ("several tags", "clear" or
    "prior"), error (pixels) and distance (metres to the nearest tag used).
    """
    best = {i: (f["solutions"][0][0], f["width"]) for i, f in found.items()}
    ids = core.usable_tags(best, tag_map, max_range, max_angle, min_pixels)
    if not ids:
        return None
    nearest = ids[0]
    candidates = [(core.robot_in_map(tag_map[nearest], T, T_base_cam), error)
                  for T, error in found[nearest]["solutions"]]
    distance = core.view_quality(found[nearest]["solutions"][0][0])[0]
    if len(ids) >= 2:
        T_map_base, error = _solve_together(ids, found, tag_map, object_points(tag_size), K, D,
                                            T_base_cam, [c[0] for c in candidates])
        if T_map_base is None or error > max_error_px:
            return None
        return {"T_map_base": T_map_base, "ids": ids, "method": "several tags", "error": error,
                "distance": distance}
    T_map_base, method = core.pick_solution(candidates, prior)
    if T_map_base is None:
        return None
    return {"T_map_base": T_map_base, "ids": [nearest], "method": method,
            "error": candidates[0][1], "distance": distance}

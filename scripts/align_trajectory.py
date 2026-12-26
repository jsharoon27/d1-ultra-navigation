#!/usr/bin/env python3
"""Compare a camera-SLAM path, which has no real scale, with a path measured in metres.

    python3 scripts/align_trajectory.py --slam orb_keyframes.txt --reference odom.txt \
        --search-offset --out orb_in_metres.txt --plot paths.png

Both files are in "TUM" format, one pose per line:  time x y z qx qy qz qw
(ORB-SLAM3 writes this; scripts/record_ros_trajectories.py writes it for /odom and others).

It pairs poses by time, finds the single scale, rotation and shift that best lay the SLAM
path over the reference (Umeyama's method), and reports:
  scale     metres per SLAM unit
  error     how far the laid-over path stays from the reference (root mean square, metres)
  offset    with --search-offset, the time shift that fits best, which is the video delay

SLAM reports where the camera is; odometry reports the centre of the body. --camera says
where the camera sits on the body so that the same point is compared (default 0.30 0 0.05).

The error mixes the faults of both paths. Against leg odometry it tells you whether the two
roughly agree, not which is right.
"""
import argparse
import sys

import numpy as np


def load_tum(path):
    """Returns (times, positions N x 3), sorted by time."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 4 and not line.lstrip().startswith("#"):
                rows.append([float(v) for v in parts[:4]])
    if not rows:
        raise ValueError("No poses in %s" % path)
    data = np.array(sorted(rows))
    return data[:, 0], data[:, 1:4]


def load_tum_poses(path):
    """Returns (times, positions N x 3, quaternions N x 4 as x y z w), sorted by time. Lines
    without an orientation get the identity."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 4 and not line.lstrip().startswith("#"):
                values = [float(v) for v in parts[:8]]
                rows.append(values + [0.0, 0.0, 0.0, 1.0][len(values) - 4:] if len(values) < 8
                            else values)
    if not rows:
        raise ValueError("No poses in %s" % path)
    data = np.array(sorted(rows))
    return data[:, 0], data[:, 1:4], data[:, 4:8]


def apply_lever(positions, quaternions, lever):
    """Position of a point fixed on the body at `lever` (forward, left, up in metres), given
    the body's positions and orientations. Used to turn a body path into a camera path."""
    x, y, z, w = quaternions.T
    n = np.sqrt(x * x + y * y + z * z + w * w)
    n[n == 0] = 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    lx, ly, lz = lever
    return positions + np.column_stack([
        (1 - 2 * (y * y + z * z)) * lx + 2 * (x * y - z * w) * ly + 2 * (x * z + y * w) * lz,
        2 * (x * y + z * w) * lx + (1 - 2 * (x * x + z * z)) * ly + 2 * (y * z - x * w) * lz,
        2 * (x * z - y * w) * lx + 2 * (y * z + x * w) * ly + (1 - 2 * (x * x + y * y)) * lz])


def interpolate(times, positions, at):
    """Positions at the times `at` by straight-line interpolation; also a mask of the times
    that lie inside the recorded span."""
    inside = (at >= times[0]) & (at <= times[-1])
    out = np.column_stack([np.interp(at, times, positions[:, k]) for k in range(3)])
    return out, inside


def umeyama(source, target, with_scale=True):
    """Scale s, rotation R and shift t minimising |s R source + t - target|^2."""
    mu_s, mu_t = source.mean(axis=0), target.mean(axis=0)
    a, b = source - mu_s, target - mu_t
    U, D, Vt = np.linalg.svd(b.T @ a / len(source))
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1.0
    R = U @ S @ Vt
    variance = (a ** 2).sum() / len(source)
    s = float(np.trace(np.diag(D) @ S) / variance) if with_scale and variance > 0 else 1.0
    return s, R, mu_t - s * R @ mu_s


def align(slam_t, slam_p, ref_t, ref_p, offset=0.0, max_gap=0.5):
    """Lay the SLAM path over the reference. `offset` seconds are added to the SLAM times.
    Returns a dict, or None when fewer than 3 poses overlap in time."""
    at = slam_t + offset
    ref_at, inside = interpolate(ref_t, ref_p, at)
    # Do not interpolate across long holes in the reference.
    nearest = np.abs(ref_t[np.clip(np.searchsorted(ref_t, at), 0, len(ref_t) - 1)] - at)
    before = np.abs(ref_t[np.clip(np.searchsorted(ref_t, at) - 1, 0, len(ref_t) - 1)] - at)
    use = inside & (np.minimum(nearest, before) <= max_gap)
    if use.sum() < 3:
        return None
    s, R, t = umeyama(slam_p[use], ref_at[use])
    laid = (s * (R @ slam_p.T)).T + t
    residual = np.linalg.norm(laid[use] - ref_at[use], axis=1)
    length = float(np.linalg.norm(np.diff(ref_at[use], axis=0), axis=1).sum())
    return {"scale": s, "R": R, "t": t, "rmse": float(np.sqrt((residual ** 2).mean())),
            "max": float(residual.max()), "pairs": int(use.sum()), "length": length,
            "offset": offset, "aligned": laid, "reference": ref_at, "used": use}


def best_offset(slam_t, slam_p, ref_t, ref_p, span=1.0, step=0.02, max_gap=0.5):
    """Try time shifts from -span to +span seconds; return the result with the least error."""
    best = None
    for offset in np.arange(-span, span + step / 2, step):
        result = align(slam_t, slam_p, ref_t, ref_p, float(offset), max_gap)
        if result is not None and (best is None or result["rmse"] < best["rmse"]):
            best = result
    return best


def plot(result, out):
    import cv2
    ref, laid = result["reference"][result["used"]], result["aligned"][result["used"]]
    both = np.vstack([ref[:, :2], laid[:, :2]])
    lo, hi = both.min(axis=0), both.max(axis=0)
    scale = 560.0 / max(float((hi - lo).max()), 1e-6)
    img = np.full((640, 640, 3), 255, dtype=np.uint8)

    def px(p):
        return np.array([40 + (p[:, 0] - lo[0]) * scale,
                         600 - (p[:, 1] - lo[1]) * scale]).T.astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(img, [px(ref)], False, (60, 60, 60), 2)
    cv2.polylines(img, [px(laid)], False, (0, 120, 255), 2)
    cv2.putText(img, "grey: reference   orange: SLAM, scaled", (40, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.imwrite(out, img)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--slam", required=True, help="path without real scale (ORB-SLAM3)")
    ap.add_argument("--reference", required=True, help="path in metres (odometry, tags)")
    ap.add_argument("--offset", type=float, default=0.0, help="seconds added to the SLAM times")
    ap.add_argument("--search-offset", action="store_true",
                    help="try shifts from -1 to +1 s and keep the best")
    ap.add_argument("--max-gap", type=float, default=0.5,
                    help="ignore SLAM poses further than this from any reference pose, seconds")
    ap.add_argument("--camera", type=float, nargs=3, default=[0.30, 0.0, 0.05],
                    metavar=("X", "Y", "Z"),
                    help="where the camera is on the body: forward, left, up in metres. The "
                         "reference is moved to that point, because SLAM reports the camera. "
                         "Give 0 0 0 if the reference already is the camera's path")
    ap.add_argument("--out", default="", help="write the SLAM path in metres, TUM format")
    ap.add_argument("--plot", default="", help="write a top-down picture of both paths")
    args = ap.parse_args(argv)

    slam_t, slam_p = load_tum(args.slam)
    ref_t, ref_p, ref_q = load_tum_poses(args.reference)
    ref_p = apply_lever(ref_p, ref_q, args.camera)
    if args.search_offset:
        result = best_offset(slam_t, slam_p, ref_t, ref_p, max_gap=args.max_gap)
    else:
        result = align(slam_t, slam_p, ref_t, ref_p, args.offset, args.max_gap)
    if result is None:
        sys.exit("Fewer than 3 poses overlap in time. Were both recorded together, with the "
                 "same clock?")
    print("paired poses     %d" % result["pairs"])
    print("reference length %.2f m" % result["length"])
    print("scale            %.4f metres per SLAM unit" % result["scale"])
    print("error            %.3f m root mean square, %.3f m at worst" % (result["rmse"],
                                                                        result["max"]))
    if result["length"] > 0:
        print("                 = %.1f%% of the distance travelled" % (
            100.0 * result["rmse"] / result["length"]))
    if args.search_offset:
        print("time offset      %+.2f s (positive: the pictures are stamped late)"
              % -result["offset"])
    if result["length"] < 2.0:
        print("warning: under 2 m of travel; the scale is not trustworthy")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for stamp, p in zip(slam_t + result["offset"], result["aligned"]):
                f.write("%.6f %.6f %.6f %.6f 0 0 0 1\n" % (stamp, p[0], p[1], p[2]))
        print("wrote", args.out)
    if args.plot:
        plot(result, args.plot)
        print("wrote", args.plot)
    return result


if __name__ == "__main__":
    main()

"""Build a Nav2 parameter file: the installed Nav2 defaults plus our overrides."""
import tempfile

import yaml


def deep_merge(base, overrides):
    """Return base with overrides applied. Dicts merge key by key; anything else is replaced."""
    out = dict(base)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def unknown_keys(base, overrides, prefix=""):
    """Override keys that do not exist in base. A typo here would be silently ignored by Nav2."""
    missing = []
    for key, value in overrides.items():
        path = prefix + str(key)
        if key not in base:
            missing.append(path)
        elif isinstance(value, dict) and isinstance(base[key], dict):
            missing += unknown_keys(base[key], value, path + ".")
    return missing


def write_merged(default_path, overrides_path):
    """Merge the two YAML files into a temp file; return (path, unknown override keys)."""
    with open(default_path, encoding="utf-8") as f:
        base = yaml.safe_load(f)
    with open(overrides_path, encoding="utf-8") as f:
        overrides = yaml.safe_load(f) or {}
    merged = deep_merge(base, overrides)
    out = tempfile.NamedTemporaryFile(
        "w", prefix="d1_nav2_", suffix=".yaml", delete=False, encoding="utf-8")
    with out:
        yaml.safe_dump(merged, out, sort_keys=False)
    return out.name, unknown_keys(base, overrides)

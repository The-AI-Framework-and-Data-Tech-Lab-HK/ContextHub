"""Encode the same Jev state with short relation rows and shared default metadata."""

from copy import deepcopy

TYPES = {"complement": "C", "contradiction": "X", "temporal_related": "T", "duplicate": "D"}
DEFAULTS = {"type": "fact", "status": "fresh", "temporal_scope": "current"}
FORMAT = (
    "Each key in memories labels the full text of one memory. Its metadata is in memory_defaults "
    "with any per-label overrides in memory_overrides. Each row in groups is a separate group: "
    "the first word gives its type (C complement, X contradiction, T temporal_related, D duplicate), "
    "followed by the member labels."
)


def encode(payload):
    state = deepcopy(payload["state"])
    original = state["memories"]
    state["memory_format"] = FORMAT
    state["memories"] = {k: v["text"] for k, v in original.items()}
    state["memory_defaults"] = DEFAULTS
    override = {
        k: {
            f: val
            for f, val in v.items()
            if f != "text" and (f not in DEFAULTS or DEFAULTS[f] != val)
        }
        for k, v in original.items()
    }
    state["memory_overrides"] = {k: v for k, v in override.items() if v}
    if "groups" in state:
        state["groups"] = [" ".join([TYPES[g["type"]], *g["members"]]) for g in state["groups"]]
    encoded = payload | {"state": state}
    assert decode(encoded) == payload
    return encoded


def decode(payload):
    state = deepcopy(payload["state"])
    assert state.pop("memory_format") == FORMAT
    defaults = state.pop("memory_defaults")
    overrides = state.pop("memory_overrides")
    state["memories"] = {
        k: dict(defaults | overrides.get(k, {}), text=t) for k, t in state["memories"].items()
    }
    if "groups" in state:
        kinds = {v: k for k, v in TYPES.items()}

        def group(row):
            typ, *refs = row.split()
            return {"type": kinds[typ], "members": refs}

        state["groups"] = [group(line) for line in state["groups"]]
    return payload | {"state": state}

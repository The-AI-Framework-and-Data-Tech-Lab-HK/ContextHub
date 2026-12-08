"""Digests of the implementations and inputs used in the scored experiments."""

from pathlib import Path
import hashlib
import json

MEME_DATA_SHA256 = "a88d28374a002b3e5b1683fb7201d06a1ce739d2ebf94c971c37bb65cf6ebdd3"
ENGINE_SHA256 = "c800010fa35094ce432f8e886d9b442079f272158d7a6f8a9772ae25f93afdd8"


def tree_hash(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            digest.update(path.relative_to(root).as_posix().encode() + b"\0")
            digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def check_engine():
    import contexthub

    if tree_hash(Path(contexthub.__file__).parent) != ENGINE_SHA256:
        raise ValueError(
            "Load the frozen ContextHub source for live writing and retrieval (see README)"
        )


def check_deriveval():
    import memory_bench

    lock = json.loads(Path(__file__).with_name("derivemem-release.json").read_text())
    if (
        tree_hash(Path(memory_bench.__file__).resolve().parents[1])
        != lock["sha256"]["deriveval_src"]
    ):
        raise ValueError("DerivEval differs from the pinned formal-set-v1.16 release")


def check_world_file(directory, name):
    lock = json.loads(Path(__file__).with_name("derivemem-release.json").read_text())
    if directory.name not in lock["world_files"]:
        raise ValueError("Unknown formal-set-v1.16 world")
    expected = lock["world_files"][directory.name][name]
    if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
        raise ValueError(f"World input differs from the pinned release: {name}")

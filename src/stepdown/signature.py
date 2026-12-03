"""Optional detached Ed25519 signatures for local artifact manifests."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .errors import ArtifactVersionError

SIGNATURE_FILENAME = "manifest.sig"


def _key_bytes(path: str | Path) -> bytes:
    with Path(path).open("rb") as stream:
        key = stream.read(65537)
    if len(key) > 65536:
        raise ValueError("An Ed25519 key file must be smaller than 64 KiB.")
    return key


def sign_artifact(
    directory: str | Path,
    private_key: str | Path,
    *,
    password: bytes | None = None,
) -> Path:
    """Sign a local artifact with a PEM Ed25519 private key."""
    from .artifact import read_manifest

    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
    except ImportError as exc:
        raise ImportError("Install stepdown[sign] to sign artifacts.") from exc

    path = Path(directory)
    read_manifest(path, _covered_by_parent=True)
    key = load_pem_private_key(_key_bytes(private_key), password=password)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("Provide a PEM Ed25519 private key.")
    signature = key.sign((path / "manifest.json").read_bytes())
    target = path / SIGNATURE_FILENAME
    with NamedTemporaryFile(dir=path, prefix=".stepdown-signature-", delete=False) as stream:
        part = Path(stream.name)
        try:
            stream.write(signature)
            stream.close()
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
    return target


def verify_manifest(directory: Path, payload: bytes, public_key: str | Path) -> None:
    """Verify raw manifest bytes with the caller's trusted external public key."""
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
    except ImportError as exc:
        raise ImportError("Install stepdown[sign] to verify artifact signatures.") from exc

    key = load_pem_public_key(_key_bytes(public_key))
    if not isinstance(key, Ed25519PublicKey):
        raise ArtifactVersionError("Provide a PEM Ed25519 public key.")
    try:
        with (directory / SIGNATURE_FILENAME).open("rb") as stream:
            signature = stream.read(65)
    except OSError as exc:
        raise ArtifactVersionError("The artifact has no readable detached signature.") from exc
    if len(signature) != 64:
        raise ArtifactVersionError("Malformed Ed25519 artifact signature.")
    try:
        key.verify(signature, payload)
    except InvalidSignature as exc:
        raise ArtifactVersionError("Artifact signature verification failed.") from exc

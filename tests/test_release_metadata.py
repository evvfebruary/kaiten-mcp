"""Release and MCP Registry metadata validation tests."""

from __future__ import annotations

import importlib.util
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from kaiten_mcp import __version__

ROOT = Path(__file__).resolve().parents[1]


def _load_release_script() -> Any:
    spec = importlib.util.spec_from_file_location(
        "check_release_metadata",
        ROOT / "scripts" / "check_release_metadata.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_repo_release_metadata_and_server_json_constraints() -> None:
    mod = _load_release_script()
    version = mod.validate(root=ROOT)
    assert mod.validate(tag=f"v{version}", root=ROOT) == version == __version__

    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert len(manifest["description"]) <= 100
    assert manifest["websiteUrl"] == "https://github.com/evvfebruary/kaiten-mcp"
    packages = {pkg["registryType"]: pkg for pkg in manifest["packages"]}
    assert set(packages) == {"pypi", "oci"}
    headers = packages["oci"]["transport"]["headers"]
    assert any(h["name"] == "Authorization" and h["isSecret"] and h["isRequired"] for h in headers)
    assert packages["oci"]["runtimeArguments"][0]["value"] == "127.0.0.1:8000:8000"
    assert packages["oci"]["identifier"] == f"ghcr.io/evvfebruary/kaiten-mcp:{version}"


def test_release_metadata_detects_mismatches(tmp_path: Path) -> None:
    mod = _load_release_script()
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")
    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    manifest["version"] = "1.2.3"
    for pkg in manifest["packages"]:
        if pkg["registryType"] == "pypi":
            pkg["version"] = "1.2.3"
        elif pkg["registryType"] == "oci":
            pkg["identifier"] = "ghcr.io/evvfebruary/kaiten-mcp:1.2.3"
    (tmp_path / "server.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert mod.validate(tag="v1.2.3", root=tmp_path) == "1.2.3"

    with pytest.raises(ValueError, match="does not match"):
        mod.validate(tag="v1.2.4", root=tmp_path)

    bad_oci = deepcopy(manifest)
    for pkg in bad_oci["packages"]:
        if pkg["registryType"] == "oci":
            pkg["identifier"] = "ghcr.io/evvfebruary/kaiten-mcp:1.2.0"
    (tmp_path / "server.json").write_text(json.dumps(bad_oci), encoding="utf-8")
    with pytest.raises(ValueError, match=r"server\.json OCI package=1\.2\.0"):
        mod.validate(root=tmp_path)

    bad_pypi = deepcopy(manifest)
    for pkg in bad_pypi["packages"]:
        if pkg["registryType"] == "pypi":
            pkg["version"] = "1.2.0"
    (tmp_path / "server.json").write_text(json.dumps(bad_pypi), encoding="utf-8")
    with pytest.raises(ValueError, match=r"server\.json PyPI package=1\.2\.0"):
        mod.validate(root=tmp_path)


@pytest.mark.parametrize(
    "registry,field,value",
    [
        ("pypi", "identifier", "another-package"),
        ("pypi", "transport", {"type": "streamable-http"}),
        ("oci", "transport", {"type": "stdio"}),
    ],
)
def test_registry_package_identity_and_transport(tmp_path, registry, field, value):
    mod = _load_release_script()
    manifest = json.loads((ROOT / "server.json").read_text())
    package = next(p for p in manifest["packages"] if p["registryType"] == registry)
    package[field] = value
    (tmp_path / "pyproject.toml").write_text((ROOT / "pyproject.toml").read_text())
    (tmp_path / "server.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match=field):
        mod.validate(root=tmp_path)

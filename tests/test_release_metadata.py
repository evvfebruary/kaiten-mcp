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
    (package,) = manifest["packages"]
    assert package["registryType"] == "pypi"
    assert package["runtimeHint"] == "uvx"
    assert package["transport"] == {"type": "stdio"}
    token = next(v for v in package["environmentVariables"] if v["name"] == "KAITEN_API_TOKEN")
    assert token["isRequired"] and token["isSecret"]


def test_release_metadata_detects_mismatches(tmp_path: Path) -> None:
    mod = _load_release_script()
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")
    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    manifest["version"] = "1.2.3"
    manifest["packages"][0]["version"] = "1.2.3"
    (tmp_path / "server.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert mod.validate(tag="v1.2.3", root=tmp_path) == "1.2.3"

    with pytest.raises(ValueError, match="does not match"):
        mod.validate(tag="v1.2.4", root=tmp_path)

    with_private_image = deepcopy(manifest)
    with_private_image["packages"].append(
        {
            "registryType": "oci",
            "identifier": "ghcr.io/evvfebruary/kaiten-mcp:1.2.3",
            "transport": {"type": "streamable-http"},
        }
    )
    (tmp_path / "server.json").write_text(json.dumps(with_private_image), encoding="utf-8")
    with pytest.raises(ValueError, match="exactly one PyPI package"):
        mod.validate(root=tmp_path)

    bad_pypi = deepcopy(manifest)
    bad_pypi["packages"][0]["version"] = "1.2.0"
    (tmp_path / "server.json").write_text(json.dumps(bad_pypi), encoding="utf-8")
    with pytest.raises(ValueError, match=r"server\.json PyPI package=1\.2\.0"):
        mod.validate(root=tmp_path)


@pytest.mark.parametrize(
    "field,value",
    [
        ("registryType", "oci"),
        ("identifier", "another-package"),
        ("transport", {"type": "streamable-http"}),
    ],
)
def test_registry_package_identity_and_transport(tmp_path, field, value):
    mod = _load_release_script()
    manifest = json.loads((ROOT / "server.json").read_text())
    manifest["packages"][0][field] = value
    (tmp_path / "pyproject.toml").write_text((ROOT / "pyproject.toml").read_text())
    (tmp_path / "server.json").write_text(json.dumps(manifest))
    expected = "exactly one PyPI package" if field == "registryType" else field
    with pytest.raises(ValueError, match=expected):
        mod.validate(root=tmp_path)

"""Verify branch installs using the Marketplace loader in the tested HA release."""

import asyncio
from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

from homeassistant.components.marketplace.repositories.base import RepositoryManifest
from homeassistant.components.marketplace.repositories.integration import (
    IntegrationRepository,
)


async def test_marketplace_branch(tmp_path):
    root = Path("custom_components/melcloud")
    files = {
        f.relative_to(root).as_posix(): f.read_bytes()
        for f in root.rglob("*")
        if f.is_file() and "__pycache__" not in f.parts
    }
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, content in files.items():
            archive.writestr(
                f"home-asistant-MELCloud-main/custom_components/melcloud/{name}",
                content,
            )

    async def download(url, **kwargs):
        if "tags/main" in str(url):
            return None
        assert "heads/main.zip" in str(url)
        return data.getvalue()

    manager = SimpleNamespace(
        core=SimpleNamespace(config_path=str(tmp_path)),
        hass=SimpleNamespace(async_add_executor_job=asyncio.to_thread),
        async_download_file=download,
    )
    repo = IntegrationRepository(manager, "OMendozaG/home-asistant-MELCloud")
    repo.repository_manifest = RepositoryManifest.from_dict(
        json.loads(Path("hacs.json").read_text())
    )
    repo.ref = "main"
    repo.data.domain = "melcloud"
    repo.content.path.remote = root.as_posix()
    repo.content.path.local = repo.localpath
    assert await repo.async_replaces_built_in()
    await repo._async_download_version("main")
    await repo.async_check_written_content()
    folder = Path(repo.localpath)
    assert {
        f.relative_to(folder).as_posix(): f.read_bytes()
        for f in folder.rglob("*")
        if f.is_file()
    } == files

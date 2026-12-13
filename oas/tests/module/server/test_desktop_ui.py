import asyncio
import socket
from pathlib import Path

import pytest
from fastapi import HTTPException

from desktop_app import _pick_port
from module.server.app import serve_ui_index
from module.server.home_router import get_i18n, get_server_info, open_local_path


def test_ui_index_served():
    resp = asyncio.run(serve_ui_index())
    assert resp.status_code == 200
    assert Path(resp.path).name == "index.html"
    assert Path(resp.path).exists()


def test_home_i18n_and_server_info():
    data = asyncio.run(get_i18n())
    assert "zh-CN" in data and "en-US" in data
    assert isinstance(data["zh-CN"], dict)
    assert len(data["zh-CN"]) > 100

    info = asyncio.run(get_server_info())
    assert Path(info["work_dir"]).exists()
    assert "python_version" in info
    assert isinstance(info["total_scripts"], int)


def test_open_path_blocks_outside_workspace():
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(open_local_path("C:/Windows"))
    assert exc_info.value.status_code == 403


def test_pick_port_skips_occupied_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        busy_port = s.getsockname()[1]
        s.listen(1)
        picked = _pick_port("127.0.0.1", busy_port)
        assert picked != busy_port
        assert picked > 0

# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Regression tests for the batch, CLI, config and asset fixes."""

import email
import io
import json
import os
import subprocess
import sys
from pathlib import Path

from markitforge import MarkitForge
from markitforge._base_converter import (
    DocumentAsset,
    DocumentConverterResult,
    DocumentSection,
)
from markitforge._batch import collect_items, render_output
from markitforge._config import load_config
from markitforge._stream_info import StreamInfo
from markitforge.converters._eml_converter import EmlConverter

FILES = Path(__file__).parent / "test_files"
PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
    b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00"
    b"\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _cli(*args, env=None, cwd=None):
    e = {**os.environ, "MARKITFORGE_CONFIG": str(FILES.parent / "nonexistent")}
    e.pop("OPENAI_API_KEY", None)
    e.update(env or {})
    return subprocess.run(
        [sys.executable, "-m", "markitforge", "--no-config", *map(str, args)],
        capture_output=True,
        text=True,
        env=e,
        cwd=cwd,
    )


def test_config_file_with_bom_is_read(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_bytes(b"\xef\xbb\xbf[defaults]\npage_markers = true\n")
    assert load_config(cfg).defaults == {"page_markers": True}


def test_config_accepts_fetch_timeout(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text("[limits]\nfetch_timeout = 5\n")
    config = load_config(cfg)
    assert config.instance == {"fetch_timeout": 5}
    assert MarkitForge(**config.instance)._fetch_timeout == 5


def test_recursive_batch_skips_its_own_output_folder(tmp_path):
    src = tmp_path / "in"
    (src / "sub").mkdir(parents=True)
    (src / "a.txt").write_text("a")
    (src / "sub" / "b.txt").write_text("b")
    out = src / "out"
    out.mkdir()
    (out / "a.md").write_text("old output")
    items = collect_items([str(src)], output_dir=str(out), recursive=True)
    sources = sorted(Path(i.source).relative_to(src).as_posix() for i in items)
    assert sources == ["a.txt", "sub/b.txt"]


def test_pages_without_markers_and_filtered_json():
    result = DocumentConverterResult(
        "one\n\ntwo\n\nthree",
        pages=[
            DocumentSection(i, t) for i, t in ((1, "one"), (2, "two"), (3, "three"))
        ],
    )
    assert render_output(result, {"pages": "2"}) == "two"
    assert render_output(result, {"pages": "2", "page_markers": True}).startswith(
        "<!-- page 2 -->"
    )
    data = json.loads(render_output(result, {"pages": "2-3", "as_json": True}))
    assert [p["index"] for p in data["pages"]] == [2, 3]
    assert data["markdown"] == "two\n\nthree"


def test_save_assets_keeps_a_different_file_with_the_same_name(tmp_path):
    first = DocumentConverterResult(
        "![](page1_img1.png)",
        assets=[DocumentAsset("page1_img1.png", "image/png", PNG)],
    )
    other = PNG[:-4] + b"\x00\x00\x00\x00"
    second = DocumentConverterResult(
        "![](page1_img1.png)",
        assets=[DocumentAsset("page1_img1.png", "image/png", other)],
    )
    first.save_assets(tmp_path)
    first.save_assets(tmp_path)  # a re-run with the same bytes replaces
    second.save_assets(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "page1_img1-2.png",
        "page1_img1.png",
    ]
    assert (tmp_path / "page1_img1.png").read_bytes() == PNG
    assert "page1_img1-2.png" in second.markdown


def test_cloud_backend_keeps_instance_limits(tmp_path, monkeypatch):
    """--use-docintel must not drop --block-private-urls and friends."""
    seen = {}
    import markitforge.__main__ as cli

    class Spy:
        def __init__(self, **kwargs):
            seen.update(kwargs)
            raise SystemExit(99)

    monkeypatch.setattr(cli, "MarkitForge", Spy)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "markitforge",
            "--no-config",
            "--use-docintel",
            "-e",
            "https://example.invalid",
            "--block-private-urls",
            "--max-download-mb",
            "1",
            str(FILES / "test.json"),
        ],
    )
    try:
        cli.main()
    except SystemExit as exc:
        assert exc.code == 99
    assert seen["block_private_networks"] is True
    assert seen["max_download_bytes"] == 1024 * 1024
    assert seen["docintel_endpoint"] == "https://example.invalid"


def test_describe_images_without_key_is_a_clean_error():
    r = _cli("--describe-images", "--llm-model", "gpt-4o", FILES / "test.json")
    assert r.returncode != 0
    assert "Traceback" not in r.stderr
    assert "OPENAI_API_KEY" in r.stderr


def test_pages_on_a_file_without_pages_warns():
    r = _cli("--pages", "2", FILES / "test.json")
    assert r.returncode == 0
    assert "no page information" in r.stderr


def test_empty_multipart_is_not_an_attachment():
    raw = (
        b"From: a@example.com\r\nTo: b@example.com\r\nSubject: empty\r\n"
        b'Content-Type: multipart/mixed; boundary="b"\r\n\r\n--b--\r\n'
    )
    assert not email.message_from_bytes(raw).is_multipart()
    result = EmlConverter().convert(io.BytesIO(raw), StreamInfo(extension=".eml"))
    assert "multipart/mixed" not in result.markdown
    assert "part1" not in result.markdown


def test_batch_into_the_input_folder_still_converts(tmp_path):
    """-o naming the input folder is in-place mode: sources convert, .md is skipped."""
    src = tmp_path / "docs"
    src.mkdir()
    (src / "a.txt").write_text("a")
    (src / "old.md").write_text("earlier output")
    items = collect_items([str(src)], output_dir=str(src))
    assert [Path(i.source).name for i in items] == ["a.txt"]
    assert items[0].target == src / "a.md"


def test_mismatched_boundary_is_reported():
    raw = (
        b"From: a@example.com\r\nSubject: odd\r\n"
        b'Content-Type: multipart/mixed; boundary="b"\r\n\r\n'
        b"--c\r\nContent-Type: text/plain\r\n\r\nlost text\r\n--c--\r\n"
    )
    result = EmlConverter().convert(io.BytesIO(raw), StreamInfo(extension=".eml"))
    assert any("boundary" in w for w in result.warnings)

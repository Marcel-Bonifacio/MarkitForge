# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Batch conversion of many files, folders and URLs (used by the CLI)."""

import json
import os
import sys
import time
from concurrent.futures import (
    Executor,
    ProcessPoolExecutor,
    ThreadPoolExecutor,
    as_completed,
)
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, cast
from urllib.parse import urlparse

_WORKER_CONVERTER: Any = None


@dataclass
class BatchItem:
    source: str  # local path or URL
    target: Path  # where the .md / .json goes


@dataclass
class BatchOutcome:
    item: BatchItem
    ok: bool
    message: str = ""
    warnings: int = 0
    seconds: float = 0.0


def _is_url(text: str) -> bool:
    return urlparse(text).scheme.lower() in ("http", "https")


def _url_stem(url: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).stem or parsed.netloc or "page"
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)[:100]


def collect_items(
    inputs: List[str],
    *,
    output_dir: Optional[str],
    pattern: str = "*",
    recursive: bool = False,
    suffix: str = ".md",
) -> List[BatchItem]:
    """Expand inputs into a list of (source, target) pairs."""
    out_root = Path(output_dir) if output_dir else None
    out_resolved = out_root.resolve() if out_root else None
    planned: List[tuple] = []  # (source, dest_dir, stem, full_name)

    def inside_output(f: Path) -> bool:
        if out_resolved is None:
            return False
        try:
            f.resolve().relative_to(out_resolved)
        except ValueError:
            return False
        return True

    for raw in inputs:
        if _is_url(raw):
            planned.append((raw, out_root or Path.cwd(), _url_stem(raw), None))
            continue
        path = Path(raw)
        if path.is_dir():
            # Output next to the sources (no -o, or -o naming this folder):
            # the .md files are our own output from an earlier run.
            in_place = out_resolved is None or out_resolved == path.resolve()
            files = path.rglob(pattern) if recursive else path.glob(pattern)
            for f in sorted(files):
                rel = f.relative_to(path)
                if not f.is_file() or any(p.startswith(".") for p in rel.parts):
                    continue
                if in_place and f.suffix.lower() in (".md", ".markdown"):
                    continue
                if not in_place and inside_output(f):
                    continue  # the output folder sits inside the input tree
                dest_dir = (out_root / rel.parent) if out_root else f.parent
                planned.append((str(f), dest_dir, f.stem, f.name))
        elif path.is_file():
            planned.append((str(path), out_root or path.parent, path.stem, path.name))
        else:
            raise FileNotFoundError(f"No such file, folder or URL: {raw}")

    # Two sources with the same stem in one folder (a.pdf + a.docx) keep their
    # extension (a.pdf.md, a.docx.md); anything still clashing gets a number.
    counts: Dict[tuple, int] = {}
    for _, d, stem, _ in planned:
        counts[(d, stem)] = counts.get((d, stem), 0) + 1
    items: List[BatchItem] = []
    seen: set = set()
    for source, d, stem, name in planned:
        base = d / ((name if counts[(d, stem)] > 1 and name else stem) + suffix)
        target, n = base, 2
        while target in seen:
            target = base.with_name(f"{base.stem}-{n}{base.suffix}")
            n += 1
        seen.add(target)
        items.append(BatchItem(source, target))
    return items


def render_output(
    result: Any,
    opts: Dict[str, Any],
    *,
    source: Optional[str] = None,
    assets_dir: Optional[Path] = None,
    link_prefix: Optional[str] = None,
) -> str:
    """Turn one result into the text to write, honouring the output options.

    opts keys: pages, as_json, front_matter, chunks ({"by", "max_tokens",
    "overlap"} or None). When ``assets_dir`` is set, extracted images are
    written there and the Markdown links point at ``link_prefix/<file>``.
    """
    if assets_dir is not None and getattr(result, "assets", None):
        result.save_assets(assets_dir, link_prefix=link_prefix)
    pages = opts.get("pages")
    markdown = result.markdown
    if pages and result.pages:
        markdown = result.select_pages(pages, markers=bool(opts.get("page_markers")))
        from ._base_converter import DocumentConverterResult, parse_page_range

        keep = set(parse_page_range(pages, max(sec.index for sec in result.pages)))
        result = DocumentConverterResult(
            markdown,
            title=result.title,
            metadata=result.metadata,
            pages=[sec for sec in result.pages if sec.index in keep],
            assets=list(result.assets),
            warnings=list(result.warnings),
        )
    chunks = opts.get("chunks")
    if chunks:
        lines = []
        for c in result.chunks(**chunks):
            row = c.to_dict()
            row["source"] = source
            row["title"] = result.title
            lines.append(json.dumps(row, ensure_ascii=False))
        return "\n".join(lines) + ("\n" if lines else "")
    if opts.get("as_json"):
        data = result.to_dict()
        data["markdown"] = markdown
        return json.dumps(data, ensure_ascii=False, indent=2)
    if opts.get("front_matter"):
        return result.front_matter() + "\n" + markdown
    return markdown


def output_suffix(opts: Dict[str, Any]) -> str:
    if opts.get("chunks"):
        return ".jsonl"
    return ".json" if opts.get("as_json") else ".md"


def _convert_one(
    converter: Any,
    item: BatchItem,
    options: Dict[str, Any],
    render: Dict[str, Any],
) -> BatchOutcome:
    start = time.monotonic()
    try:
        result = converter.convert(item.source, **options)
        assets_dir = None
        prefix = None
        if render.get("save_assets"):
            assets_dir = item.target.parent / f"{item.target.stem}_assets"
            prefix = assets_dir.name
        text = render_output(
            result,
            render,
            source=item.source,
            assets_dir=assets_dir,
            link_prefix=prefix,
        )
        item.target.parent.mkdir(parents=True, exist_ok=True)
        item.target.write_text(text, encoding="utf-8")
        note = ""
        if render.get("pages") and not result.pages:
            note = "no page info, wrote whole document"
        return BatchOutcome(
            item,
            True,
            note,
            warnings=len(result.warnings),
            seconds=time.monotonic() - start,
        )
    except Exception as exc:  # report and keep going
        msg = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
        return BatchOutcome(
            item,
            False,
            f"{type(exc).__name__}: {msg}"[:300],
            seconds=time.monotonic() - start,
        )


def _process_worker_init(instance_kwargs: Dict[str, Any]) -> None:
    global _WORKER_CONVERTER
    from ._markitforge import MarkitForge

    _WORKER_CONVERTER = MarkitForge(**instance_kwargs)


def _process_worker(
    item: BatchItem, options: Dict[str, Any], render: Dict[str, Any]
) -> BatchOutcome:
    return _convert_one(_WORKER_CONVERTER, item, options, render)


def run_batch(
    inputs: List[str],
    *,
    output_dir: Optional[str],
    pattern: str = "*",
    recursive: bool = False,
    workers: int = 1,
    overwrite: bool = False,
    as_json: bool = False,
    pages: Optional[str] = None,
    front_matter: bool = False,
    chunks: Optional[Dict[str, Any]] = None,
    save_assets: bool = False,
    options: Optional[Dict[str, Any]] = None,
    instance_kwargs: Optional[Dict[str, Any]] = None,
    converter: Any = None,
) -> int:
    """Convert many inputs. Returns a process exit code (0 = all succeeded)."""
    options = dict(options or {})
    render: Dict[str, Any] = {
        "pages": pages,
        "as_json": as_json,
        "front_matter": front_matter,
        "chunks": chunks,
        "save_assets": save_assets,
    }
    if save_assets:
        options["extract_images"] = True
    if output_dir and os.path.exists(output_dir) and not os.path.isdir(output_dir):
        print(f"-o {output_dir} must be a folder in batch mode.", file=sys.stderr)
        return 2
    try:
        items = collect_items(
            inputs,
            output_dir=output_dir,
            pattern=pattern,
            recursive=recursive,
            suffix=output_suffix(render),
        )
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    skipped = [i for i in items if i.target.exists() and not overwrite]
    items = [i for i in items if overwrite or not i.target.exists()]
    for i in skipped:
        print(f"skip  {i.source} ({i.target} exists; use --overwrite)", file=sys.stderr)
    if not items:
        print("Nothing to convert.", file=sys.stderr)
        return 0

    # Processes give real parallelism for CPU-bound parsing. Threads are used when
    # options hold objects that can't be pickled (LLM clients) or when the caller
    # configured a converter we can't rebuild (cloud services).
    use_processes = (
        workers > 1
        and instance_kwargs is not None
        and "llm_client" not in options
        and len(items) > 1
    )
    if not use_processes and converter is None:
        from ._markitforge import MarkitForge

        converter = MarkitForge(**(instance_kwargs or {}))

    def make_executor(max_workers: int) -> Executor:
        if use_processes:
            return ProcessPoolExecutor(
                max_workers=max_workers,
                initializer=cast(Any, _process_worker_init),
                initargs=cast(Any, (instance_kwargs,)),
            )
        return ThreadPoolExecutor(max_workers=max(1, max_workers))

    def submit(executor: Executor, item: BatchItem) -> Any:
        if use_processes:
            return executor.submit(_process_worker, item, options, render)
        return executor.submit(_convert_one, converter, item, options, render)

    total = len(items)
    failed = 0
    done = 0
    started = time.monotonic()

    def report(o: BatchOutcome) -> None:
        nonlocal failed, done
        done += 1
        tag = f"[{done}/{total}]"
        if o.ok:
            extra = f", {o.warnings} warning(s)" if o.warnings else ""
            extra += f", {o.message}" if o.message else ""
            print(
                f"{tag} ok    {o.item.source} -> {o.item.target} ({o.seconds:.1f}s{extra})",
                file=sys.stderr,
            )
        else:
            failed += 1
            print(f"{tag} FAIL  {o.item.source}: {o.message}", file=sys.stderr)

    pending = list(items)
    # After a worker process dies (a crash in a native library, out of memory)
    # the rest run one at a time, so the file that kills a worker is known and
    # reported while the others still get converted.
    one_at_a_time = False
    try:
        while pending:
            executor = make_executor(1 if one_at_a_time else workers)
            try:
                if one_at_a_time:
                    while pending:
                        report(submit(executor, pending[0]).result())
                        pending.pop(0)
                else:
                    futures = {submit(executor, i): i for i in pending}
                    for fut in as_completed(futures):
                        report(fut.result())
                        pending.remove(futures[fut])
            except BrokenProcessPool:
                _stop(executor)
                if one_at_a_time:
                    report(
                        BatchOutcome(pending.pop(0), False, "worker process crashed")
                    )
                else:
                    one_at_a_time = True
                    print(
                        "A worker process crashed; converting the remaining "
                        f"{len(pending)} file(s) one at a time.",
                        file=sys.stderr,
                    )
                continue
            executor.shutdown(wait=True)
    except BaseException as exc:
        _stop(executor)
        if not isinstance(exc, KeyboardInterrupt):
            raise
        print(
            f"\nInterrupted: {done} of {total} file(s) done, "
            f"{len(pending)} not converted.",
            file=sys.stderr,
        )
        return 130

    print(
        f"Converted {total - failed} of {total} file(s) in "
        f"{time.monotonic() - started:.1f}s"
        + (f"; {failed} failed." if failed else "."),
        file=sys.stderr,
    )
    return 1 if failed else 0


def _stop(executor: Executor) -> None:
    """Drop queued work and kill worker processes without waiting."""
    if isinstance(executor, ProcessPoolExecutor):
        for proc in list(getattr(executor, "_processes", {}).values()):
            try:
                proc.terminate()
            except Exception:  # noqa: BLE001 - best effort
                pass
    try:
        executor.shutdown(wait=False, cancel_futures=True)
    except TypeError:  # pragma: no cover - cancel_futures needs Python 3.9
        executor.shutdown(wait=False)

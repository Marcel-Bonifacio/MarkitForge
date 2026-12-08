<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/markitforge-logo-dark.svg">
    <img alt="MarkitForge" src="assets/brand/markitforge-logo-light.svg" width="440">
  </picture>
</p>

# MarkitForge

Turns PDFs, Word, Excel, PowerPoint, web pages and other files into Markdown. Use it as a desktop app, a command, a Python library or an MCP server.

MarkitForge is a fork of [microsoft/markitdown](https://github.com/microsoft/markitdown). Code written for MarkItDown keeps working: `from markitforge import MarkItDown` is an alias, and `markitdown.plugin` plugins still load.

MarkitForge is licensed under the [Apache License, Version 2.0](https://github.com/Marcel-Bonifacio/MarkitForge/blob/main/LICENSE-APACHE). Portions derived from [MarkItDown](https://github.com/microsoft/markitdown), Copyright © Microsoft Corporation, remain licensed under the [MIT License](https://github.com/Marcel-Bonifacio/MarkitForge/blob/main/LICENSE). See [License and attribution](#license-and-attribution).

> [!IMPORTANT]
> MarkitForge reads and fetches whatever the process it runs in can reach. On a server, check untrusted input first; see [Security](#security).

## Desktop app

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/gui-home-dark.jpg">
  <img alt="MarkitForge start screen: one card per supported format" src="assets/screenshots/gui-home-light.jpg" width="800">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/gui-dark.jpg">
  <img alt="MarkitForge: a converted PDF shown as rendered Markdown next to the file list" src="assets/screenshots/gui-light.jpg" width="800">
</picture>

Drop files in, read the result, download the `.md`. Everything runs on your computer; nothing is uploaded unless you turn on an online model.

**Without a terminal:** open `packages/markitforge-gui/launchers/` and double-click `MarkitForge.command` (macOS) or `MarkitForge.bat` (Windows). The first start installs what it needs into a private folder, which takes a few minutes; later starts take seconds. Python 3.10 or newer must be installed ([python.org](https://www.python.org/downloads/)).

**From a terminal:**

```bash
git clone https://github.com/Marcel-Bonifacio/MarkitForge.git
cd MarkitForge
pip install -e 'packages/markitforge[all]' -e packages/markitforge-gui
markitforge-gui
```

The app can also convert whole folders, show the original beside the Markdown, let you edit the Markdown before saving, keep a history across restarts, and read scanned pages or describe pictures with a local Ollama model or an online service. Options and the HTTP API are described in [packages/markitforge-gui/README.md](packages/markitforge-gui/README.md). Installers (`.dmg`, Windows `.zip`) are built by the release workflow; see [packaging/](packaging/).

## What is different from MarkItDown

PDF
- Text comes out in reading order on multi-column pages.
- Tables are found on every page: ruled, borderless, with merged cells, and continued across pages.
- Headings come from the PDF outline when there is one, otherwise from fonts and spacing.
- Running headers and footers are removed. Wrapped lines are joined and end-of-line hyphens undone.
- Scanned pages can be read with `--ocr`. Pictures can be saved as files or described by a model. Formulas can be written as LaTeX.
- [Docling](https://github.com/docling-project/docling) can be used as the PDF engine.

Office files
- Excel: blank cells stay blank, whole numbers stay whole, a title row above a table becomes a caption, several tables on one sheet are kept apart, hidden sheets are skipped unless asked for.
- Word: page markers, document properties, optional headers and footers.
- Tables with merged cells can be written as HTML (`--table-format auto`) so nothing is lost.

More formats
- `.doc`, `.rtf`, `.odt`, `.odp`, `.ods`, `.ppt`, `.wpd` and Apple `.pages`, `.numbers`, `.key` through LibreOffice.
- `.eml` email, `.mht` and `.mhtml` web archives (what OneNote and Word export), `.tsv`.

Output
- Every result carries `metadata`, `pages`, `assets` and `warnings`; `--json` prints them all.
- `--page-markers` puts `<!-- page N -->` between pages, slides or sheets; `--pages 1-3,7` keeps only those.
- For retrieval pipelines: `--chunks` writes JSON Lines chunks with heading path and page range, `--front-matter` adds YAML metadata, `--assets-dir` saves images as files.

Working with it
- Whole folders at once: `markitforge docs/ -r --glob "*.pdf" -o out/ -j 4`.
- A config file for defaults, limits and the model provider: `~/.config/markitforge/config.toml`.
- Progress callbacks and cancellation in the Python API, `--progress` on the command line.
- Magika is optional, so the core install is lighter.

Safety
- Limits on zip bombs, huge PDFs, PDFs packed with hidden text, oversized pictures sent to OCR, model calls and downloads; a guard against requests to internal addresses; LibreOffice runs sandboxed. Details in [SECURITY.md](SECURITY.md).

MCP server
- `convert_to_file` keeps large documents out of the conversation; `get_document_info` and `list_supported_formats` are new; `convert_to_markdown` takes `pages` and `max_chars`.

A [benchmark](benchmarks/) scores tables, headings, reading order and leftover junk on fixed documents and runs in CI. The formats are listed in [docs/FORMATS.md](docs/FORMATS.md); `markitforge --list-formats` shows what works on your machine.

## Installation

MarkitForge needs Python 3.10 to 3.14. It is not on PyPI yet, and the `markitforge` names there are unclaimed, so install from this repository only.

```bash
git clone https://github.com/Marcel-Bonifacio/MarkitForge.git
cd MarkitForge
python -m venv .venv && source .venv/bin/activate   # or: uv venv && source .venv/bin/activate
pip install -e 'packages/markitforge[all]'
```

Install the other packages from the same checkout so pip never looks the core up on PyPI:

```bash
pip install -e packages/markitforge-gui   # the desktop app
pip install -e packages/markitforge-mcp   # the MCP server
pip install -e packages/markitforge-ocr   # OCR through a vision model
```

To convert `.doc`, `.rtf`, OpenDocument and Apple iWork files, install [LibreOffice](https://www.libreoffice.org/download/) as well.

## Command line

```bash
markitforge report.pdf                       # Markdown to standard output
markitforge report.pdf -o report.md
cat report.pdf | markitforge -x pdf          # from a pipe, with a type hint

markitforge report.pdf --page-markers        # <!-- page N --> between pages
markitforge slides.pptx --pages 2-4          # only these pages
markitforge report.pdf --json > report.json  # markdown, metadata, pages, warnings
markitforge plan.docx --table-format auto    # HTML only for merged cells
markitforge ./inbox -r --glob "*.pdf" -o ./markdown -j 4
markitforge paper.pdf --pdf-backend docling  # needs: pip install docling
markitforge --list-formats
```

Scanned pages and pictures:

```bash
# Tesseract on this computer (pip install 'markitforge[ocr]' and the tesseract program)
markitforge scan.pdf --ocr --ocr-engine tesseract
# A vision model behind an OpenAI-compatible API, here a local Ollama
markitforge scan.pdf --ocr --llm-base-url http://localhost:11434/v1 --llm-model llama3.2-vision
# Describe pictures and write PDF formulas as LaTeX with an online model
export OPENAI_API_KEY=...
markitforge paper.pdf --describe-images --transcribe-formulas --llm-model gpt-4o
```

Other flags: `--include-hidden-sheets`, `--include-headers-footers`, `--no-magika`, `--fetch-timeout`, `--max-download-mb`, `--overwrite`, `--progress`. `markitforge --help` lists them all.

Settings you use every time can go in `~/.config/markitforge/config.toml` (or a file named by `MARKITFORGE_CONFIG`). Flags on the command line win; `--no-config` ignores the file.

```toml
[defaults]
page_markers = true
table_format = "auto"

[limits]
max_pdf_pages = 2000
max_pdf_chars = 1000000          # characters of text per PDF; 0 = no limit
max_image_pixels = 20000000      # per picture sent to OCR
block_private_networks = true

[llm]
base_url = "http://localhost:11434/v1"
model = "llama3.2-vision"
api_key_env = "OPENAI_API_KEY"   # the name of the variable; keys never go in the file
```

For retrieval pipelines:

```bash
markitforge report.pdf --chunks heading --chunk-size 800 > report.jsonl
markitforge report.pdf --front-matter --assets-dir report_assets -o report.md
markitforge ./docs -r -o ./out --chunks tokens --chunk-overlap 80
```

Each chunk line has `text`, `tokens`, `heading_path`, `page_start`, `page_end`, `source` and `title`. In Python: `result.chunks(by="heading", max_tokens=800)`, `result.front_matter()`, `result.save_assets("dir")`.

## Optional dependencies

`[all]` installs every optional dependency. To install only some:

```bash
pip install -e 'packages/markitforge[pdf, docx, pptx]'
```

The extras:

* `[pptx]` PowerPoint files
* `[docx]` Word files
* `[xlsx]` Excel files
* `[xls]` older Excel files
* `[pdf]` PDF files
* `[outlook]` Outlook messages
* `[az-doc-intel]` Azure Document Intelligence
* `[az-content-understanding]` Azure Content Understanding
* `[audio-transcription]` audio transcription of wav and mp3 files
* `[youtube-transcription]` fetching YouTube video transcription

## Plugins

Plugins are off by default. To list the installed ones:

```bash
markitforge --list-plugins
```

To enable plugins use:

```bash
markitforge --use-plugins path-to-file.pdf
```

Search GitHub for `#markitforge-plugin` to find plugins. `packages/markitforge-sample-plugin` shows how to write one.

### markitforge-ocr

Reads the text in pictures embedded in PDF, Word, PowerPoint and Excel files, using the same `llm_client` and `llm_model` as image descriptions. It needs no extra machine-learning libraries.

Install:

```bash
pip install -e packages/markitforge-ocr  # from the repo checkout
pip install openai  # or any OpenAI-compatible client
```

Then pass the same `llm_client` and `llm_model` you would use for image descriptions:

```python
from markitforge import MarkitForge
from openai import OpenAI

md = MarkitForge(
    enable_plugins=True,
    llm_client=OpenAI(),
    llm_model="gpt-4o",
)
result = md.convert("document_with_images.pdf")
print(result.markdown)
```

Without an `llm_client` the plugin loads but does nothing, and the built-in converter runs as usual.

Pictures larger than 40 megapixels or 20 MB are not sent to the model. The plugin skips them with a warning and keeps the rest of the document. Change the caps with `max_image_pixels` and `max_image_bytes` in `convert()` or under `[limits]` in the config file; 0 removes a cap.

More in [packages/markitforge-ocr/README.md](packages/markitforge-ocr/README.md).

## Azure services

### Azure Content Understanding

[Azure Content Understanding](https://learn.microsoft.com/azure/ai-services/content-understanding/) is a paid cloud service that converts documents, images, audio and video, and can pull named fields out of them (invoice amounts, receipt dates, contract clauses) with [prebuilt](https://learn.microsoft.com/azure/ai-services/content-understanding/concepts/prebuilt-analyzers) or [custom](https://learn.microsoft.com/azure/ai-services/content-understanding/how-to/customize-analyzer-content-understanding-studio?tabs=portal) analyzers. The fields come back as YAML front matter. It is the only converter here that handles video.

| | Built-in converters | Document Intelligence | Content Understanding |
|---|---|---|---|
| Runs | on your computer | in Azure | in Azure |
| Named fields | no | `docintel_model_id`, query fields | analyzer fields |
| Audio and video | audio only, basic | no | both |
| Cost | none | per API call | per API call |

Install: `pip install -e 'packages/markitforge[az-content-understanding]'`

```bash
markitforge report.pdf --use-cu --cu-endpoint "<content_understanding_endpoint>"
export MARKITFORGE_CU_ENDPOINT="<content_understanding_endpoint>"   # then --use-cu alone is enough
```

```python
from markitforge import MarkitForge

md = MarkitForge(cu_endpoint="<content_understanding_endpoint>")
result = md.convert("report.pdf")   # the analyzer is picked by file type
result = md.convert("meeting.mp4")
result = md.convert("call.wav")
print(result.markdown)
```

With a custom analyzer:

```python
md = MarkitForge(
    cu_endpoint="<content_understanding_endpoint>",
    cu_analyzer_id="my-invoice-analyzer",
)
result = md.convert("invoice.pdf")
print(result.markdown)
# ---
# contentType: document
# fields:
#   VendorName: CONTOSO LTD.
#   InvoiceDate: '2019-11-15'
# ---
# <!-- page 1 -->
# ...
```

A custom `cu_analyzer_id` is used only for the file types its modality supports; other types fall back to the prebuilt analyzer for their type. Every call that goes to Content Understanding is billed, so restrict it to the formats you need:

```python
from markitforge.converters import ContentUnderstandingFileType

md = MarkitForge(
    cu_endpoint="<content_understanding_endpoint>",
    cu_file_types=[ContentUnderstandingFileType.PDF],
)
```

### Azure Document Intelligence

To convert with Azure Document Intelligence:

```bash
export AZURE_API_KEY="<document_intelligence_api_key>"
markitforge path-to-file.pdf -o document.md -d -e "<document_intelligence_endpoint>"
```

The endpoint can also be set once in the environment, so callers only need `-d`:

```bash
export MARKITFORGE_DOCINTEL_ENDPOINT="<document_intelligence_endpoint>"
markitforge path-to-file.pdf -o document.md -d
```

If `AZURE_API_KEY` is not set, MarkitForge uses `DefaultAzureCredential`.

Select a model, configure analysis add-ons, or request fields from the CLI:

```bash
markitforge document.pdf --use-docintel \
  --endpoint "<document_intelligence_endpoint>" \
  --docintel-model-id prebuilt-layout \
  --docintel-features "ocrHighResolution,styleFont" \
  --docintel-query-fields "Title,Author"
```

No analysis add-ons are enabled by default. Use `--docintel-features` to opt in,
or `--docintel-features none` to explicitly request no add-ons. Analysis add-ons
and query fields apply only to OCR-supported inputs such as PDFs and images.

Available feature values are `barcodes`, `formulas`, `keyValuePairs`,
`languages`, `ocrHighResolution`, and `styleFont`. The `formulas`,
`ocrHighResolution`, and `styleFont` features incur additional charges, as does
the `queryFields` add-on, which is priced differently from the other add-ons.
See the
[Document Intelligence add-on documentation](https://learn.microsoft.com/azure/ai-services/document-intelligence/concept/add-on-capabilities?view=doc-intel-4.0.0)
and [pricing](https://azure.microsoft.com/pricing/details/document-intelligence/)
for details.

See [how to create a Document Intelligence resource](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/how-to-guides/create-document-intelligence-resource?view=doc-intel-4.0.0).

## Python


```python
from markitforge import MarkitForge

md = MarkitForge()  # enable_plugins=True loads installed plugins
result = md.convert("test.xlsx")
print(result.markdown)
```

Structured results and options:

```python
from markitforge import MarkitForge

md = MarkitForge(fetch_timeout=(5, 30), max_download_bytes=50 * 1024**2)
result = md.convert("report.pdf", page_markers=True, table_format="auto")

result.metadata          # {"title": ..., "author": ..., "page_count": 12, ...}
result.pages             # [DocumentSection(index=1, kind="page", markdown=...), ...]
result.warnings          # ["Page 4 has no text layer; it may be a scan. ..."]
result.select_pages("1-3")   # Markdown for pages 1 to 3 only
result.to_dict()         # everything, JSON-ready
```

Progress and cancel (for UIs and long batches):

```python
import threading
from markitforge import MarkitForge, ConversionCancelled

stop = threading.Event()
def on_progress(event):          # ProgressEvent(stage, current, total, message)
    print(event.stage, event.current, event.total)

try:
    result = MarkitForge().convert("big.pdf", progress=on_progress, cancel_event=stop)
except ConversionCancelled:
    print("stopped")             # call stop.set() from another thread to cancel
```

Document Intelligence conversion in Python using an API key:

```python
from azure.core.credentials import AzureKeyCredential
from markitforge import MarkitForge

md = MarkitForge(
    docintel_endpoint="<document_intelligence_endpoint>",
    docintel_credential=AzureKeyCredential("<document_intelligence_api_key>"),
)
result = md.convert("test.pdf")
print(result.markdown)
```

Omit `docintel_credential` to use `AZURE_API_KEY` when it is set, or
`DefaultAzureCredential` otherwise.

Configure the model, analysis add-ons, and structured query fields:

```python
from azure.ai.documentintelligence.models import DocumentAnalysisFeature
from markitforge import MarkitForge

md = MarkitForge(
    docintel_endpoint="<document_intelligence_endpoint>",
    docintel_model_id="prebuilt-layout",
    docintel_features=[
        DocumentAnalysisFeature.OCR_HIGH_RESOLUTION,
        DocumentAnalysisFeature.STYLE_FONT,
    ],
    docintel_query_fields=["Title", "Author"],
)
result = md.convert("test.pdf")
print(result.markdown)
```

Omit `docintel_features` or set `docintel_features=[]` to request no analysis
add-ons. When query fields are provided, MarkitForge automatically enables the
required `queryFields` add-on.
Models that return structured fields prepend them to the Markdown as YAML front
matter. A single document uses a top-level `fields` mapping. When the service
returns multiple documents, the front matter instead contains a `documents`
list in service order, with a separate `fields` mapping for each document.
Documents without extracted fields retain an empty mapping in that list; no
front matter is emitted when all documents have empty fields. Selection groups
are represented as lists of selected values.

For image descriptions from a vision model, pass `llm_client` and `llm_model`:

```python
from markitforge import MarkitForge
from openai import OpenAI

client = OpenAI(max_retries=5)
md = MarkitForge(llm_client=client, llm_model="gpt-4o", llm_prompt="optional custom prompt")
result = md.convert("example.jpg")
print(result.markdown)
```

`max_retries` controls the OpenAI client's automatic retries for retryable errors (the default is 2); `5` allows up to six attempts with backoff. See the [OpenAI SDK retry documentation](https://github.com/openai/openai-python#retries).

If any attempt succeeds, image conversion continues normally. If the client raises an error after exhausting its retries, or encounters a non-retryable error, MarkitForge tries other applicable converters and raises `FileConversionException` only if none succeeds.

## Docker

```sh
docker build -t markitforge:latest .
docker run --rm -i markitforge:latest < ~/your-file.pdf > output.md
```

## Contributing

Open an issue before starting anything large. By contributing you agree your work is released under the Apache License 2.0 (see [NOTICE](NOTICE)). Fixes that also apply to MarkItDown are worth sending to [microsoft/markitdown](https://github.com/microsoft/markitdown) as well.

Welcome here: better output from the existing converters, bug fixes, speed and safety improvements, the command line, the MCP server, the desktop app, tests and documentation. New file formats are added with care, because each one brings dependencies; a format can also ship as a plugin outside this repository (see `packages/markitforge-sample-plugin`, and tag the repository `#markitforge-plugin`). Hosted services, web APIs and other applications built on MarkitForge belong in their own projects that depend on the `markitforge` package.

### Tests

```sh
cd packages/markitforge
pip install hatch
hatch test
pre-commit run --all-files   # before opening a pull request
```

Each other package has its own `tests/` folder; run `pytest` inside it.

## Security

MarkitForge reads and fetches with the privileges of the process it runs in, like `open()` or `requests.get()`.

- Do not pass untrusted input straight to MarkitForge from a server. Check file paths and URL schemes first, and block private, loopback and link-local addresses.
- `MarkitForge(block_private_networks=True)`, or `MARKITFORGE_BLOCK_PRIVATE_URLS=1`, refuses URLs that resolve to internal addresses, on every redirect. It checks and then connects, so a hostile DNS server can still race it; on public servers also restrict outgoing traffic at the network level. Downloads are limited by `max_download_bytes` (512 MB), `fetch_timeout` and `fetch_deadline` (300 s).
- Call the narrowest method that fits: `convert_local()` for files, `convert_response()` with your own `requests` call for URLs, `convert_stream()` for bytes. `convert()` accepts all of them.
- Image descriptions, speech transcription and the Azure converters call web services. For local-only use, leave those extras out.

Limits, sandboxing and how to report a problem are in [SECURITY.md](SECURITY.md).

## License and attribution

MarkitForge is a fork of [MarkItDown](https://github.com/microsoft/markitdown) by Microsoft Corporation, taken at upstream commit `ed17895` and carrying the fixes up to MarkItDown v0.1.10. It uses two licenses:

| Code | License | File |
|---|---|---|
| Code from MarkItDown | **MIT**, Copyright (c) Microsoft Corporation. The original notice and text are unchanged. | [LICENSE](LICENSE) |
| New MarkitForge code, and MarkitForge's changes to MarkItDown files | **Apache License 2.0**, Copyright 2026 MarkitForge contributors | [LICENSE-APACHE](LICENSE-APACHE), [NOTICE](NOTICE) |

Each source file has an `SPDX-License-Identifier` header: `Apache-2.0` for new files, `MIT AND Apache-2.0` for MarkItDown files that MarkitForge changed, and `MIT` (or no header) for MarkItDown files that were only renamed. Every package ships the license files that apply to it. Code adapted from [dwml](https://github.com/xiilei/dwml) (Apache-2.0) is listed in [ThirdPartyNotices.md](packages/markitforge/ThirdPartyNotices.md).

If you redistribute MarkitForge, keep `LICENSE`, `LICENSE-APACHE` and `NOTICE` with it.

MarkitForge is an independent project. It is not affiliated with, sponsored by, or endorsed by Microsoft.

## Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of Microsoft
trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/en-us/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or imply Microsoft sponsorship.
Any use of third-party trademarks or logos are subject to those third-party's policies.

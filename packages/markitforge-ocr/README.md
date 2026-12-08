# MarkitForge OCR Plugin

> Part of [MarkitForge](https://github.com/Marcel-Bonifacio/MarkitForge), a fork of [MarkItDown](https://github.com/microsoft/markitdown) (MIT, Copyright (c) Microsoft Corporation). This package is derived from the MarkItDown OCR plugin; see `LICENSE`, `LICENSE-APACHE` and `NOTICE`.

A MarkitForge plugin that reads text out of images in PDF, DOCX, PPTX and XLSX files with a vision LLM.

It uses the same `llm_client` / `llm_model` as image descriptions and adds no ML libraries or binaries.

## What it does

- OCR for images in PDF, Word, PowerPoint and Excel files.
- Full-page OCR for scanned PDF pages.
- Recognised text is inserted where the image was, so the surrounding structure is kept.

## Installation

Needs the `markitforge` core from the same checkout (it provides the Office image hooks).

```bash
pip install -e packages/markitforge -e packages/markitforge-ocr  # from the repo checkout; not on PyPI yet
```

The plugin uses whatever OpenAI-compatible client you already have. Install one if you don't have it yet:

```bash
pip install openai
```

## Usage

### Command Line

```bash
markitforge document.pdf --use-plugins --llm-model gpt-4o
```

### Python API

Pass `llm_client` and `llm_model` to `MarkitForge()` exactly as you would for image descriptions:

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

Without `llm_client` the plugin loads but does nothing; the built-in converter runs instead.

### Custom Prompt

To change the OCR prompt:

```python
md = MarkitForge(
    enable_plugins=True,
    llm_client=OpenAI(),
    llm_model="gpt-4o",
    llm_prompt="Extract all text from this image, preserving table structure.",
)
```

### Other clients

Any client with the OpenAI API shape works, for example Azure OpenAI:

```python
from openai import AzureOpenAI

md = MarkitForge(
    enable_plugins=True,
    llm_client=AzureOpenAI(
        api_key="...",
        azure_endpoint="https://your-resource.openai.azure.com/",
        api_version="2024-02-01",
    ),
    llm_model="gpt-4o",
)
```

## How It Works

When `MarkitForge(enable_plugins=True, llm_client=..., llm_model=...)` is called:

1. MarkitForge discovers the plugin via the `markitforge.plugin` entry point group
2. It calls `register_converters()`, forwarding all kwargs including `llm_client` and `llm_model`
3. The plugin creates an `LLMVisionOCRService` from those kwargs
4. Four OCR converters are registered at priority -1.0, ahead of the built-in converters at 0.0.

When a file is converted:

1. The OCR converter accepts the file
2. It extracts embedded images from the document
3. Each image is sent to the LLM with an extraction prompt
4. The returned text is placed alongside document content (XLSX images follow their sheet's table)
5. If the LLM call fails, conversion continues without that image's text

### Size limits

Large pictures cost memory to decode and tokens to send. Two caps apply to every picture before it reaches the model:

| Limit | Default | Checked |
|---|---|---|
| `max_image_pixels` | 40,000,000 | Before a PDF page or region is rendered, and before an embedded picture is decoded |
| `max_image_bytes` | 20 MB | Before a picture is sent to the model |

A picture over a cap is skipped with a `RuntimeWarning`. In Word, PowerPoint and Excel files it stays as the native image. Pass the caps to `convert()` or set them under `[limits]` in the config file; 0 removes a cap.

```python
md.convert("scan.pdf", max_image_pixels=80_000_000, max_image_bytes=0)
```

The DOCX, PPTX, and XLSX converters subclass their core counterparts and override the same semi-private `_image_to_html` method. Core handles native content, preprocessing, and placement; the plugin supplies escaped OCR HTML, which passes through the shared HTML-to-Markdown renderer. PDF uses its separate existing pipeline.

## Supported File Formats

### PDF

- Embedded images are extracted by position (via `page.images` / page XObjects) and OCR'd inline, interleaved with the surrounding text in vertical reading order.
- Pages with no text layer are rendered at 300 DPI and sent to the LLM whole.
- PDFs that pdfplumber/pdfminer cannot open (for example a truncated EOF) are retried through pypdfium2 page rendering.

### DOCX

- Inherits core DOCX preprocessing, styles, math, and Mammoth conversion.
- Mammoth provides each embedded image to `_image_to_html`. OCR fragments are inserted into the document's HTML before Markdown rendering, not substituted into finished Markdown.
- Block fragments split enclosing paragraphs where necessary and remain inside their table cell or list item. Table-cell line breaks follow the shared HTML converter's existing limitations.

### PPTX

- Picture shapes, placeholder shapes with images, and images inside groups are all supported.
- Inherits core shape ordering, native text, tables, charts, and speaker notes.
- Slide text uses the core converter's line breaks and its handling of empty titles and notes.
- If an `llm_client` is configured, the LLM is asked for a description first; OCR is used as the fallback when no description is returned.

### XLSX

- Inherits core workbook repair and table rendering; images are read from the same repaired workbook.
- Images are listed under a `### Images in this sheet:` section after the sheet's data table — they are not interleaved into the table rows.
- Sheet heading spacing follows the core converter; no new cell-position labels are added.
- Legacy `.xls` files remain handled by the existing core converter, without image OCR.

### Output format

Every extracted OCR block is wrapped as:

```text
*[Image OCR]
<extracted text>
[End OCR]*
```

For Office formats, recognized text is escaped as literal HTML text before Markdown rendering. Markdown escaping and line breaks therefore follow the shared HTML converter: for example, underscores may be backslash-escaped, and direct converter results use Markdown hard breaks. `MarkitForge` subsequently strips trailing whitespace from each output line. Empty recognition retains the native image representation (XLSX normally omits images).

Repeated image bytes are recognized once per conversion, while the result is placed at every occurrence. The cache is not shared across documents or service overrides.

## Troubleshooting

### OCR text missing from output

The most likely cause is a missing `llm_client` or `llm_model`. Verify:

```python
from openai import OpenAI
from markitforge import MarkitForge

md = MarkitForge(
    enable_plugins=True,
    llm_client=OpenAI(),   # required
    llm_model="gpt-4o",    # required
)
```

### Plugin not loading

Confirm the plugin is installed and discovered:

```bash
markitforge --list-plugins   # should show: ocr
```

### A picture was skipped

A warning such as `Page 3 image 0 skipped: ... max_image_pixels` means the picture was over a size cap. Raise `max_image_pixels` or `max_image_bytes` for that conversion if the picture is needed; see [Size limits](#size-limits).

### API errors

LLM API errors become warnings and the conversion continues. Check the API key, the quota, and that the model accepts images.

For Office OCR, a service-reported error emits a warning and retains native image rendering. Exceptions raised by custom OCR services propagate from direct converter calls; `MarkitForge` can retry another applicable converter through its normal fallback behavior.

## Development

### Running Tests

```bash
cd packages/markitforge-ocr
pytest tests/ -v
```

### Building from Source

```bash
git clone https://github.com/Marcel-Bonifacio/MarkitForge.git
cd markitforge
pip install -e 'packages/markitforge[docx,pptx,xlsx]' -e packages/markitforge-ocr
```

## Contributing

See the [MarkitForge repository](https://github.com/Marcel-Bonifacio/MarkitForge) for how to contribute.

## License

MIT AND Apache-2.0: the parts derived from MarkItDown are MIT (see [LICENSE](LICENSE)), the MarkitForge changes are Apache-2.0 (see [LICENSE-APACHE](LICENSE-APACHE) and [NOTICE](NOTICE)). Each source file states its license in an SPDX header.

## Changelog

See the root [CHANGELOG.md](../../CHANGELOG.md).

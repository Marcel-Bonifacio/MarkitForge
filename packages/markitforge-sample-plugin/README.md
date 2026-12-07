# MarkitForge Sample Plugin

> Part of [MarkitForge](https://github.com/Marcel-Bonifacio/MarkitForge), a fork of [MarkItDown](https://github.com/microsoft/markitdown) (MIT, Copyright (c) Microsoft Corporation). This package is derived from the MarkItDown sample plugin; see `LICENSE`.

This package shows how to write a MarkitForge plugin. Three parts matter:

First, implement your custom DocumentConverter:

```python
from typing import BinaryIO, Any
from markitforge import MarkitForge, DocumentConverter, DocumentConverterResult, StreamInfo, PRIORITY_SPECIFIC_FILE_FORMAT

class RtfConverter(DocumentConverter):

    def __init__(
        self, priority: float = PRIORITY_SPECIFIC_FILE_FORMAT
    ):
        super().__init__(priority=priority)

    def accepts(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> bool:

        # Implement logic to check if the file stream is an RTF file
        # ...
        raise NotImplementedError()


    def convert(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> DocumentConverterResult:

        # Implement logic to convert the file stream to Markdown
        # ...
        raise NotImplementedError()
```

Next, make sure your package implements and exports the following:

```python
# The version of the plugin interface that this plugin uses.
# The only supported version is 1 for now.
__plugin_interface_version__ = 1

# The main entrypoint for the plugin. This is called each time MarkitForge instances are created.
def register_converters(markitforge: MarkitForge, **kwargs):
    """
    Called during construction of MarkitForge instances to register converters provided by plugins.
    """

    # Register the converter
    markitforge.register_converter(RtfConverter())
```


Finally, create an entrypoint in the `pyproject.toml` file:

```toml
[project.entry-points."markitforge.plugin"]
sample_plugin = "markitforge_sample_plugin"
```

The key (`sample_plugin`) is the plugin's name as shown by `--list-plugins`; the value is the package that implements it.


## Installation

Install it from this folder:

```bash
pip install -e .
```

Check that MarkitForge sees it:

```bash
markitforge --list-plugins
```

Plugins are off by default; turn them on with `--use-plugins`:

```bash
markitforge --use-plugins path-to-file.rtf
```

In Python:

```python
from markitforge import MarkitForge

md = MarkitForge(enable_plugins=True)
result = md.convert("path-to-file.rtf")
print(result.markdown)
```

## Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of Microsoft
trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/en-us/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or imply Microsoft sponsorship.
Any use of third-party trademarks or logos are subject to those third-party's policies.

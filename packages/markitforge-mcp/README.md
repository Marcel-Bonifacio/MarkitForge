# markitforge-mcp

> Part of [MarkitForge](https://github.com/Marcel-Bonifacio/MarkitForge), a fork of [MarkItDown](https://github.com/microsoft/markitdown) (MIT, Copyright (c) Microsoft Corporation). This package is derived from MarkItDown's MCP server; MarkItDown parts are MIT (`LICENSE`), MarkitForge changes are Apache-2.0 (`LICENSE-APACHE`, `NOTICE`).

> [!IMPORTANT]
> The `markitforge-mcp` package is meant for **local use**, with local trusted agents. In particular, when running the MCP server with Streamable HTTP or SSE, it binds to `localhost` by default, and is not exposed to other machines on the network or Internet. In this configuration, it is meant to be a direct alternative to the STDIO transport, which may be more convenient in some cases. Do not bind the server to other interfaces without reading [Security Considerations](#security-considerations).


`markitforge-mcp` is an MCP server for MarkitForge over stdio, Streamable HTTP or SSE.

Tools: `convert_to_markdown`, `convert_to_file`, `get_document_info` and `list_supported_formats`. URIs may be `http:`, `https:`, `file:` or `data:`.

## Installation

From the repo checkout:

```bash
pip install -e 'packages/markitforge[all]' -e packages/markitforge-mcp  # from the repo checkout; not on PyPI yet
```

## Usage

Over stdio (default):

```bash
markitforge-mcp
```

Over Streamable HTTP and SSE:

```bash
markitforge-mcp --http --host 127.0.0.1 --port 3001
```

## Running in Docker

To run `markitforge-mcp` in Docker, build the Docker image from the repository root (so the core package comes from this checkout):
```bash
docker build -f packages/markitforge-mcp/Dockerfile -t markitforge-mcp:latest .
```

And run it using:
```bash
docker run -it --rm markitforge-mcp:latest
```
That is enough for remote URIs. For local files, mount the folder into the container:

```bash
docker run -it --rm -v /home/user/data:/workdir markitforge-mcp:latest
```

`/home/user/data/example.txt` is then `/workdir/example.txt` inside the container.

## Accessing from Claude Desktop

For Claude Desktop, use the Docker image.

Follow [these instructions](https://modelcontextprotocol.io/quickstart/user#for-claude-desktop-users) to access Claude's `claude_desktop_config.json` file.

Edit it to include the following JSON entry:

```json
{
  "mcpServers": {
    "markitforge": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "markitforge-mcp:latest"
      ]
    }
  }
}
```

With a mounted folder:

```json
{
  "mcpServers": {
    "markitforge": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "-v",
        "/home/user/data:/workdir",
        "markitforge-mcp:latest"
      ]
    }
  }
}
```

## Debugging

Debug with MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Open the inspector at the address it prints (for example `http://localhost:5173/`). For stdio, choose the `STDIO` transport and enter `markitforge-mcp` as the command. For Streamable HTTP, choose that transport and enter `http://127.0.0.1:3001/mcp` as the URL. For SSE, choose that transport and enter `http://127.0.0.1:3001/sse` as the URL. Then click `Connect`, open the `Tools` tab, click `List Tools` and run `convert_to_markdown` on any valid URI.

## Security Considerations

The server has no authentication and runs with the privileges of the user running it. Over SSE / Streamable HTTP it binds to `localhost` by default, but any process or user on the same machine can still reach it. Do not bind it to other interfaces unless you accept that risk.

MarkitForge adds these guards:

| Guard | stdio (default) | HTTP / SSE (default) | Change with |
|---|---|---|---|
| `file:` URIs | allowed anywhere | **off** | `--allow-file-root DIR` (repeatable) or `MARKITFORGE_MCP_FILE_ROOTS`; `--no-file-access` |
| URLs on private / loopback / link-local / cloud-metadata addresses (also checked on every redirect hop) | allowed | **blocked** | `--block-private-urls` (stdio), `--allow-private-urls` (HTTP), or `MARKITFORGE_BLOCK_PRIVATE_URLS=1` |
| Download limits | 512 MB, 60 s read timeout, 300 s total, 10 redirects | same | library options |
| `convert_to_file` | writes only new files (no overwrite, no symlink following, mode 0600) into a private per-user folder | same | `MARKITFORGE_MCP_OUTPUT_DIR` |

An agent that reads untrusted documents can be prompt-injected into fetching URLs or reading files. Over stdio, consider `--allow-file-root` and `--block-private-urls`, or run the server in a sandbox (container or VM) that limits files and network access.

## Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of Microsoft
trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/en-us/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or imply Microsoft sponsorship.
Any use of third-party trademarks or logos are subject to those third-party's policies.

# LHS Studio

**Run and review local model experiments.**

LHS Studio is an early open-source tool for running local models, observing response time and token counts, keeping run records and reviewing outcomes. The first release is a compact Ollama prompt runner. It does not include MPhil supervisor implementations, thesis material, private traces, benchmark tasks or unpublished results.

> **Status:** alpha. The first public edition is an infrastructure preview. Do not rely on it for sensitive code or production workloads.

## What it does

- Local browser interface and single-user Python service
- Local Ollama model discovery and inference
- One model run at a time, with a configurable output-token cap
- SQLite run history with prompt, response, runtime and token counts
- Local result review and JSON export

## Requirements

- Windows 10/11, macOS, or Linux
- Python 3.11+
- Ollama, running locally
- A locally installed Ollama model

## Quick start

~~~powershell
git clone https://github.com/mpumz/lhs-studio.git
Set-Location lhs-studio
python studio/server.py
~~~

Open http://127.0.0.1:8765. The service binds to loopback and creates `studio/data/runs.sqlite3`. Run records stay on your machine and are excluded from Git.

Check that Ollama is running with `ollama list`. Install a model separately if needed, then select its local tag in the interface. The current alpha sends a prompt directly to Ollama. It does not execute tools, shell commands or long-horizon tasks.

## Safety and data

Prompts and model responses are saved in the local SQLite database. Inspect them before sharing an export. Keep the service on localhost. Do not expose it to a network. This alpha has no authentication and is intended for one local user.

Credentials belong in environment variables or a local ignored configuration file. Never commit keys, `.env` files, traces, run databases or private task data. Review every archive before sharing it. Run outputs may contain source code and prompts.

## Research extensions

Future releases may add repeatable task packs, sandboxed tools, independent grading, agent traces and policy extensions. These capabilities are not implemented in this alpha. Research policies, detection algorithms, training data and research results are maintained separately.

## Development

~~~powershell
python -m unittest discover -s tests -v
~~~

The application uses Python's standard library. See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [docs/architecture.md](docs/architecture.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).

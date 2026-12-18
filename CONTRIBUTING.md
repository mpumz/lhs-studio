# Contributing

Thanks for your interest in LHS Studio. This repository is an alpha research tool.

## Before opening an issue

- Include operating system, Python version, Ollama version and relevant Docker version.
- Remove API keys, private prompts, benchmark answers, personal paths and run traces.
- Describe expected and observed behavior and include a minimal reproduction.

## Pull requests

1. Discuss major features before implementation.
2. Keep changes focused and add tests for behavior.
3. Never include credentials, private datasets, benchmark solutions or unpublished research results.
4. Run `python -m unittest discover -s tests -v`.
5. Explain the compatibility and security impact.

## Scope

The public project focuses on experiment infrastructure. Research-specific supervisor algorithms belong in separately reviewed extensions.

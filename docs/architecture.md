# Architecture

~~~text
Browser UI
  -> loopback Python standard-library HTTP server
  -> one-at-a-time request guard
  -> local Ollama /api/generate endpoint
  -> response and timing/token metadata
  -> local SQLite run history
  -> browser review and JSON export
~~~

The first alpha intentionally implements a single prompt-to-response request. The service fetches installed model names from Ollama, sends the chosen model a prompt with a `num_predict` cap, and records the response with Ollama's prompt token, output token, load, evaluation and total duration counters. Run metadata and prompts are stored in `studio/data/runs.sqlite3`.

This release does not yet provide tool execution, task packs, an agent loop, supervisor policy hooks, independent grading, repeatable benchmark orchestration or resource telemetry. These are future engineering work. Research policies, task data, hidden tests and results remain outside this repository.

## Boundaries

- Bind the service to loopback.
- Keep provider credentials in the host process.
- The server binds only to loopback and has no authentication.
- The app does not execute model-generated commands.
- Prompts and outputs are retained locally until the user removes the SQLite database.
- Review JSON exports before sharing because they contain prompt and response text.

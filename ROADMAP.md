# Roadmap

This is where parseback is heading, in order. It is a plan and not a promise, and what users report comes first. To
discuss any of it, or to add something, [start a discussion](https://github.com/nulleondev/parseback/discussions).

## Next

- **Run more models in the engines.** vLLM and SGLang [serve one small model](docs/evidence.md#engines) with a derived
  template. Other formats come next, and TRL.
- **[`check --engine vllm`](https://github.com/nulleondev/parseback/issues/3).** Say if an engine will refuse a
  template before you start the server, since each accepts a little less than Transformers does.
- **[Apertus](https://github.com/nulleondev/parseback/issues/6).** It writes calls in a way that is refused today.
  Most cases can be done, but a pattern gets some wrong. For somebody who likes puzzles, not for a first contribution.

## Later

- **An option to forgive mistakes of the model**, such as a call that is not closed before the next one starts.
- **[A warning](https://github.com/nulleondev/parseback/issues/4) when the instructions of a chat template show a
  different format from the one it prints**, as in Falcon 3.
- **Arguments as nested tags**, for MiniMax M3.
- **A GitHub Action** that runs `parseback check` in the repository of a model.
- **[A report as JSON](https://github.com/nulleondev/parseback/issues/2)**, for tools that want to read it. This is a
  good first issue.

## Not planned

- Repairing invalid JSON. Other tools do this well, and they can run after the parser.
- Parsers for a single model. The point of a `response_template` is that nobody has to write those.
- Running models. parseback only needs the chat template.

# Changelog

All notable changes to this project are written here. The format is that of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

Before 1.0, a minor version may change the Python API, the exit codes or the statuses of the report. The derived
templates may improve in any version, so pin the version if you need the same bytes every time.

## [Unreleased]

### Added

- `parseback check --json` prints the probe outcomes as machine-readable JSON, with unchanged exit codes.

## [0.1.0] - 2026-12-22

First version.

### Added

- `parseback derive` works out the `response_template` of a model from its chat template, proves it by round trip, and
  saves it in `tokenizer_config.json`.
- `parseback check` proves a `response_template` that already exists.
- The same in Python, as `parseback.derive` and `parseback.check`, for tokenizers, processors, directories, `.jinja`
  files and models on the Hub.
- Support for calls written as JSON, alone, in tags or in a list; as a name followed by JSON; as a pair of tags for
  every argument; and as a list of Python calls.

[Unreleased]: https://github.com/nulleondev/parseback/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/nulleondev/parseback/releases/tag/v0.1.0

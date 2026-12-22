# Evidence

What has been measured, how to measure it again, and what has not been measured.

## Text that models wrote

The Berkeley Function Calling Leaderboard (BFCL) [publishes](https://github.com/HuanzhiMao/BFCL-Result) what every
model replied and which replies its own code judged to be right. That makes a test that does not depend on parseback:
people wrote the answers, models wrote the replies, and somebody else's code compared them.

For each of these models, [`benchmarks/bfcl.py`](../benchmarks/bfcl.py) derives a `response_template` from its chat
template, reads with it every reply that BFCL says is right, and compares the calls with BFCL's answer. It covers the
categories `simple_python`, `parallel`, `multiple`, `parallel_multiple` and `irrelevance`, where the right answer is not
to call anything.

| Model | Right replies | Read right | With calls | Read right |
| --- | ---: | ---: | ---: | ---: |
| [Qwen/Qwen3-32B](https://huggingface.co/Qwen/Qwen3-32B) | 1,130 | 1,129 | 938 | 938 |
| [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) | 1,133 | 1,133 | 937 | 937 |
| [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | 1,147 | 1,146 | 934 | 933 |
| [Salesforce/xLAM-2-32b-fc-r](https://huggingface.co/Salesforce/xLAM-2-32b-fc-r) | 1,141 | 1,141 | 937 | 937 |
| [Salesforce/xLAM-2-3b-fc-r](https://huggingface.co/Salesforce/xLAM-2-3b-fc-r) | 1,046 | 1,046 | 881 | 881 |
| [BitAgent/BitAgent-Bounty-8B](https://huggingface.co/BitAgent/BitAgent-Bounty-8B) | 1,117 | 1,117 | 885 | 885 |
| [Nanbeige/Nanbeige4-3B-Thinking-2511](https://huggingface.co/Nanbeige/Nanbeige4-3B-Thinking-2511) | 1,105 | 1,105 | 903 | 903 |
| [ibm-granite/granite-4.0-350m](https://huggingface.co/ibm-granite/granite-4.0-350m) | 936 | 935 | 752 | 752 |
| [ibm-granite/granite-3.2-8b-instruct](https://huggingface.co/ibm-granite/granite-3.2-8b-instruct) | 209 | 209 | 0 | 0 |
| [katanemo/Arch-Agent-32B](https://huggingface.co/katanemo/Arch-Agent-32B) | 204 | 204 | 0 | 0 |
| [katanemo/Arch-Agent-3B](https://huggingface.co/katanemo/Arch-Agent-3B) | 173 | 173 | 0 | 0 |
| **Total** | **9,341** | **9,338** | **7,167** | **7,166** |

The last two columns are the ones to look at. The other 2,174 replies call no tool, and to read those right it is
enough to find nothing.

About the three that are not read right:

- In two, the model wrote a call that is not JSON, such as `{"total_outcomes": 2**3}`, to a question that needed no
  call. BFCL counts that as no call, which is right. The parser of Transformers raises an error.
- In one, the calls are read exactly as the model wrote them. The model passed an empty list, which BFCL's code
  accepts and the simpler comparison of `bfcl.py` does not.

The last three models have fewer replies, and none with calls, because BFCL publishes those already parsed, not as
text.

To run it again: `uv run benchmarks/bfcl.py`. It takes the data and the models at fixed commits, and downloads about
16 MB the first time. No model is run.

### What this leaves out

- All of these models write calls as JSON, either in tags or in a list. For formats like the ones of GLM, MiniMax,
  Qwen3 Coder or Gemma 4 there is no such data, so for them there is only the proof by round trip.
- **Models that were left out.** For most models BFCL writes its own prompt and ignores the chat template, so their
  replies say nothing about it. Falcon 3 was left out for another reason: its chat template asks for calls in one form
  and prints them in another, and the model follows what it is asked. Of the replies that BFCL says are right, the
  derived template reads 99 of 1,027 for the 10B model and 45 of 725 for the 3B one. [Limits](limits.md) tells more.

## Engines

[`benchmarks/engines.py`](../benchmarks/engines.py) asks a running engine for tool calls, takes the tokens that the
model wrote, and compares what the engine made of them with what Transformers does. It asks everything twice, for a
whole answer and for a stream. [A workflow](../.github/workflows/engines.yml) runs it on a CPU, with
[Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca) and the template
that parseback derives for it.

| Engine | Replies | With calls | With reasoning | Read the same |
| --- | ---: | ---: | ---: | ---: |
| vLLM 0.35.0 | 12 | 10 | 6 | 12 |
| SGLang 1.0.1 | 12 | 10 | 6 | 12 |

The calls have lists, objects, quotes, markup, a tool with a hyphen in its name, and two calls in one reply. Blanks at
the start and the end of the reasoning and the content are not compared.

This is one small model and one format, calls as JSON in tags. There is no CPU image of SGLang 1.0.1, so its source was
installed in the image of 1.0.0.

## The readers that engines already have

vLLM and SGLang have readers of their own, each written for a family of models. For the replies with calls of the first
section, [`benchmarks/readers.py`](../benchmarks/readers.py) compares three ways to read them: with the reader for the
family, with the derived template in the same engine, and, in SGLang, with what `--tool-call-parser auto` chooses. It
calls the functions that the servers call for a whole answer. No server and no model is run.

vLLM 0.35.0:

| Model | With calls | Reader for this family | Read right | `hf`, derived template |
| --- | ---: | --- | ---: | ---: |
| Qwen3-32B | 938 | `hermes` | 937 | 938 |
| Qwen3-8B | 937 | `hermes` | 937 | 937 |
| Qwen3-4B-Instruct-2507 | 934 | `hermes` | 933 | 933 |
| xLAM-2-32b-fc-r | 937 | `xlam` | 937 | 937 |
| xLAM-2-3b-fc-r | 881 | `xlam` | 881 | 881 |
| BitAgent-Bounty-8B | 885 | `xlam` | 885 | 885 |
| Nanbeige4-3B-Thinking-2511 | 903 | `hermes` | 903 | 903 |
| granite-4.0-350m | 752 | `granite4` | 752 | 752 |
| **Total** | **7,167** |  | **7,165** | **7,166** |

SGLang 1.0.1:

| Model | With calls | Reader for this family | Read right | `auto` | `response_template`, derived template |
| --- | ---: | --- | ---: | ---: | ---: |
| Qwen3-32B | 938 | `qwen` | 938 | 938 | 938 |
| Qwen3-8B | 937 | `qwen` | 937 | 937 | 937 |
| Qwen3-4B-Instruct-2507 | 934 | `qwen` | 933 | 0 | 933 |
| xLAM-2-32b-fc-r | 937 | best of 50 | 0 | 0 | 937 |
| xLAM-2-3b-fc-r | 881 | best of 50 | 0 | 0 | 881 |
| BitAgent-Bounty-8B | 885 | best of 50 | 0 | 0 | 885 |
| Nanbeige4-3B-Thinking-2511 | 903 | `qwen` | 903 | 0 | 903 |
| granite-4.0-350m | 752 | `qwen` | 752 | 0 | 752 |
| **Total** | **7,167** |  | **4,463** | **1,875** | **7,166** |

What this says, and what it does not:

- **Where the right reader exists and you know which one it is, a derived template does as well, not better.** The one
  reply of difference in vLLM is a reasoning that quotes `<tool_call>`, which its `qwen3` reader takes for the end of
  the reasoning.
- **The difference is where there is none.** xLAM and BitAgent write their calls as a list without tags. None of the 50
  readers of SGLang reads it.
- `auto` knows Qwen3 by the `enable_thinking` option in its chat template, and does not recognize the other six models.
  It was given their tokenizers as they are published, without a derived template.
- The documentation of vLLM names the reader for xLAM and for Granite 4.0. For the other models we took one that reads
  most, so the numbers show each engine at its best.
- The one reply that everybody gets wrong for Qwen3-4B is the empty list from above: it is `bfcl.py` that is too strict.
- All of these calls are JSON, and all of these replies are right. It says nothing about other formats, about broken
  replies or about streaming.

The script tells how to install each engine and run it. [The workflow](../.github/workflows/engines.yml) does the same.

## Chat templates of real models

[Models](models.md) has the round trip for 89 models. They were picked by hand to cover as many formats and publishers
as possible, and none was left out for its result. The ones that you may miss there need a sign-in or have no chat
template on the Hub.

To run it again: `uv run benchmarks/models.py`. With `--latest` it uses the newest revision of every model.

## Random messages

`tests/test_properties.py` sends random messages through every format of the test suite: text with any symbol, numbers,
and lists and objects inside each other. It only leaves out messages that contain the delimiters of the format.

## Replies that never end

`tests/test_hostile.py` cuts a reply at every token, repeats the last tokens or whitespace from there on, and feeds the
result to the parser in small pieces. No reply of 6,000 characters may take more than a second. The slowest takes less
than 0.2 seconds on a laptop.

## What has not been measured

- TRL with a derived template, from end to end.
- vLLM and SGLang serving other models and other formats than the one above, or on a GPU.
- The readers of the engines while the model writes, or with calls that are not JSON.

# How it works

parseback has two halves that know nothing about each other. One **derives** a `response_template` by looking at what
the chat template prints. The other **proves** a `response_template`, whoever wrote it, by sending messages through
the chat template and back. A mistake in the first half shows up in the second.

```
model ──► chat.py ──► ChatFormat ──┬──► probe.py + layout.py + calls.py ──► infer.py ──► response_template
                                   │                                                            │
                                   └──► prove.py ◄──────────────────────────────────────────────┘
                                            │
                                            └──► Report
```

| Module | What it does |
| --- | --- |
| `chat.py` | Finds the chat template of a model, wherever it is, and prints messages with it as Transformers does |
| `probe.py` | The marked messages, and the ways in which chat templates want to get a tool call |
| `layout.py` | Where a reply starts and ends, and what delimits its reasoning and its content |
| `calls.py` | How calls are written, and the field of the `response_template` that reads them |
| `infer.py` | Puts the `response_template` together |
| `prove.py` | The round trip |
| `api.py`, `cli.py` | `derive`, `check` and `save`, in Python and on the command line |
| `text.py` | Cutting text at marks and tags, without ever splitting a tag |

## Deriving

### Marks instead of parsing Jinja

Chat templates are programs. parseback does not try to understand them: it runs them, on messages where every value is
a made-up word that no chat template contains, such as `zqcontent` or `zqkeya`. Wherever such a word comes out, that is
where the chat template puts this part of the message. The text between two marks is the format.

For instance, a message with one call to `zqnamea` prints this in Qwen3 Coder:

```
<tool_call>
<function=zqnamea>
<parameter=zqkeya>
zqvala
</parameter>
<parameter=zqkeyb>
zqvalb
</parameter>
</function>
</tool_call><|im_end|>
```

### Differences tell what is fixed

One text is not enough. It does not tell whether `<tool_call>` opens each call or the list of all calls, or whether a
number next to a name is an index. So parseback prints a few messages that differ in one thing, and compares them:

- one call and two calls, for what separates calls and what surrounds all of them
- the prompt and the history, for the header of a reply and for what the prompt writes in the name of the model, such
  as an opening `<think>`
- content alone and content with a call, for templates that wrap one but not the other
- a text and a number as the value of an argument, for templates that write the type next to it
- a value with markup, for templates that quote it, as in `<![CDATA[...]]>`

### Five ways to write a call

The arguments decide which of the content parsers of the standard can read a call:

| What is found around the arguments | Function in `calls.py` | Content parser |
| --- | --- | --- |
| A JSON value that also holds the name | `_json_calls` | `json` |
| JSON after the name, maybe with bare keys or odd quotes | `_named_calls` | `json` |
| A pair of tags for every argument | `_tagged_calls` | `xml-inline` |
| `name(key=value)` inside a list | `_python_calls` | `python-call-list` |
| `name(key=value)` on each line between two tags | `_python_lines` | `xml-inline` with JSON values |

For calls on separate lines, content ends at the opening tag. A newline after `)` can then start another call.
The parser reads each quoted string in one piece, so `tags=["a, b=1"]` is a single argument.

When none fits, parseback raises `Underivable` and says why. It never falls back to something that only looks right.

### Dialects

Chat templates also differ in what they take. Some want the arguments as an object and others as a JSON text; some fail
without a `content`, some print calls only once there is a result, and Kimi K2 reads the name of the tool from the id
of the call. `find_dialect` tries these ways one by one until the chat template prints a call in full.

### Reasoning switches

If the chat template reads `enable_thinking` or `thinking`, everything is derived once for each value, because what a
prompt opens depends on them. The candidate that reads the most is kept, and the proof covers all the values.

## Proving

For each of the 20 probes in `prove.py`, the prover

1. prints the conversation and the prompt that comes before the reply,
2. takes from the printed text what the model would have had to write after that prompt,
3. gives the prompt and that text to `ResponseParser` of Transformers: in one piece, one character at a time, and
   without the token that ends the turn, because engines remove it, and
4. compares the message that comes out with the one that went in, with the ids of its calls if the format has them.

Step 2 has one subtlety. Many chat templates leave the reasoning out of past turns, but the model still writes it. When
the prompt opens a reasoning, the prover adds it to the reply with the delimiter that closes it.

The two halves must not make the same mistake, so the probes do not look like the marks. One of them calls a tool whose
name has every letter and every digit, because a pattern that leaves one out reads most names, and nobody would notice.

If a message does not come back, the prover prints the message that did come out. If both give the very same text, no
parser could tell them apart, and the probe is `ambiguous` instead of `fail`. This is how a chat template that writes a
list as `['a', 'b']`, exactly like the text `"['a', 'b']"`, shows up.

## Bounded patterns

The regular expressions that parseback writes must be safe to run on whatever a model produces. Models get stuck and
repeat themselves, and engines parse on their server. While text streams in, the parser holds back what may still
become a delimiter and searches it again for each new token, so a pattern that could hold the whole reply would stall
every other request. That is why all that repeats in a delimiter has a limit, even whitespace, why no pattern starts
with optional whitespace, and why a value in tags also ends where the next one starts. `tests/test_hostile.py` feeds
the parser with replies that loop at every possible point.

## The tests

- `tests/formats/` has one small chat template for each way of writing calls, written for this project, next to the
  `response_template` that it must lead to.
- `tests/test_quirks.py` has what makes real chat templates hard, each cut down to a few lines and named after a model
  that does it.
- `tests/test_prove.py` damages templates that were right and expects the proof to notice.
- `tests/test_properties.py` sends random messages through every format with Hypothesis.
- [`benchmarks/`](../benchmarks) does the same with real models: `models.py` with their chat templates, and `bfcl.py`
  with what they wrote. They need a connection, so they are not part of the test suite.

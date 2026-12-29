# Limits

## It reads what the chat template prints, not what the model writes

Normally these are the same, because models are trained on text that comes from their chat template. When they are
not, parseback cannot know, and its proof will still pass.

- **Instructions that contradict the template.** The chat template of Falcon 3 asks the model to write
  `{"name": ..., "arguments": ...}`, but prints past calls as `{"function": {"name": ..., "arguments": ...}}`. The
  derived template reads the second form, and the model writes the first. [Evidence](evidence.md) has the numbers.
- **Models that make mistakes.** A call that is not valid JSON does not parse. In formats with tags, a value that the
  model forgets to close is still read. More tolerance may come as an option.

A quick check is worth it for any model: ask it for a tool call, and give the reply to `parse_response`.

## The chat template has to print tool calls

Some do not, although the model can call tools. SmolLM3 and Granite 3.3 only describe in words how to call, and Phi-4
mini does not even do that. parseback says so, and derives a template for the rest of the message.

## Ambiguous formats

If a chat template prints the list `["a", "b"]` like Python does, as `['a', 'b']`, that is also how it prints the text
`"['a', 'b']"`. Nobody can tell them apart from the text alone. The report calls this `ambiguous`. It happens with
lists and objects inside arguments in Seed-OSS, MiniCPM5 and Llama 4.

In gpt-oss it is the content next to a tool call: its chat template prints it in the channel of the reasoning.

## Formats that do not work yet

| Format | Models | What happens |
| --- | --- | --- |
| The name of the tool as a JSON key, `{"get_weather": {...}}` | Apertus | refused |
| A chat template that wants its tools without `{"type": "function", "function": ...}` around them | Apertus | refused |
| Objects and lists written as nested tags | MiniMax M3 | those arguments fail |
| Keys without quotes, when they have symbols, as in `{$gt: 3}` | Gemma 4 | calls with such a key fail |
| A prompt that already writes the mark that opens a call | functionary 3.2 | messages with more than one part fail |
| A prompt that says more than the history before a reply | LongCat Flash, with `enable_thinking` | everything fails |
| Reasoning whose end the template never shows | Apriel 1.6 | refused |

The one of Gemma 4 is a limit of the parser, for which there is
[a fix](https://github.com/huggingface/transformers/pull/51763) that waits for review.

*Refused* means that parseback stops and says why. *Fails* means that it derives a template, the proof shows what does
not come back, and the exit code is 1. Help with any of these is welcome: see the [roadmap](../ROADMAP.md).

Models without a chat template on the Hub, like DeepSeek V3.2 and Kimi K3, give nothing to derive from.

For Python calls written one per line, parseback needs tags around the group and JSON values for the arguments.
Without the tags, two lines of example code in an ordinary message could be taken for calls.

## Text that looks like a delimiter

If the content of a message has the very text that ends it, such as `<|im_end|>` spelled out, it is cut there. That is
true for every parser that works on text. Transformers can also parse token ids, which tells them apart, and derived
templates work there as they are.

Inside an argument, a value in tags ends at its closing tag, or where the next argument starts. A value that contains
`</parameter>` cannot be written in such a format at all.

## Replies made of delimiters

The parser of Transformers looks for every delimiter again after each one that it finds. If a reply has thousands of
them, which only a stuck or a hostile model writes, and it is parsed at once, the time grows with the square of its
length: seconds instead of milliseconds for tens of thousands of characters. This is so for any `response_template`.
Text that is parsed piece by piece, while it streams in, does not have this problem.

The same happens inside a call, streaming or not, when a format has quotes of its own, like that of Gemma 4, and the
arguments have thousands of strings: 16,000 empty ones take about a second.

## Types of arguments

Formats with tags do not write types, so the parser needs the schema of the tools to know that `3` is a number. Without
`tools`, all values are text.

## What the engines do with it

vLLM's `hf` parser reads calls but cannot force them: it rejects requests with a required or a named tool choice, and
strict tools. If you need those, the parser that vLLM has for your model is the better choice, if there is one. Its
`beam` parser can force calls with a `response_template`, but is meant for Beam models. See
[Engines](engines.md#vllm).

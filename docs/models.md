# Models

What parseback reads of real models. Every row comes from running it on the chat template of that model, at the
revision that the row links to. [`benchmarks/models.py`](../benchmarks/models.py) writes this table and checks it.

- **Derived** is the proof of the `response_template` that parseback derives. There are 20 probes, which are
  messages that go through the chat template and back. They are repeated with every reasoning switch of the template,
  and the worst result counts.
- **Published** is the same proof for the `response_template` that the model already has, if it has one.
- *Skipped* means that the chat template cannot print that message, for instance because it leaves out the reasoning.
- *Ambiguous* means that the chat template prints two different messages as the same text, so nobody can tell them
  apart. See [Limits](limits.md).

The proof is about the chat template, not about the model: it says that what the template prints is read right.
[Evidence](evidence.md) has the numbers for text that models wrote.

Your model is not here? Run `parseback derive org/model`. To add it to the table, run
`uv run benchmarks/models.py org/model` and open a pull request.

| Model | Derived | Published |
| --- | --- | --- |
| [ai21labs/AI21-Jamba-Reasoning-3B](https://huggingface.co/ai21labs/AI21-Jamba-Reasoning-3B/tree/7524370414253301341370beba35e3d549cbf5f3) | 20 passed | none |
| [allenai/Olmo-3-7B-Instruct](https://huggingface.co/allenai/Olmo-3-7B-Instruct/tree/6e5971d9eba42665f5bd5a0fcf047f299ce1dccc) | 17 passed, 3 skipped | none |
| [allenai/Olmo-3.1-32B-Instruct](https://huggingface.co/allenai/Olmo-3.1-32B-Instruct/tree/ac0587e4a7744a551c059d8cd17ba220bc940dae) | 17 passed, 3 skipped | none |
| [arcee-ai/Trinity-Mini](https://huggingface.co/arcee-ai/Trinity-Mini/tree/e7fa016763d03089ab547c9ee19044980073669b) | 20 passed | none |
| [baidu/ERNIE-4.5-21B-A3B-Thinking](https://huggingface.co/baidu/ERNIE-4.5-21B-A3B-Thinking/tree/4341bb42644d5422859509fa25d41544c57181f8) | 16 passed, 4 skipped | none |
| [ByteDance-Seed/Seed-OSS-36B-Instruct](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/811c816cef800da6502fd2d8c6e2f133a62d8e91) | 16 passed, 4 ambiguous<br>ambiguous: typed arguments<br>ambiguous: null inside an argument<br>ambiguous: keys with symbols<br>ambiguous: argument that looks like a call | none |
| [deepseek-ai/DeepSeek-R1](https://huggingface.co/deepseek-ai/DeepSeek-R1/tree/56d4cbbb4d29f4355bab4b9a39ccb717a14ad5ad) | 20 passed | none |
| [deepseek-ai/DeepSeek-R1-0528](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528/tree/4236a6af538feda4548eca9ab308586007567f52) | 17 passed, 3 skipped | none |
| [deepseek-ai/DeepSeek-V3](https://huggingface.co/deepseek-ai/DeepSeek-V3/tree/e815299b0bcbac849fa540c768ef21845365c9eb) | 15 passed, 5 skipped | none |
| [deepseek-ai/DeepSeek-V3-0324](https://huggingface.co/deepseek-ai/DeepSeek-V3-0324/tree/e9b33add76883f293d6bf61f6bd89b497e80e335) | 17 passed, 3 skipped | none |
| [deepseek-ai/DeepSeek-V3.1](https://huggingface.co/deepseek-ai/DeepSeek-V3.1/tree/c0781d039fb7a1ba2abc4add0bdc293e92d2b8db) | 17 passed, 3 skipped | none |
| [deepseek-ai/DeepSeek-V4.1-Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/tree/314113f8a7dadb388215396ba5fbee2c610a04d6) | 20 passed | none |
| [google/gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it/tree/842da3794eaa0b77d5f08bae87a17459d91ff475) | 19 passed, 1 failed<br>fail: keys with symbols | 18 passed, 2 failed<br>fail: keys with symbols<br>fail: name with a hyphen and a dot |
| [HuggingFaceTB/SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/tree/fcdab600285a1a9288ed2b08a38e2499bb9cca79) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [ibm-granite/granite-3.3-8b-instruct](https://huggingface.co/ibm-granite/granite-3.3-8b-instruct/tree/51dd4bc2ade4059a6bd87649d68aa11e4fb2529b) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [ibm-granite/granite-4.0-350m](https://huggingface.co/ibm-granite/granite-4.0-350m/tree/bd8a1497065c0d6ba1ef19af6b0d2b14bacf71c2) | 17 passed, 3 skipped | none |
| [ibm-granite/granite-4.0-h-small](https://huggingface.co/ibm-granite/granite-4.0-h-small/tree/b8c0982bab7fde4eb48110f5a069527c008fab39) | 17 passed, 3 skipped | none |
| [ibm-granite/granite-4.1-8b](https://huggingface.co/ibm-granite/granite-4.1-8b/tree/1504002f650e656a0a3789d99574df12e3e94ed0) | 17 passed, 3 skipped | none |
| [inclusionAI/Ling-3.0-tiny](https://huggingface.co/inclusionAI/Ling-3.0-tiny/tree/9a98e35fe1c9ee255f78dd64771c7ae15a799481) | 20 passed | none |
| [inclusionAI/Ling-mini-2.0](https://huggingface.co/inclusionAI/Ling-mini-2.0/tree/a810f6416bc4e1e29c9d7f271dd2fa7e56e71eab) | 20 passed | none |
| [inclusionAI/Ring-mini-2.0](https://huggingface.co/inclusionAI/Ring-mini-2.0/tree/e807a1d16dc358dd7fcc46f0ad243a743adc2439) | 3 passed, 17 skipped<br>the chat template does not print tool calls | none |
| [internlm/Intern-S1-mini](https://huggingface.co/internlm/Intern-S1-mini/tree/0f25c8f60f4190a18dd6620c94bdccedbebc208d) | 20 passed | none |
| [kakaocorp/kanana-2-30b-a3b-instruct](https://huggingface.co/kakaocorp/kanana-2-30b-a3b-instruct/tree/bf0054a93f220c3da6a429450bac1fbfa64989cc) | 20 passed | none |
| [katanemo/Arch-Agent-3B](https://huggingface.co/katanemo/Arch-Agent-3B/tree/46927c9035dbbe46fa8c90f749df95bd72d1fe7a) | 17 passed, 3 skipped | none |
| [LGAI-EXAONE/EXAONE-4.0-1.2B](https://huggingface.co/LGAI-EXAONE/EXAONE-4.0-1.2B/tree/3abf2810673c7c0778df64a73c2d52eab32d91c4) | 17 passed, 3 skipped | none |
| [LGAI-EXAONE/EXAONE-4.0-32B](https://huggingface.co/LGAI-EXAONE/EXAONE-4.0-32B/tree/a1d54d1c148c30881ed27e035b650da489b51b92) | 17 passed, 3 skipped | none |
| [LGAI-EXAONE/K-EXAONE-236B-A23B](https://huggingface.co/LGAI-EXAONE/K-EXAONE-236B-A23B/tree/61e6d578eb102b578e5704e2916ac841df9eca0a) | 20 passed | none |
| [LiquidAI/LFM2-1.2B](https://huggingface.co/LiquidAI/LFM2-1.2B/tree/40f3da0d0164913923aee9462c23077868b816a3) | 17 passed, 3 skipped | none |
| [LiquidAI/LFM2.5-1.2B-Instruct](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct/tree/b9d816ab510f9a28dca37cb182e9da8b0226e13c) | 20 passed | none |
| [MeetKai/functionary-small-v3.2](https://huggingface.co/MeetKai/functionary-small-v3.2/tree/f13dd71d48e2592da2e5768792ed1567885dced0) | 14 passed, 3 failed, 3 skipped<br>fail: two calls<br>fail: three calls, two to the same tool<br>fail: content and a call | none |
| [meituan-longcat/LongCat-Flash-Chat](https://huggingface.co/meituan-longcat/LongCat-Flash-Chat/tree/f0b8e8d7380330f450ca1fde4ec56823a514584c) | 20 failed<br>fail: content<br>fail: content with markup<br>fail: reasoning and content<br>fail: one call<br>and 16 more | none |
| [microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct/tree/cfbefacb99257ffa30c83adab238a50856ac3083) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [MiniMaxAI/MiniMax-M2](https://huggingface.co/MiniMaxAI/MiniMax-M2/tree/2a6104622dd83ee7e424e7d218736021a56745bd) | 20 passed | none |
| [MiniMaxAI/MiniMax-M2.1](https://huggingface.co/MiniMaxAI/MiniMax-M2.1/tree/369ab97103ad5fa93f79081d1733529520d408fa) | 20 passed | none |
| [MiniMaxAI/MiniMax-M2.5](https://huggingface.co/MiniMaxAI/MiniMax-M2.5/tree/36f171c15db66576b4b40a4011eb77fe9ac770c2) | 20 passed | none |
| [MiniMaxAI/MiniMax-M2.7](https://huggingface.co/MiniMaxAI/MiniMax-M2.7/tree/0a6536713b0b03f3be97494e5cf8d22f668a3164) | 20 passed | none |
| [MiniMaxAI/MiniMax-M3](https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/8f11016727d9e05be3ca12d45ce8ad88ccb2bafe) | 16 passed, 4 failed<br>fail: typed arguments<br>fail: null inside an argument<br>fail: keys with symbols<br>fail: argument that looks like a call | none |
| [mistralai/Devstral-Small-2-24B-Instruct-2512](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512/tree/d9ff3a2e073c5593f4d4fef4513eb067e862839f) | 17 passed, 3 skipped | 17 passed, 3 skipped |
| [mistralai/Ministral-3-8B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512/tree/d2ff65a33fc5f72d77a65a2bc366feefd44ca320) | 17 passed, 3 skipped | 17 passed, 3 skipped |
| [mistralai/Mistral-7B-Instruct-v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71) | 16 passed, 4 skipped | none |
| [mistralai/Mistral-Nemo-Instruct-2407](https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407/tree/04d8a90549d23fc6bd7f642064003592df51e9b3) | 16 passed, 4 skipped | none |
| [moonshotai/Kimi-K2-Instruct](https://huggingface.co/moonshotai/Kimi-K2-Instruct/tree/fd1984e2b7a3350dbf7305fe73a4ede25c14de50) | 17 passed, 3 skipped | none |
| [moonshotai/Kimi-K2-Thinking](https://huggingface.co/moonshotai/Kimi-K2-Thinking/tree/a51ccc050d73dab088bf7b0e2dd9b30ae85a4e55) | 19 passed, 1 skipped | none |
| [moonshotai/Kimi-K2.5](https://huggingface.co/moonshotai/Kimi-K2.5/tree/94b44e57fb4797fde1c1872bed70aef3c93a07f6) | 19 passed, 1 skipped | none |
| [moonshotai/Kimi-K2.6](https://huggingface.co/moonshotai/Kimi-K2.6/tree/7eb5002f6aadc958aed6a9177b7ed26bb94011bb) | 19 passed, 1 skipped | none |
| [NousResearch/Hermes-3-Llama-3.1-8B](https://huggingface.co/NousResearch/Hermes-3-Llama-3.1-8B/tree/896ea440e5a9e6070e3d8a2774daf2b481ab425b) | 16 passed, 4 skipped | none |
| [NousResearch/Hermes-4-14B](https://huggingface.co/NousResearch/Hermes-4-14B/tree/d6ce765c8b83f847357b98254be079afa0c6ca76) | 17 passed, 3 skipped | none |
| [nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16/tree/bf77c3174f68ad409e1c2aa60daeb46e32d1c606) | 20 passed | none |
| [nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/tree/2dc98e2afe4face0e4ce40972a915c45368bd34a) | 20 passed | none |
| [nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16/tree/77df655d5e9f8362164ed14dd8b48f8bce657498) | 20 passed | none |
| [nvidia/NVIDIA-Nemotron-Nano-9B-v2](https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2/tree/6533e8de2c68e4536bf7c411d7a3ce5734111476) | 20 passed | none |
| [openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b/tree/6cee5e81ee83917806bbde320786a8fb61efebee) | 16 passed, 1 ambiguous, 3 skipped<br>ambiguous: content and a call | none |
| [openbmb/MiniCPM5-1B](https://huggingface.co/openbmb/MiniCPM5-1B/tree/ac83f813ba7da263c51a9f3ec37c2072597e54af) | 16 passed, 4 ambiguous<br>ambiguous: typed arguments<br>ambiguous: null inside an argument<br>ambiguous: keys with symbols<br>ambiguous: argument that looks like a call | none |
| [openbmb/MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B/tree/d51d4c66ed6602a87bb6db31e61f0517e04cac22) | 16 passed, 4 ambiguous<br>ambiguous: typed arguments<br>ambiguous: null inside an argument<br>ambiguous: keys with symbols<br>ambiguous: argument that looks like a call | none |
| [ornith-ai/Ornith-1.5-9B](https://huggingface.co/ornith-ai/Ornith-1.5-9B/tree/489cb97981b8654bcfcf30ce1f94ed1b62e07b53) | 20 passed | none |
| [PrimeIntellect/INTELLECT-3](https://huggingface.co/PrimeIntellect/INTELLECT-3/tree/ff39d4a4688989f3f28868923d030c28e1b7d81c) | 20 passed | none |
| [Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/tree/a09a35458c702b33eeacc393d103063234e8bc28) | 17 passed, 3 skipped | none |
| [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/tree/cdbee75f17c01a7cc42f958dc650907174af0554) | 17 passed, 3 skipped | none |
| [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218) | 20 passed | none |
| [Qwen/Qwen3-Coder-30B-A3B-Instruct](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/tree/b2cff646eb4bb1d68355c01b18ae02e7cf42d120) | 17 passed, 3 skipped | none |
| [Qwen/Qwen3-Coder-Next](https://huggingface.co/Qwen/Qwen3-Coder-Next/tree/a7fbcb5c0e12d62a448eaa0e260346bf5dcc0feb) | 17 passed, 3 skipped | none |
| [Qwen/Qwen3-VL-8B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct/tree/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b) | 17 passed, 3 skipped | none |
| [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B/tree/c202236235762e1c871ad0ccb60c8ee5ba337b9a) | 20 passed | none |
| [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B/tree/1cda14dd71a3f47115850eb790f416f165da1cb5) | 20 passed | 20 passed |
| [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B/tree/37561816e66b5b9153b1b64c10968c18c1e6f4a0) | 20 passed | 20 passed |
| [Qwen/QwQ-32B](https://huggingface.co/Qwen/QwQ-32B/tree/976055f8c83f394f35dbd3ab09a285a984907bd0) | 20 passed | none |
| [rednote-hilab/dots.llm1.inst](https://huggingface.co/rednote-hilab/dots.llm1.inst/tree/d18d3ecfbb3c030d4be5fd911521d2d714bf7718) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [Salesforce/xLAM-2-3b-fc-r](https://huggingface.co/Salesforce/xLAM-2-3b-fc-r/tree/be83286f6a1a82c8bd4bfb751190271f58693f30) | 16 passed, 4 skipped | none |
| [ServiceNow-AI/Apriel-1.5-15b-Thinker](https://huggingface.co/ServiceNow-AI/Apriel-1.5-15b-Thinker/tree/e40960313dd03ca4a8220ee20bb6a986e0970f0a) | 17 passed, 3 skipped | none |
| [ServiceNow-AI/Apriel-1.6-15b-Thinker](https://huggingface.co/ServiceNow-AI/Apriel-1.6-15b-Thinker/tree/5810d5f1723032300131e677450d7f95a15a05e7) | not supported: the prompt ends with 'Here are my reasoning steps:', and the template does not show how the model goes on | none |
| [skt/A.X-4.0-Light](https://huggingface.co/skt/A.X-4.0-Light/tree/ba21c20ea1b31ded1ec3e2fb432335077dc4be98) | 17 passed, 3 skipped | none |
| [stepfun-ai/Step-3.5-Flash](https://huggingface.co/stepfun-ai/Step-3.5-Flash/tree/ab446a3de5e171ea341227e24bb1f090e1b771f7) | 20 passed | none |
| [swiss-ai/Apertus-8B-Instruct-2509](https://huggingface.co/swiss-ai/Apertus-8B-Instruct-2509/tree/b946d40447b2b597999b9c86d44bee0b452c919f) | not supported: the chat template does not render: "'dict object' has no attribute 'description'" | none |
| [Team-ACE/ToolACE-2-Llama-3.1-8B](https://huggingface.co/Team-ACE/ToolACE-2-Llama-3.1-8B/tree/06c43a399fa3a3e3d553d4f5b58f5f082a5b7cb8) | 14 passed, 6 skipped | none |
| [tencent/Hunyuan-A13B-Instruct](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/tree/290ddb9a56ed23c2c83a1c8081533e58925df952) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [tiiuae/Falcon-H1-7B-Instruct](https://huggingface.co/tiiuae/Falcon-H1-7B-Instruct/tree/41e72f27effbab80cd45b6e884688452253a3686) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [tiiuae/Falcon3-7B-Instruct](https://huggingface.co/tiiuae/Falcon3-7B-Instruct/tree/1e57a0ecd176c7c139f289c60a74e57f887c3dfb) | 17 passed, 3 skipped | none |
| [unsloth/Llama-3.2-1B-Instruct](https://huggingface.co/unsloth/Llama-3.2-1B-Instruct/tree/5a8abab4a5d6f164389b1079fb721cfab8d7126c) | 14 passed, 6 skipped | none |
| [unsloth/Llama-3.3-70B-Instruct](https://huggingface.co/unsloth/Llama-3.3-70B-Instruct/tree/99cd0d2c829e92a67c844f9144c2509632e5c87f) | 14 passed, 6 skipped | none |
| [unsloth/Llama-4-Scout-17B-16E-Instruct](https://huggingface.co/unsloth/Llama-4-Scout-17B-16E-Instruct/tree/afd8e498c87bda51c7ea8ec68ea2f7c066e6340b) | 12 passed, 4 ambiguous, 1 failed, 3 skipped<br>ambiguous: typed arguments<br>ambiguous: null inside an argument<br>ambiguous: keys with symbols<br>ambiguous: argument that looks like a call<br>fail: text with quotes and newlines | none |
| [upstage/Solar-Open-100B](https://huggingface.co/upstage/Solar-Open-100B/tree/1f591439b14055004d1a5d1a975608953a022fea) | 16 passed, 4 skipped | none |
| [watt-ai/watt-tool-8B](https://huggingface.co/watt-ai/watt-tool-8B/tree/e966e34a21f2cb17a6c3e8bc2209a2faed9268fb) | 2 passed, 18 skipped<br>the chat template does not print tool calls | none |
| [XiaomiMiMo/MiMo-V2-Flash](https://huggingface.co/XiaomiMiMo/MiMo-V2-Flash/tree/7bcd25152243a37043045e8196144c8b65e11494) | 20 passed | none |
| [zai-org/GLM-4.5-Air](https://huggingface.co/zai-org/GLM-4.5-Air/tree/a24ceef6ce4f3536971efe9b778bdaa1bab18daa) | 20 passed | none |
| [zai-org/GLM-4.6](https://huggingface.co/zai-org/GLM-4.6/tree/be72194883d968d7923a07e2f61681ea9a2826d1) | 20 passed | none |
| [zai-org/GLM-4.7-Flash](https://huggingface.co/zai-org/GLM-4.7-Flash/tree/7dd20894a642a0aa287e9827cb1a1f7f91386b67) | 20 passed | none |
| [zai-org/GLM-5.2](https://huggingface.co/zai-org/GLM-5.2/tree/cf457fa734ab149ffef225f80893eb38c6ff5cdc) | 20 passed | none |
| [zai-org/GLM-5.3](https://huggingface.co/zai-org/GLM-5.3/tree/ba32f8c19c8738e2c57c71798c601d477a7bf844) | 20 passed | none |
| [zai-org/GLM-5.3-Flash](https://huggingface.co/zai-org/GLM-5.3-Flash/tree/46a050bec13002ad29ee795c16e61cf4fa3c4a9c) | 20 passed | none |

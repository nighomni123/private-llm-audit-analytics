# What the 64K run measured

Hermes logged 79 timed model calls on the original 65,536-token single-slot deployment. The model was Qwen4-35B-A3B, abliterated IQ4_XS GGUF, served by llama.cpp on two T4 GPUs. Flash attention and multi-token prediction with draft depth two were enabled.

| Measurement | Result |
|---|---:|
| Output tokens across timed calls | 37,444 |
| Sum of API latencies | 1,110.2 s |
| Effective output rate | 33.7 tokens/s |
| Median API latency | 8.1 s |
| Calls with at least 500 output tokens | 22 |
| Effective rate on those calls | 45.4 tokens/s |
| Largest logged input | 65,285 tokens |
| Reported cached share of input | 96.0% |

The rates divide summed output tokens by summed API latency. They include prompt processing and transport. They exclude time spent executing local tools. The cache figure divides reported cached tokens by total input tokens, treating absent cache counts as zero. These are observations from one agent session. No raw prompts or logs are distributed.

Three compression intervals lasted 67.8, 28.1 and 38.9 seconds. Hermes recorded malformed tool arguments late in the run and its final response was truncated. The files survived, including a failing population check. Output limits and context capacity are separate constraints. A later 128K configuration is outside this measurement.

## Resuming the interrupted task

The original model server had a 65,536-token window. One request exceeded it at 67,424 tokens. Hermes also reported incomplete tool calls. The resumed session used the same model with a 131,072-token window and one slot. The first resumed request accepted 65,641 input tokens and produced 234 tokens in 101.2 seconds. That single request does not measure steady-state throughput. Larger context made room for the prompt, while correcting the generator required an explicit change to the row count.

# Where the work ran

![Local Python tools and hosted model](../assets/architecture.svg)

1. Hermes ran on a workstation with terminal and file tools. It sent model requests to an authenticated OpenAI-compatible endpoint.
2. A Cloudflare Worker forwarded traffic through a temporary tunnel to a private Kaggle GPU session. The notebook ran llama.cpp with Qwen4-35B-A3B on two T4 GPUs.
3. The model proposed code and tool calls. Hermes ran Python in the Audit Analytics workspace and returned selected tool output to the model. The original development session included sample synthetic rows.
4. The local scripts generated the ledger, flagged entries and built an Excel workbook. A separate evaluation step now reconciles the flags with the answer key.

The native Audit Analytics application did not score this experiment. The published Python reproduction runs offline after dependency installation. It needs no hosted model, GPU, account or secret.

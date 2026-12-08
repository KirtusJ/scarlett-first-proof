# Local one-shot control

G1 supplied only the matching theorem in run.json. The prompt used the body of the published First Proof System C prompt, removing its title and replacing the question placeholder. The input was a single user message. No candidate, review, repair, or tool result was supplied. The runtime was the same local Qwen2.5-1.5B-Instruct Q4_K_M and llama.cpp b13081 CPU server as in the pilot, with context 2048, temperature 0, seed 17 and an output cap of 1500 tokens.

The model exhausted the output cap while repeating LaTeX package declarations. The response contains no document body or mathematical argument. This was one local observation on a known theorem. The earlier matching review received an existing proof and performed a different task. These two runs cannot measure a gain from review or predict a First Proof score.

[Prompt source](https://1stproof.org/assets/docs/openai-system-c-prompt.txt) · [Settings and weights digest](run.json) · [Raw response and usage](response.json)

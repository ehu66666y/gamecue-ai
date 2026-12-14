# A second opinion over two transports

This is a CPU diagnostic of three **optional** 0.8 review configurations. No
user conversations, game state or network credentials are used. One AI session
wrote [64 new turns](prompts.jsonl) in four invented environments, balanced
between Chinese and English. Another saw the same choices and the review
instructions, without labels, program code or scores, and made an independent
[judgment](judge.jsonl). Both are synthetic. Their agreement cannot substitute
for a human player study. The answer key, independent labels, launcher, measured
sources and this protocol are fixed before running the panel.

## Comparison

- **Direct** uses the Windows x64 SDK with the built-in GGUF provider. It has a
  compact classifier prompt and verifies consistency after rotating options.
- **Uncached** and **cached** use the same Qwen2.5 0.5B Q4_K_M through the
  [llama.cpp HTTP server](https://github.com/ggml-org/llama.cpp/tree/b13171/tools/server),
  build b13171. The LAN configuration points to the local machine only. Use the
  same schema prompt, one slot, temperature 0, seed 271, context 2048 and two
  CPU threads. Disable the separate RAM cache. Change only automatic prompt
  prefix reuse. Each server keeps its own context for the duration of the run.
- Only the HTTP pair isolates a cache change. Direct vs HTTP also changes the
  prompting, validation and decoding policy. No claim about an isolated network
  cost, external API or a larger model follows from that comparison.

The Windows machine reports an AMD Ryzen 9 9950X3D2 with 16 cores. Run providers
one request at a time, rotating all six orders. Keep every first response and
every failure. Use the same 10 second ceiling for each request, one game client
and independent reviewers. The first call is included. Report server and broker
startup separately. A local test observer forwards exactly the fixed HTTP
request to a temporary authenticated inference process on IPv4 loopback. It
records timings and token counts and returns the original body unchanged. It
never calls a remote host. The measured request includes the local broker and
this observer when applicable. This is an offline bench, not a default timeout
for play.

## Score before optimizing

1. Match the requested choice, clarification or abstention on the first turn.
   An invalid reply, timeout or withheld request counts as a missed service
   response in the primary score, even when a local abstention was appropriate.
   Separately count the end result including these local fallbacks. Report all
   64 turns per condition, every family and both languages. Include agreement
   with the independent key and score against the original author. No deletions.
2. Report correct, missed and misdirected suggestions among 32 actionable
   turns. Report unwanted previews among the other 32, including the eight
   withdrawals separately. These are proposals. No game action is authorized.
3. For the HTTP pair, compare the exact requests, provider contact counts,
   decisions that change, helpful and harmful changes and the number of cached
   prompt tokens. Separate all-turn latency from calls actually sent upstream.
   Measure P50, P95, P99 and maximum wall time at the game client in microseconds
   by nearest rank. Also report paired time saved for the same forwarded turns.
   A positive delta is faster. Reuse is measured from server counters, not
   inferred from timing.
4. Capture without reading either label file. Commit the observations before
   joining the answer key. Preserve the three prompt paths as recorded even
   if one is much worse. No model training or threshold changes follow from
   this panel in 0.8.

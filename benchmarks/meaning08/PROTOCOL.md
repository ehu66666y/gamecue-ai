# Transfer S · what changes when a game publishes more than a name?

Six new simulated worlds contain four objects each. The 192 independently written prompts include 96 in English and 96 in simplified Chinese. The author and the second rater were separate AI sessions. A third session could see only public object names and the layout schema when it assigned the grid and named visible features. No play telemetry or external API is involved. The scene is a deliberately small test of interpretation, independent of throughput testing.

## Before inference

Freeze the C# grammar and coordination runtime, both encoders and the local Qwen reviewer by SHA-256. Keep the calibration from [advice08](../advice08/PROTOCOL.md), the alternative encoder views from [semantic08](../semantic08/README.md) and the four [scene conditions](../spatial08/README.md). Record all masked input digests, public layout and its receipt, reference key and independent review digests in this directory. Use UTF-16 code units for SDK limits. Reject repeated prompts after NFKC, case folding and removal of all non-alphanumeric characters, against both the prior index and E.

## Comparisons fixed in advance

1. Measure grammar, BGE, selective Qwen and Qwen on every eligible choice on the same observations. Retain failures and abstentions. This uses a 0.5B local reviewer for reproducibility. An external model could behave differently.
2. Compare the guarded multiple-label representation to single-label BGE using identical eligible slots. Verify the entire set of BGE scores against step 1. The representations share an encoder and count as a single family.
3. Compare labels alone, labels with coordinates, labels with attribute aliases and the full scene. The primary additional-data comparison is the full scene against labels alone. Report BGE followed by scene on abstention as the primary mixed policy, plus the other simulated combinations. Record any conflicts. The layout and bilingual vocabulary are authored inputs with a real setup cost.
4. Score the initial response across all 192 turns. One point requires the right route and, for a preview, the right target. Also report correct previews among all requests for a preview, false previews, wrong targets, cancellations, disagreements, useful and harmful changes. Do not compensate a failure with a successful second attempt. Keep all language and group splits together. No live action will be executed.
5. Measure cost by stage. Include load and cold-start information where available. An offline combination of decisions cannot measure end-to-end latency. A projected saving counts requests that would have been avoided. Never report it as a timed speedup. The exercise cannot certify devices, production reliability, large open worlds or physical motion.

Predictions are written and committed for every arm before joining the reference key. Capture-time label checks run in separate processes. Checksums let readers identify changes. They cannot establish the independence of the authors. Any later retuning is development work and needs another prospective test.

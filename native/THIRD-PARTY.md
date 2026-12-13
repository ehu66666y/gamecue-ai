# GameCue AI third-party notices

GameCue AI is authored by LSM with partial AI assistance and licensed under Apache-2.0. The following components have separate licenses. See the accompanying license files for their full terms.

The Windows build uses Godot 4.8, llama.cpp b13171, ggml, LLVM OpenMP and app-local Microsoft Visual C++ runtime files. Copyright notices for Godot, its components, llama.cpp, ggml and OpenMP accompany this file. Microsoft runtime components remain subject to the applicable Microsoft software terms.

The reference build can include the following unchanged weight files. Consult model-manifest.json for the actual packaged roles and digests. Fitted builds can instead contain quantized encoders and trained classification heads. See Models for the accompanying notices.

- Qwen2.5-0.5B-Instruct Q4_K_M from Qwen. Apache License 2.0. https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF
- BAAI bge-small-zh-v1.5, quantized by CompendiumLabs to Q8_0. MIT. https://huggingface.co/BAAI/bge-small-zh-v1.5 and https://huggingface.co/CompendiumLabs/bge-small-zh-v1.5-gguf

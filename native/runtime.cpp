#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <llama.h>
#include <ggml-backend.h>
#include "runtime.hpp"
#include <algorithm>
#include <atomic>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <cmath>
#include <filesystem>
#include <future>
#include <memory>
#include <mutex>
#include <stdexcept>

namespace gamecue {
namespace {
std::mutex gate;
std::atomic<bool> cancelled{false};
bool initialized = false;

// The lifecycle mutex serializes invocations. A panel shares one expiry across its CPU jobs.
std::atomic<int64_t> expires{0};
int64_t clock_us() {
    using namespace std::chrono;
    return duration_cast<microseconds>(steady_clock::now().time_since_epoch()).count();
}
bool stop_requested() {
    const auto end = expires.load(std::memory_order_relaxed);
    return cancelled.load(std::memory_order_relaxed) || (end && clock_us() >= end);
}
struct ScopedExpiry {
    explicit ScopedExpiry(int64_t end) { expires.store(end); }
    ~ScopedExpiry() { expires.store(0); }
};

void start_backend() {
    if (initialized) return;
    HMODULE module = nullptr;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
            GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, reinterpret_cast<LPCWSTR>(&gate), &module))
        throw std::runtime_error("Native module unavailable");
    std::wstring buffer(32768, L'\0');
    const auto size = GetModuleFileNameW(module, buffer.data(), static_cast<DWORD>(buffer.size()));
    if (size == 0 || size == buffer.size()) throw std::runtime_error("Module path invalid");
    buffer.resize(size);
    auto folder = std::filesystem::path(buffer).parent_path().u8string();
    llama_log_set([](ggml_log_level level, const char * msg, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::fputs(msg, stderr);
    }, nullptr);
    ggml_backend_load_all_from_path(folder.c_str());
    llama_backend_init();
    initialized = true;
}

struct Session {
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model{nullptr, llama_model_free};
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx{nullptr, llama_free};
    std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch{nullptr, llama_batch_ext_free};
    const llama_vocab * vocab = nullptr;
    bool encoder = false;
    std::vector<llama_token> prefix; // Only the fixed part of a ranking request.

    Session(const std::string& path, bool embeddings, int threads) {
        auto mp = llama_model_default_params();
        mp.n_gpu_layers = 0;
        mp.load_mode = LLAMA_LOAD_MODE_MMAP;
        model.reset(llama_model_load_from_file(path.c_str(), mp));
        if (!model) throw std::runtime_error("GGUF unavailable");
        encoder = llama_model_has_encoder(model.get());
        if (!embeddings && (!llama_model_has_decoder(model.get()) || encoder))
            throw std::runtime_error("Chat requires a decoder-only GGUF");
        vocab = llama_model_get_vocab(model.get());
        if (!vocab) throw std::runtime_error("GGUF missing tokenizer");

        auto params = llama_context_default_params();
        params.n_ctx = embeddings ? 512 : 1536;
        params.n_batch = params.n_ctx;
        params.n_ubatch = 512;
        params.n_threads = params.n_threads_batch = std::clamp(threads, 1, 8);
        params.embeddings = embeddings;
        params.offload_kqv = false;
        params.op_offload = false;
        params.abort_callback = [](void *) { return stop_requested(); };
        // Prefer GGUF sequence pooling metadata. Without metadata use mean for
        // bidirectional encoders and last-token pooling for causal embeddings.
        if (embeddings) {
            char architecture[128] = {}, pooling[32] = {};
            llama_model_meta_val_str(model.get(), "general.architecture", architecture, sizeof(architecture));
            const auto key = std::string(architecture) + ".pooling_type";
            llama_model_meta_val_str(model.get(), key.c_str(), pooling, sizeof(pooling));
            const std::string mode(pooling);
            if (mode == "1") params.pooling_type = LLAMA_POOLING_TYPE_MEAN;
            else if (mode == "2") params.pooling_type = LLAMA_POOLING_TYPE_CLS;
            else if (mode == "3") params.pooling_type = LLAMA_POOLING_TYPE_LAST;
            else if (mode.empty() || mode == "0")
                params.pooling_type = encoder ? LLAMA_POOLING_TYPE_MEAN : LLAMA_POOLING_TYPE_LAST;
            else throw std::runtime_error("Expected an embedding model with sequence pooling");
        }
        ctx.reset(llama_init_from_model(model.get(), params));
        if (!ctx) throw std::runtime_error("Unable to initialize context");
        batch.reset(llama_batch_ext_init(ctx.get()));
        if (!batch) throw std::runtime_error("No inference batch");
    }

    std::vector<llama_token> tokens(const std::string& text, bool special) {
        std::vector<llama_token> result(llama_n_ctx(ctx.get()));
        const int n = llama_tokenize(vocab, text.data(), static_cast<int>(text.size()),
            result.data(), static_cast<int>(result.size()), true, special);
        if (n < 1 || n > static_cast<int>(result.size())) throw std::runtime_error("Invalid token count");
        result.resize(n);
        return result;
    }

    void process(const llama_token * ids, int count, int position, bool embeddings) {
        if (stop_requested()) throw std::runtime_error("Cancelled");
        llama_batch_ext_clear(batch.get());
        for (int i = 0; i < count; ++i) {
            const int index = llama_batch_ext_add_token(batch.get(), 0, ids[i]);
            const llama_pos pos = position + i;
            if (index < 0 || !llama_batch_ext_set_pos(batch.get(), index, &pos))
                throw std::runtime_error("Invalid token position");
            if (embeddings) llama_batch_ext_set_output_embd(batch.get(), index, true);
            else llama_batch_ext_set_output_logits(batch.get(), index, i + 1 == count);
        }
        const auto type = encoder ? LLAMA_PROCESS_TYPE_ENCODE : LLAMA_PROCESS_TYPE_DECODE;
        if (llama_process(ctx.get(), type, batch.get()) != 0)
            throw std::runtime_error("Inference failed");
    }

    void reset() {
        prefix.clear();
        if (auto memory = llama_get_memory(ctx.get())) llama_memory_clear(memory, true);
    }

    std::string embed(const std::string& input) {
        auto ids = tokens(input, false);
        reset();
        process(ids.data(), static_cast<int>(ids.size()), 0, true);
        const float * values = llama_get_embeddings_seq(ctx.get(), 0);
        const int n = llama_model_n_embd_out(model.get());
        if (!values || n < 1 || n > 2048) throw std::runtime_error("Missing pooled embedding");
        std::string result("[");
        result.reserve(n * 14);
        for (int i = 0; i < n; ++i) {
            if (!std::isfinite(values[i])) throw std::runtime_error("Invalid embedding");
            char bytes[40];
            const auto value = std::to_chars(bytes, bytes + sizeof(bytes), values[i], std::chars_format::general, 8);
            if (value.ec != std::errc{}) throw std::runtime_error("Invalid number");
            if (i) result.push_back(',');
            result.append(bytes, value.ptr);
        }
        result.push_back(']');
        return result;
    }

    std::vector<llama_token> render(const std::string& system, const std::string& user) {
        const llama_chat_message messages[] = {{"system", system.c_str()}, {"user", user.c_str()}};
        const char * tmpl = llama_model_chat_template(model.get(), nullptr);
        std::string prompt(32768, '\0');
        const int written = llama_chat_apply_template(tmpl, messages, 2, true, prompt.data(),
                                                       static_cast<int>(prompt.size()));
        if (written < 1 || written > static_cast<int>(prompt.size()))
            throw std::runtime_error("Unsupported chat template");
        prompt.resize(written);
        return tokens(prompt, true);
    }

    // Score up to eight single-token labels in one forward pass. Never generate
    // instructions or call a game API. Drop all player tokens before returning.
    std::string rank(const std::string& system, const std::string& user, int count, bool reuse) {
        if (count < 2 || count > 8 || system.empty() || user.empty()) return {};
        auto ids = render(system, user);
        auto fixed = render(system, "!");
        auto other = render(system, "X");
        size_t keep = 0;
        while (keep + 1 < ids.size() && keep < fixed.size() && keep < other.size()
                && fixed[keep] == other[keep] && ids[keep] == fixed[keep]) ++keep;
        auto mem = llama_get_memory(ctx.get());
        if (!mem || !reuse) keep = 0;
        size_t cached = 0;
        if (keep && keep == prefix.size() && std::equal(prefix.begin(), prefix.end(), ids.begin()))
            cached = keep;
        else reset();
        try {
            process(ids.data() + cached, static_cast<int>(ids.size() - cached), static_cast<int>(cached), false);
            const float * logits = llama_get_logits_ith(ctx.get(), -1);
            if (!logits || stop_requested()) throw std::runtime_error("No ranking logits");
            std::string result = "{\"tokens\":" + std::to_string(ids.size()) + ",\"cached\":" +
                                 std::to_string(cached) + ",\"scores\":[";
            for (int i = 0; i < count; ++i) {
                const char letter = static_cast<char>('A' + i);
                llama_token id = 0;
                if (llama_tokenize(vocab, &letter, 1, &id, 1, false, false) != 1 ||
                    id < 0 || id >= llama_vocab_n_tokens(vocab) || !std::isfinite(logits[id]))
                    throw std::runtime_error("Unsupported label");
                if (i) result.push_back(',');
                result += std::to_string(logits[id]);
            }
            if (keep && llama_memory_seq_rm(mem, 0, static_cast<llama_pos>(keep), -1))
                prefix.assign(ids.begin(), ids.begin() + keep);
            else reset();
            return result + "]}";
        } catch (...) {
            reset();
            throw;
        }
    }

    std::string generate(const std::string& system, const std::string& user, int limit,
                         bool deterministic, bool warmup = false) {
        auto ids = render(system, user);
        if (ids.size() + limit > llama_n_ctx(ctx.get())) throw std::runtime_error("Context overflow");
        reset();
        int position = static_cast<int>(ids.size());
        process(ids.data(), position, 0, false);
        if (warmup) { llama_synchronize(ctx.get()); return "ready"; }

        std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)> sampler(
            llama_sampler_chain_init(llama_sampler_chain_default_params()), llama_sampler_free);
        if (deterministic) {
            llama_sampler_chain_add(sampler.get(), llama_sampler_init_greedy());
        } else {
            llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_k(32));
            llama_sampler_chain_add(sampler.get(), llama_sampler_init_temp(0.35f));
            llama_sampler_chain_add(sampler.get(), llama_sampler_init_dist(LLAMA_DEFAULT_SEED));
        }
        std::string answer;
        for (int i = 0; i <= limit; ++i) {
            if (cancelled.load()) return {};
            const llama_token next = llama_sampler_sample(sampler.get(), ctx.get(), -1);
            if (llama_vocab_is_eog(vocab, next)) return answer;
            if (i == limit) break;
            char piece[1024];
            const int n = llama_token_to_piece(vocab, next, piece, sizeof(piece), 0, false);
            if (n < 0 || n > static_cast<int>(sizeof(piece))) return {};
            answer.append(piece, n);
            process(&next, 1, position++, false);
        }
        // Do not expose an incomplete sentence when the generation budget ran out.
        return {};
    }
};

std::unique_ptr<Session> chat;
std::unique_ptr<Session> embedding;
// Index zero shares the ordinary intent encoder. Each additional encoder owns its context.
std::vector<std::unique_ptr<Session>> peers;
} // namespace

std::string run(const std::vector<std::string>& a) {
    if (a.empty()) return {};
    if (a[0] == "cancel") { cancelled.store(true); return "ok"; }
    if (a[0] == "panel_deadline") return "1";
    const auto submitted = clock_us();
    std::lock_guard<std::mutex> lock(gate);
    cancelled.store(false);
    if (a[0] == "close") { chat.reset(); embedding.reset(); peers.clear(); return "ok"; }
    if (a.size() == 3 && (a[0] == "open_chat" || a[0] == "open_intent" || a[0] == "open_peer")) {
        start_backend();
        bool embed = a[0] != "open_chat";
        if (a[0] == "open_peer" && (!embedding || peers.size() >= 4)) return {};
        auto instance = std::make_unique<Session>(a[1], embed, std::stoi(a[2]));
        if (embed) {
            instance->embed("渡口");
            if (a[0] == "open_peer") peers.push_back(std::move(instance));
            else { peers.clear(); embedding = std::move(instance); }
        } else {
            instance->generate("只答一句。", "你好。", 1, true, true);
            chat = std::move(instance);
        }
        return "ready";
    }
    if (a.size() == 2 && a[0] == "embed" && embedding) return embedding->embed(a[1]);
    if (a.size() == 1 && a[0] == "pooling" && embedding)
        return std::to_string(static_cast<int>(llama_pooling_type(embedding->ctx.get())));
    if ((a.size() == 3 || a.size() == 4) && a[0] == "panel" && embedding) {
        int64_t until = 0;
        if (a.size() == 4) {
            int left = 0;
            const auto tail = a[3].data() + a[3].size();
            auto parsed = std::from_chars(a[3].data(), tail, left);
            if (parsed.ec != std::errc{} || parsed.ptr != tail || left <= 0 || left > 2000000) return {};
            until = submitted + left;
        }
        ScopedExpiry deadline(until);
        if (stop_requested()) return {};
        const auto& indices = a[2];
        if (indices.empty() || indices.size() > 5) return {};
        std::vector<Session*> selected;
        for (const char digit : indices) {
            const auto index = static_cast<size_t>(digit - '0');
            if (index > peers.size()) return {};
            Session* model = index ? peers[index - 1].get() : embedding.get();
            if (std::find(selected.begin(), selected.end(), model) != selected.end()) return {};
            selected.push_back(model);
        }
        // Keep the lifecycle lock until all workers join, including on exception.
        std::vector<std::future<std::string>> jobs;
        for (size_t i = 1; i < selected.size(); ++i)
            jobs.push_back(std::async(std::launch::async, &Session::embed, selected[i], std::cref(a[1])));
        auto values = "[" + selected.front()->embed(a[1]);
        for (auto& job : jobs) values += "," + job.get();
        return stop_requested() ? std::string{} : values + "]";
    }
    if (a.size() == 5 && (a[0] == "rank" || a[0] == "rank_cold") && chat) {
        ScopedExpiry deadline(submitted + 1000LL * std::clamp(std::stoi(a[4]), 1, 3000));
        if (stop_requested()) return {};
        auto result = chat->rank(a[1], a[2], std::stoi(a[3]), a[0] == "rank");
        return stop_requested() ? std::string{} : result;
    }
    if (a.size() == 5 && a[0] == "chat" && chat)
        return chat->generate(a[1], a[2], std::clamp(std::stoi(a[3]), 1, 512), a[4] == "greedy");
    return {};
}

void shutdown() {
    cancelled.store(true);
    std::lock_guard<std::mutex> lock(gate);
    chat.reset();
    embedding.reset();
    peers.clear();
    if (initialized) { llama_backend_free(); initialized = false; }
}
} // namespace gamecue

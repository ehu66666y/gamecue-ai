// GameCue AI · LSM. Optional Windows x64 CPU worker, pipe only, one request at a time.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <llama.h>
#include <ggml-backend.h>
#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

namespace {
namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;
const HANDLE input = GetStdHandle(STD_INPUT_HANDLE);
std::string buffered;
Clock::time_point deadline;

void require(bool condition) {
    if (!condition) throw std::runtime_error("unavailable");
}

void send(const std::string& text) {
    const std::string line = text + '\n';
    DWORD n = 0;
    if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), line.data(), static_cast<DWORD>(line.size()), &n, nullptr)
            || n != line.size()) ExitProcess(2);
}

bool read_line(std::string& line) {
    for (;;) {
        auto end = buffered.find('\n');
        if (end != std::string::npos) {
            line = buffered.substr(0, end);
            buffered.erase(0, end + 1);
            if (!line.empty() && line.back() == '\r') line.pop_back();
            return line.size() <= 6240;
        }
        char data[2048];
        DWORD n = 0;
        if (buffered.size() > 6240 || !ReadFile(input, data, sizeof(data), &n, nullptr) || !n) return false;
        buffered.append(data, n);
    }
}

// No second request is legal until a reply or cancellation fence. Input during
// inference therefore means stop. Check the pipe in llama.cpp's CPU abort hook.
bool abort_job(void*) {
    DWORD available = 0;
    return Clock::now() >= deadline || !buffered.empty()
        || !PeekNamedPipe(input, nullptr, 0, nullptr, &available, nullptr) || available != 0;
}

DWORD WINAPI watch_parent(void* handle) {
    WaitForSingleObject(handle, INFINITE);
    TerminateProcess(GetCurrentProcess(), 3);
    return 0;
}

struct Asset { const wchar_t* name; const char* digest; };
constexpr Asset assets[] = {
#include "sealed.hpp"
};

void verify(const fs::path& path, const char* expected) {
    // Intentionally retain read handles until process exit. Deny write, rename and deletion.
    HANDLE file = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                              FILE_FLAG_SEQUENTIAL_SCAN | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    BY_HANDLE_FILE_INFORMATION info{};
    require(file != INVALID_HANDLE_VALUE && GetFileInformationByHandle(file, &info)
            && !(info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT));
    BCRYPT_ALG_HANDLE alg{};
    BCRYPT_HASH_HANDLE hash{};
    require(BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >= 0);
    require(BCryptCreateHash(alg, &hash, nullptr, 0, nullptr, 0, 0) >= 0);
    std::vector<unsigned char> chunk(1 << 20);
    DWORD n = 0;
    for (;;) {
        require(ReadFile(file, chunk.data(), static_cast<DWORD>(chunk.size()), &n, nullptr));
        if (!n) break;
        require(BCryptHashData(hash, chunk.data(), n, 0) >= 0);
    }
    unsigned char digest[32];
    require(BCryptFinishHash(hash, digest, sizeof(digest), 0) >= 0);
    BCryptDestroyHash(hash);
    BCryptCloseAlgorithmProvider(alg, 0);
    constexpr char hex[] = "0123456789abcdef";
    for (unsigned char byte : digest) {
        require(*expected++ == hex[byte >> 4]);
        require(*expected++ == hex[byte & 15]);
    }
}

// Included in the GameCue stage worker's anonymous namespace. No model-controlled
// strings become paths. Hold the directories and both files until process exit.
HANDLE locked_story_input(const fs::path& path, bool directory, ULONGLONG bytes = 0) {
    const DWORD flags = FILE_FLAG_OPEN_REPARSE_POINT | (directory ? FILE_FLAG_BACKUP_SEMANTICS : 0);
    HANDLE file = CreateFileW(path.c_str(), directory ? FILE_READ_ATTRIBUTES : GENERIC_READ,
                              directory ? FILE_SHARE_READ | FILE_SHARE_WRITE : FILE_SHARE_READ,
                              nullptr, OPEN_EXISTING, flags, nullptr);
    BY_HANDLE_FILE_INFORMATION info{};
    require(file != INVALID_HANDLE_VALUE && GetFileInformationByHandle(file, &info));
    require(!(info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT));
    require(bool(info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) == directory);
    if (!directory) {
        require(GetFileType(file) == FILE_TYPE_DISK);
        require((static_cast<ULONGLONG>(info.nFileSizeHigh) << 32 | info.nFileSizeLow) == bytes);
    }
    return file;
}

fs::path story_model(const fs::path& assets_dir) {
    const auto base = assets_dir.parent_path();
    locked_story_input(base, true);
    locked_story_input(assets_dir, true);
    // GCS1, space, ten decimal bytes, space, 64 lowercase hex digits and one LF.
    char seal[81];
    const auto record = locked_story_input(base / L"StoryModel.sha256", false, sizeof(seal));
    DWORD count{};
    require(ReadFile(record, seal, sizeof(seal), &count, nullptr) && count == sizeof(seal));
    require(!std::memcmp(seal, "GCS1 ", 5) && seal[15] == ' ' && seal[80] == '\n');
    ULONGLONG bytes{};
    const auto parsed = std::from_chars(seal + 5, seal + 15, bytes);
    require(parsed.ec == std::errc{} && parsed.ptr == seal + 15 && bytes && bytes <= (4ULL << 30));
    require(std::all_of(seal + 16, seal + 80, [](char c) {
        return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
    }));
    const auto path = assets_dir / L"story.gguf";
    locked_story_input(path, false, bytes);
    seal[80] = 0;
    verify(path, seal + 16);
    return path;
}

fs::path setup() {
    std::wstring exe(32768, L'\0');
    auto n = GetModuleFileNameW(nullptr, exe.data(), static_cast<DWORD>(exe.size()));
    require(n > 0 && n < exe.size() && SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32));
    exe.resize(n);
    auto dir = fs::path(exe).parent_path() / L"assets";
    require(!(GetFileAttributesW(dir.c_str()) & FILE_ATTRIBUTE_REPARSE_POINT));
    const auto input_model = story_model(dir);
    for (const auto& asset : assets) verify(dir / asset.name, asset.digest);
    // Do not enumerate plug-ins in a user-writable directory. Load exactly the
    // verified DLLs in dependency order, then select among these CPU builds.
    for (auto name : {L"vcruntime140.dll", L"vcruntime140_1.dll", L"msvcp140.dll", L"libomp.dll",
                      L"ggml-base.dll", L"ggml.dll", L"llama.dll"}) {
        require(LoadLibraryExW((dir / name).c_str(), nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32) != nullptr);
    }
    int best = -1;
    fs::path cpu;
    for (const auto& asset : assets) {
        if (std::wstring_view(asset.name).find(L"ggml-cpu-") != 0) continue;
        HMODULE dll = LoadLibraryExW((dir / asset.name).c_str(), nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!dll) continue;
        auto score = reinterpret_cast<int(*)()>(GetProcAddress(dll, "ggml_backend_score"));
        const int value = score ? score() : 0;
        if (value > best && (value > 0 || std::wstring_view(asset.name) == L"ggml-cpu-x64.dll")) {
            best = value;
            cpu = dir / asset.name;
        }
        FreeLibrary(dll);
    }
    llama_log_set([](ggml_log_level, const char*, void*) {}, nullptr);
    require(best >= 0 && ggml_backend_load(cpu.u8string().c_str()) != nullptr);
    llama_backend_init();
    return input_model;
}

struct Model {
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model{nullptr, llama_model_free};
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx{nullptr, llama_free};
    std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch{nullptr, llama_batch_ext_free};
    const llama_vocab* vocab = nullptr;
    std::array<llama_token, 9> labels{};
    llama_token yes{}, no{};
    std::vector<llama_token> prefix;

    llama_token single(const char* label) const {
        llama_token id{};
        require(llama_tokenize(vocab, label, static_cast<int>(std::strlen(label)), &id, 1, false, false) == 1);
        require(id >= 0 && id < llama_vocab_n_tokens(vocab));
        return id;
    }

    explicit Model(const fs::path& path) {
        auto mp = llama_model_default_params();
        mp.n_gpu_layers = 0;
        mp.check_tensors = true;
        mp.load_mode = LLAMA_LOAD_MODE_MMAP;
        model.reset(llama_model_load_from_file(path.u8string().c_str(), mp));
        require(model && llama_model_has_decoder(model.get()) && !llama_model_has_encoder(model.get()));
        require(llama_model_n_ctx_train(model.get()) >= 2048 && llama_model_chat_template(model.get(), nullptr));
        char arch[32]{};
        require(llama_model_meta_val_str(model.get(), "general.architecture", arch, sizeof(arch)) == 5
                && std::string_view(arch) == "qwen2");
        vocab = llama_model_get_vocab(model.get());
        require(vocab != nullptr);
        for (int i = 1; i <= 8; ++i) labels[i] = single(std::to_string(i).c_str());
        yes = single("Yes");
        no = single("No");
        auto cp = llama_context_default_params();
        cp.n_ctx = cp.n_batch = 2048;
        cp.n_ubatch = 512;
        cp.n_threads = cp.n_threads_batch = 4;
        cp.offload_kqv = cp.op_offload = false;
        cp.abort_callback = abort_job;
        ctx.reset(llama_init_from_model(model.get(), cp));
        require(ctx != nullptr);
        batch.reset(llama_batch_ext_init(ctx.get()));
        require(batch != nullptr);
    }

    std::vector<llama_token> render(const std::string& instructions, const std::string& prompt, bool rank) {
        const llama_chat_message messages[] = {{"system", instructions.c_str()}, {"user", prompt.c_str()}};
        const char* tmpl = llama_model_chat_template(model.get(), nullptr);
        std::string text(16384, '\0');
        int n = llama_chat_apply_template(tmpl, messages, 2, true, text.data(), static_cast<int>(text.size()));
        require(n > 0 && n < static_cast<int>(text.size()));
        text.resize(n);
        if (rank) text += "{\"choice\":";
        std::vector<llama_token> ids(llama_n_ctx(ctx.get()));
        n = llama_tokenize(vocab, text.data(), static_cast<int>(text.size()), ids.data(),
                           static_cast<int>(ids.size()), true, true);
        require(n > 0 && n <= static_cast<int>(ids.size()));
        ids.resize(n);
        return ids;
    }

    void reset() {
        prefix.clear();
        llama_memory_clear(llama_get_memory(ctx.get()), true);
    }

    int choose(const std::string& instructions, const std::string& prompt, int count) {
        // Numeric-only JSON prefills are strongly biased toward zero on this small model.
        // First score two native vocabulary tokens. Only rank alternatives after a Yes.
        constexpr auto question = " Should this actor emphasize the current line with a gesture? Answer Yes or No.";
        if (!score(instructions, prompt + question, 0)) return 0;
        return count == 1 ? 1 : score(instructions, prompt, count);
    }

    int score(const std::string& instructions, const std::string& prompt, int count) {
        const auto ids = render(instructions, prompt, count > 0);
        const auto fixed = render(instructions, "!", false);
        const auto other = render(instructions, "X", false);
        size_t keep = 0;
        while (keep + 1 < ids.size() && keep < fixed.size() && keep < other.size() &&
                fixed[keep] == other[keep] && ids[keep] == fixed[keep]) ++keep;
        if (keep != prefix.size() || !std::equal(prefix.begin(), prefix.end(), ids.begin())) reset();
        llama_batch_ext_clear(batch.get());
        for (size_t i = prefix.size(); i < ids.size(); ++i) {
            const int index = llama_batch_ext_add_token(batch.get(), 0, ids[i]);
            const auto pos = static_cast<llama_pos>(i);
            require(index >= 0 && llama_batch_ext_set_pos(batch.get(), index, &pos));
            llama_batch_ext_set_output_logits(batch.get(), index, i + 1 == ids.size());
        }
        require(!abort_job(nullptr));
        require(llama_process(ctx.get(), LLAMA_PROCESS_TYPE_DECODE, batch.get()) == 0);
        const float* logits = llama_get_logits_ith(ctx.get(), -1);
        require(logits && !abort_job(nullptr));
        require(std::isfinite(logits[yes]) && std::isfinite(logits[no]));
        int best = count || logits[yes] > logits[no] ? 1 : 0;
        for (int i = 1; i <= count; ++i) {
            require(std::isfinite(logits[labels[i]]));
            if (logits[labels[i]] > logits[labels[best]]) best = i;
        }
        // Retain only the invariant system prefix. Never cache story events across requests.
        if (keep && llama_memory_seq_rm(llama_get_memory(ctx.get()), 0, static_cast<llama_pos>(keep), -1))
            prefix.assign(ids.begin(), ids.begin() + keep);
        else reset();
        return best;
    }
};

int number(std::string_view s, int limit) {
    int value = 0;
    const auto end = s.data() + s.size();
    const auto status = std::from_chars(s.data(), end, value);
    require(status.ec == std::errc{} && status.ptr == end && value > 0 && value <= limit);
    return value;
}

std::string field(std::string_view& rest, size_t max) {
    size_t n = rest.find('\t');
    require(n > 0 && n <= max);
    auto value = rest.substr(0, n);
    rest.remove_prefix(n + 1);
    return std::string(value);
}

bool printable(std::string_view value) {
    return !value.empty() && std::all_of(value.begin(), value.end(), [](char c) {
        return c >= 32 && c <= 126 && c != '<' && c != '>';
    });
}
}

int main(int argc, char** argv) {
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX);
    const char* failure = "parent";
    try {
        require(argc == 2 && GetFileType(input) == FILE_TYPE_PIPE);
        const int parent = number(argv[1], INT_MAX);
        HANDLE owner = OpenProcess(SYNCHRONIZE, FALSE, parent);
        require(owner != nullptr);
        HANDLE watcher = CreateThread(nullptr, 0, watch_parent, owner, 0, nullptr);
        require(watcher != nullptr);
        CloseHandle(watcher);
        failure = "assets";
        auto model_path = setup();
        failure = "load";
        Model model(model_path);
        send("ready");
        failure = "protocol";
        std::string line;
        while (read_line(line)) {
            if (line == "stop") break;
            if (line == "cancel") { send("cancelled"); continue; }
            std::string_view rest(line);
            const int job = number(field(rest, 10), INT_MAX);
            const int choices = number(field(rest, 1), 8);
            deadline = Clock::now() + std::chrono::milliseconds(number(field(rest, 5), 30000));
            const auto instructions = field(rest, 2048);
            require(printable(instructions) && rest.size() <= 4096 && printable(rest));
            std::string answer;
            try {
                const int choice = model.choose(instructions, std::string(rest), choices);
                answer = "{\"choice\":" + std::to_string(choice) + "}";
            } catch (...) {
                model.reset();
                answer = Clock::now() >= deadline ? "timeout" : "inference";
            }
            send(std::to_string(job) + '\t' + answer);
        }
        return 0;
    } catch (...) {
        send(std::string("fail\t") + failure);
        return 1;
    }
}

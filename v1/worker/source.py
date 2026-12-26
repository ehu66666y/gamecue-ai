"""Apply a reviewed path-only delta to both pinned Windows workers."""
from hashlib import sha256
from pathlib import Path


BASE = Path(__file__).resolve().parents[2] / "next" / "Developer"
STOCK = "DevKit/stage/worker.cpp"
ADAPTER = "autostory/source/worker.cpp"
PINS = {
    STOCK: "e22916b188e9e565e3194fd518b724ac3fd8545e29034db4e0d279951fe9fe7c",
    ADAPTER: "4b993671ef62ee742d8c253a642243e82ace1ddc30503f230cf237446b11ab3b",
}

# The adapter already locks its two directories in story_model().
LOCK_DIR = """// Match the adapter's directory protection. Keep the two handles open
// until process exit, just like verify() does for the files below them.
void pin_directory(const fs::path& path) {
    HANDLE dir = CreateFileW(path.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE,
                             nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT,
                             nullptr);
    BY_HANDLE_FILE_INFORMATION info{};
    require(dir != INVALID_HANDLE_VALUE && GetFileInformationByHandle(dir, &info)
            && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
            && !(info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT));
}

"""
CPU = """    // b13171 constructs the plugin path using a narrow Windows string.
    // Load the approved absolute path through Win32 and give ggml only
    // its sealed ASCII module name. The reference lives until process exit.
    require(best >= 0);
    const auto leaf = cpu.filename();
    HMODULE approved = LoadLibraryExW(cpu.c_str(), nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    require(approved && GetModuleHandleW(leaf.c_str()) == approved);
    require(ggml_backend_load(leaf.u8string().c_str()) != nullptr);"""


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unrecognized worker source at " + old[:60])
    return text.replace(old, new, 1)


def patched(name, raw):
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Unexpected input worker " + name)
    text = raw.decode("utf8")
    if name == STOCK:
        marker = "fs::path setup() {"
        text = once(text, marker, LOCK_DIR + marker)
        marker = "    for (const auto& asset : assets) verify(dir / asset.name, asset.digest);"
        text = once(text, marker, "    pin_directory(dir.parent_path());\n    pin_directory(dir);\n" + marker)
    text = once(text, "    require(best >= 0 && ggml_backend_load(cpu.u8string().c_str()) != nullptr);", CPU)
    return text.encode("utf8")


def sources():
    return {name: patched(name, (BASE / name).read_bytes()) for name in PINS}


def install(files):
    """Update source files only. The parent kit supplies the matching release pins."""
    for name in PINS:
        files[name] = patched(name, files[name])

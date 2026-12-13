// Godot 4.8 C ABI. Static, string-only entry points keep weights outside script memory.
#include <gdextension_interface.h>
#include "runtime.hpp"
#include <cstdio>
#include <stdexcept>
#include <cstring>

namespace {
GDExtensionClassLibraryPtr library;
GDExtensionInterfaceGetProcAddress resolve;

template<class T> T api(const char * name) {
    auto fn = reinterpret_cast<T>(resolve(name));
    if (!fn) throw std::runtime_error(name);
    return fn;
}

struct Name {
    void *ptr = nullptr;
    explicit Name(const char * text) {
        api<GDExtensionInterfaceStringNameNewWithLatin1Chars>("string_name_new_with_latin1_chars")(&ptr, text, false);
    }
    ~Name() {
        api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING_NAME)(&ptr);
    }
};

struct Text {
    void *ptr = nullptr;
    explicit Text(const std::string& bytes) {
        api<GDExtensionInterfaceStringNewWithUtf8CharsAndLen>("string_new_with_utf8_chars_and_len")(
            &ptr, bytes.data(), bytes.size());
    }
    explicit Text(GDExtensionConstVariantPtr value) {
        api<GDExtensionInterfaceGetVariantToTypeConstructor>("get_variant_to_type_constructor")(
            GDEXTENSION_VARIANT_TYPE_STRING)(&ptr, const_cast<void *>(value));
    }
    std::string utf8() {
        const auto encode = api<GDExtensionInterfaceStringToUtf8Chars>("string_to_utf8_chars");
        const auto size = encode(&ptr, nullptr, 0);
        if (size < 0 || size > 65536) throw std::runtime_error("Argument length");
        std::string result(static_cast<size_t>(size), '\0');
        encode(&ptr, result.data(), size);
        return result;
    }
    ~Text() {
        api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING)(&ptr);
    }
};

void invoke(void *, GDExtensionClassInstancePtr, const GDExtensionConstVariantPtr * args,
            GDExtensionInt count, GDExtensionVariantPtr ret, GDExtensionCallError * err) {
    err->error = GDEXTENSION_CALL_OK;
    std::string output;
    try {
        if (count < 1 || count > 5) throw std::runtime_error("Argument count");
        std::vector<std::string> input;
        for (int i = 0; i < count; ++i) {
            if (api<GDExtensionInterfaceVariantGetType>("variant_get_type")(args[i]) != GDEXTENSION_VARIANT_TYPE_STRING)
                throw std::runtime_error("Expected string");
            input.push_back(Text(args[i]).utf8());
        }
        output = gamecue::run(input);
    } catch (const std::exception& ex) {
        std::fprintf(stderr, "GameCue runtime: %s\n", ex.what());
    } catch (...) {
        std::fputs("GameCue runtime: native backend error\n", stderr);
    }
    Text text(output);
    api<GDExtensionInterfaceVariantDestroy>("variant_destroy")(ret);
    api<GDExtensionInterfaceGetVariantFromTypeConstructor>("get_variant_from_type_constructor")(
        GDEXTENSION_VARIANT_TYPE_STRING)(ret, &text.ptr);
}

void init(void *, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    Name cls("GameCueNative"), base("Object"), method("dispatch"), empty("");
    Text hint(std::string{});
    GDExtensionClassCreationInfo6 info{};
    info.is_exposed = true;
    info.is_abstract = true;
    api<GDExtensionInterfaceClassdbRegisterExtensionClass6>("classdb_register_extension_class6")(
        library, &cls.ptr, &base.ptr, &info);
    GDExtensionPropertyInfo type{};
    type.type = GDEXTENSION_VARIANT_TYPE_STRING;
    type.name = type.class_name = &empty.ptr;
    type.hint_string = &hint.ptr;
    type.usage = 6;
    GDExtensionClassMethodInfo entry{};
    entry.name = &method.ptr;
    entry.call_func = invoke;
    entry.method_flags = GDEXTENSION_METHOD_FLAG_NORMAL | GDEXTENSION_METHOD_FLAG_STATIC | GDEXTENSION_METHOD_FLAG_VARARG;
    entry.has_return_value = true;
    entry.return_value_info = &type;
    api<GDExtensionInterfaceClassdbRegisterExtensionClassMethod>("classdb_register_extension_class_method")(
        library, &cls.ptr, &entry);
}

void finish(void *, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    gamecue::shutdown();
    Name cls("GameCueNative");
    api<GDExtensionInterfaceClassdbUnregisterExtensionClass>("classdb_unregister_extension_class")(library, &cls.ptr);
}
} // namespace

extern "C" __declspec(dllexport) GDExtensionBool gamecue_init(GDExtensionInterfaceGetProcAddress get,
        GDExtensionClassLibraryPtr lib, GDExtensionInitialization *entry) {
    resolve = get;
    library = lib;
    if (!get("classdb_register_extension_class6")) return false;
    entry->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    entry->initialize = init;
    entry->deinitialize = finish;
    return true;
}

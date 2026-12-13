// GameCue AI · LSM. Thin binding over a separately supplied llama.cpp runtime.
#pragma once
#include <string>
#include <vector>

namespace gamecue {
std::string run(const std::vector<std::string>& args);
void shutdown();
}

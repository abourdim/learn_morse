// Firmware version: FW_VERSION (file VERSION) and FW_COMMIT (git), stamped by stamp_version.py.
#pragma once
#if __has_include("version_gen.h")
#include "version_gen.h"
#else
#define FW_VERSION "dev"
#define FW_COMMIT ""
#endif

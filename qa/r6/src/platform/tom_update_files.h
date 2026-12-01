#pragma once
// TalesOfManiac: bounded PE header check and transactional binary replacement.
// This helper has no knowledge of game assets, saves, config or mods.
#include <cstdint>
#include <filesystem>
#include <string_view>
namespace oc::platform {
inline bool tom_pe_header(std::string_view bytes) {
  if (bytes.size() < 0x200 || bytes[0] != 'M' || bytes[1] != 'Z') return false;
  std::uint32_t off = 0;
  for (unsigned i = 0; i < 4; ++i)
    off |= std::uint32_t(static_cast<unsigned char>(bytes[0x3c + i])) << (8 * i);
  return off >= 0x40 && off <= bytes.size() - 4 && bytes.substr(off, 4) == std::string_view("PE\0\0", 4);
}
enum class TomSwap { Installed, BackupFailed, ReplaceFailedRestored, ReplaceFailedBackupKept };
// Move must atomically replace an existing destination, or return false without moving its source.
// Keep the most recent known binary until a later update. Never delete the only recovery copy.
template<class Move>
TomSwap tom_swap_binary(const std::filesystem::path& target, bool had_target, Move&& move) {
  auto fresh = target; fresh += ".new";
  auto old = target; old += ".old";
  if (had_target && !move(target, old)) return TomSwap::BackupFailed;
  if (move(fresh, target)) return TomSwap::Installed;
  if (had_target && !move(old, target)) return TomSwap::ReplaceFailedBackupKept;
  return TomSwap::ReplaceFailedRestored;
}
} // namespace oc::platform

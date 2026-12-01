// TalesOfManiac: actual file-system regression, with deterministic failure injection.
#include "platform/tom_update_files.h"
#include <cstdio>
#include <fstream>
#include <chrono>
#include <iterator>
#include <stdexcept>
namespace fs = std::filesystem;
using namespace oc::platform;
int main() {
  int checks=0, failures=0;
#define CHECK(x) do { ++checks; if (!(x)) { std::printf("FAIL %d: %s\n", __LINE__, #x); ++failures; } } while (0)
  const auto root=fs::temp_directory_path()/ ("tom-swap-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
  struct Cleanup {fs::path p; ~Cleanup(){std::error_code e;fs::remove_all(p,e);}} cleanup{root};
  fs::create_directories(root/"mods"/"TalesOfManiac_PL");fs::create_directories(root/"saves");
  auto put=[](const fs::path& p, std::string_view data){std::ofstream f(p,std::ios::binary);f.write(data.data(),static_cast<std::streamsize>(data.size()));if(!f)throw std::runtime_error("write");};
  auto read=[](const fs::path& p){std::ifstream f(p,std::ios::binary);return std::string(std::istreambuf_iterator<char>(f),{});};
  const auto exe=root/"opencross.exe", fresh=root/"opencross.exe.new", old=root/"opencross.exe.old";
  put(root/"opencross.ini","[Mods]\nTalesOfManiac_PL=1,all\n");put(root/"mods"/"TalesOfManiac_PL"/"dialog.csv","Polskie dialogi");put(root/"saves"/"save.dat","original saved game");put(root/"XINPUT9_1_0.dll","other mod");
  const auto preserved=[&]{return read(root/"opencross.ini")=="[Mods]\nTalesOfManiac_PL=1,all\n" && read(root/"mods"/"TalesOfManiac_PL"/"dialog.csv")=="Polskie dialogi" && read(root/"saves"/"save.dat")=="original saved game" && read(root/"XINPUT9_1_0.dll")=="other mod";};
  auto move=[](const fs::path& a,const fs::path& b){std::error_code e;fs::rename(a,b,e);return !e;};
  put(exe,"v5");put(fresh,"v6");CHECK(tom_swap_binary(exe,true,move)==TomSwap::Installed);CHECK(read(exe)=="v6");CHECK(read(old)=="v5");CHECK(!fs::exists(fresh));CHECK(preserved());
  put(fresh,"v7");CHECK(tom_swap_binary(exe,true,move)==TomSwap::Installed);CHECK(read(exe)=="v7");CHECK(read(old)=="v6");CHECK(preserved());
  put(fresh,"v8");CHECK(tom_swap_binary(exe,true,[&](auto&,auto&){return false;})==TomSwap::BackupFailed);CHECK(read(exe)=="v7");CHECK(read(old)=="v6");CHECK(read(fresh)=="v8");CHECK(preserved());
  CHECK(tom_swap_binary(exe,true,[&](auto& a,auto& b){return a==fresh?false:move(a,b);})==TomSwap::ReplaceFailedRestored);CHECK(read(exe)=="v7");CHECK(preserved());
  CHECK(tom_swap_binary(exe,true,[&](auto& a,auto& b){return a==exe?move(a,b):false;})==TomSwap::ReplaceFailedBackupKept);CHECK(!fs::exists(exe));CHECK(read(old)=="v7");CHECK(preserved());CHECK(move(old,exe));
  fs::remove(exe);CHECK(tom_swap_binary(exe,false,move)==TomSwap::Installed);CHECK(read(exe)=="v8");CHECK(preserved());
  std::string pe(512,'\0');pe[0]='M';pe[1]='Z';pe[0x3c]=0x40;pe.replace(0x40,4,std::string("PE\0\0",4));CHECK(tom_pe_header(pe));CHECK(!tom_pe_header("MZ"));
  pe[0x3c]=static_cast<char>(0xff);pe[0x3d]=static_cast<char>(0xff);pe[0x3e]=static_cast<char>(0xff);pe[0x3f]=static_cast<char>(0xff);CHECK(!tom_pe_header(pe));
  pe[0x3c]=0;pe[0x3d]=0;pe[0x3e]=0;pe[0x3f]=0;CHECK(!tom_pe_header(pe));
  std::printf("TalesOfManiac update files: %d checks, %d failures\n",checks,failures);return failures?1:0;
}

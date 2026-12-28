// fuzz_model.cpp -- the C++ half of StretchFuzzTb.bsv: a fork server.
//
//   fuzz_model BATCH RESULT JOBS
//
// The model is elaborated and reset ONCE; at the bench's first fz_next() this
// process forks a child for each program of BATCH (JOBS at a time), so each
// starts from the same power-on state, whatever the one before it did.  At
// the end the child reads the storage arrays directly (every word, not a
// window: a store that went astray is seen) and appends one record to RESULT.
//
// Both files are little-endian u32/u64; fuzz_cpu.py has the layout.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
#include <fcntl.h>
#include <signal.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define private public
#define protected public
#include "bluesim_primitives.h"
#include "bs_symbol.h"
#undef private
#undef protected
#include "bluesim_kernel_api.h"

extern "C" void *new_MODEL_mkStretchFuzzTb();
typedef MOD_BRAM<tUInt32, tUWide, tUInt8> Ram;

static const uint64_t UNWRITTEN = 0xaaaaaaaaaaaaaaaaull;
static std::vector<uint8_t> batch;
static size_t pos;
static int outFd;
static unsigned jobs = 4;
static bool inChild;
static uint32_t id, nwords, startHw, capClocks, sent;
static uint64_t regs[32];
static char *said; static size_t saidLen;   // what the model's $display printed
// Flags in the record's third-from-last header word, above bit 8: the model's
// own reports of something it could not do.
static const char *const REPORTS[] = {
  "NOT recovered: an I-box store ran ahead", "NOT recovered: an indicator rose",
  "LOST", "NOT held", "ECC "};
static tSimStateHdl sim;
static Ram *ram[6];

static uint32_t u32() { uint32_t v; memcpy(&v, &batch[pos], 4); pos += 4; return v; }
static uint64_t u64() { uint64_t v; memcpy(&v, &batch[pos], 8); pos += 8; return v; }
template <class T> static void put(std::string &s, T v) { s.append((char *)&v, sizeof v); }

static void emit(const std::string &s) { if (write(outFd, s.data(), s.size()) != (ssize_t)s.size()) _exit(3); }

static void serve() {               // returns only in a child
  unsigned live = 0;
  std::vector<std::pair<pid_t, uint32_t>> who;
  auto reap = [&]() {
    int st; pid_t p = wait(&st); live--;
    for (auto &w : who) if (w.first == p) {
      if (!WIFEXITED(st) || WEXITSTATUS(st)) {        // status 2: the simulator died
        std::string s;
        put<uint32_t>(s, w.second); put<uint32_t>(s, 2);
        for (int i = 0; i < 4; i++) put<uint32_t>(s, 0);
        for (int i = 0; i < 32; i++) put<uint64_t>(s, 0);
        emit(s);
      }
      w = who.back(); who.pop_back(); break;
    }
  };
  while (pos < batch.size()) {
    size_t at = pos;
    uint32_t i = u32(), n = u32();
    pos += 12 + 12ull * n;
    if (live >= jobs) reap();
    pid_t p = fork();
    if (p == 0) {
      pos = at; id = u32(); nwords = u32(); startHw = u32(); capClocks = u32(); u32();
      inChild = true; alarm(120);
      if (!getenv("FZ_VERBOSE")) stdout = open_memstream(&said, &saidLen);
      return;
    }
    if (p < 0) { perror("fork"); _exit(4); }
    live++; who.push_back({p, i});
  }
  while (live) reap();
  _exit(0);
}

extern "C" void fz_next(unsigned int *r) {
  if (!inChild) serve();
  if (sent < nwords) {
    uint32_t a = u32(); uint64_t v = u64();
    r[0] = (uint32_t)v; r[1] = v >> 32; r[2] = 1u << 30 | a;
  } else if (sent == nwords) { r[0] = capClocks & 0xfffffff; r[1] = capClocks >> 28; r[2] = 3u << 30; }
  else { r[0] = startHw; r[1] = 0; r[2] = 2u << 30; }
  sent++;
}
extern "C" void fz_reg(unsigned int i, unsigned long long v) { regs[i] = v; }
extern "C" void fz_done(unsigned int halted, unsigned int pc, unsigned int irq, unsigned int cycles) {
  std::vector<std::pair<uint32_t, uint64_t>> ch;
  for (int u = 0; u < 6; u++)
    for (uint32_t k = 0; k < 16384; k++) {
      tUWide *w = ram[u]->lookup_value(k, false);
      if (!w) continue;
      unsigned *d = w->data;                  // {data 64, check 8}
      uint64_t v = (uint64_t)(d[2] & 0xff) << 56 | (uint64_t)d[1] << 24 | d[0] >> 8;
      if (v != UNWRITTEN) ch.push_back({u < 4 ? k * 4 + u : 65536 + k * 2 + (u - 4), v});
    }
  std::sort(ch.begin(), ch.end());
  regs[1] &= ~0xfffffffffull;                 // the time clock is time, not a result
  std::string s;
  if (said || saidLen || !getenv("FZ_VERBOSE")) {
    fflush(stdout);
    for (int k = 0; k < 5; k++) if (said && strstr(said, REPORTS[k])) irq |= 256u << k;
  }
  put<uint32_t>(s, id); put<uint32_t>(s, halted ? 0 : 1); put<uint32_t>(s, pc);
  put<uint32_t>(s, irq); put<uint32_t>(s, cycles); put<uint32_t>(s, ch.size());
  for (uint64_t v : regs) put(s, v);
  for (auto &c : ch) { put(s, c.first); put(s, c.second); }
  emit(s);                                    // one write to an O_APPEND file
  if (getenv("FZ_VERBOSE")) fflush(stdout);
  _exit(0);
}

static void find(tSymbol m, const std::string &path) {
  for (tUInt32 i = 0; i < bk_num_symbols(m); i++) {
    tSymbol s = bk_get_nth_symbol(m, i);
    std::string p = path + "." + bk_get_key(s);
    if (bk_is_value_range(s) && bk_get_size(s) == 72 && p.find("units_") != std::string::npos && p.find("_ram_memory") != std::string::npos) {
      int u = p[p.find("units_") + 6] - '0';
      ram[u] = (Ram *)((Range *)((tSym *)s)->value)->base;
    }
    if (bk_is_module(s)) find(s, p);
  }
}

int main(int argc, char **argv) {
  if (argc != 4) { fprintf(stderr, "usage: fuzz_model BATCH RESULT JOBS\n"); return 2; }
  FILE *f = fopen(argv[1], "rb");
  if (!f) { perror(argv[1]); return 2; }
  uint8_t buf[65536]; size_t n;
  while ((n = fread(buf, 1, sizeof buf, f)) > 0) batch.insert(batch.end(), buf, buf + n);
  fclose(f);
  outFd = open(argv[2], O_WRONLY | O_CREAT | O_TRUNC | O_APPEND, 0644);
  jobs = atoi(argv[3]);
  if (!getenv("FZ_VERBOSE")) if (!freopen("/dev/null", "w", stdout)) return 2;
  sim = bk_init(new_MODEL_mkStretchFuzzTb(), true);
  if (!sim) { fprintf(stderr, "bk_init failed\n"); return 2; }
  find(bk_top_symbol(sim), "");
  for (int u = 0; u < 6; u++) if (!ram[u]) { fprintf(stderr, "storage unit %d not found\n", u); return 2; }
  bk_advance(sim, false);
  bk_sync(sim);
  fprintf(stderr, "fuzz_model: the simulation ended by itself\n");
  return 2;
}

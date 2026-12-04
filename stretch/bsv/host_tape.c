/* host_tape.c -- the Bluesim side of mkTapeSourceFile, modelled on
   ~/src/alto-bluespec/sim/host.c (load_disk / host_disk_read_word).
   The image path comes from the environment, as ALTO_DISK does there. */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* THE REELS (2026-12-04, owner decision: per-unit reels).  Reel 0 is
   the COMMON reel, $STRETCH_TAPE, exactly as before this change: every
   unit that has no reel of its own reads and writes it, and its
   messages and its TAPE_WRITE trace are unchanged, so a bench that sets
   only STRETCH_TAPE sees one shared reel as it always did.  Reel u+1 is
   unit u's OWN reel, mounted from $STRETCH_TAPE_<u> (u = 0..7) when that
   variable is set and not empty.  StretchIO keeps a position per reel,
   so a unit with its own reel also has its own position.

   Reference Manual printed p.120 (LOCATE): once a unit is selected "all
   operations giving this channel address refer to the same device until
   a LOCATE is given to select another device"; printed p.133: up to
   eight tape units on one tape control.  So a READ, WRITE or CONTROL
   after LOCATE acts on the selected unit and its tape. */
#define REELS 9
struct reel {
    uint64_t *img;
    uint32_t  words;
    int       loaded;
    int       tried;
};
static struct reel g_reel[REELS];

static void load(uint32_t r)
{
    if (r >= REELS) return;
    struct reel *t = &g_reel[r];
    if (t->tried) return;
    t->tried = 1;
    char name[32];
    if (r == 0) snprintf(name, sizeof name, "STRETCH_TAPE");
    else        snprintf(name, sizeof name, "STRETCH_TAPE_%u", r - 1);
    const char *path = getenv(name);
    if (!path || !*path) {
        /* An own reel that is not set is simply absent, and silent:
           Bluesim may evaluate every reel's methods each clock (the
           selection is a multiplexer), but no unit is routed to it
           (host_tape_unit_reel). */
        if (r) return;
        fprintf(stderr, "host_tape: no STRETCH_TAPE; tape reports no media\n");
        return;
    }
    FILE *f = fopen(path, "rb");
    if (!f) {
        perror(path);
        /* A mistyped own-reel path must not quietly run on no media and
           look like a pass. */
        if (r) { fprintf(stderr, "host_tape: %s cannot be read\n", name); exit(1); }
        return;
    }
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    t->words = (uint32_t)(n / 8);
    t->img = calloc(t->words ? t->words : 1, sizeof(uint64_t));
    for (uint32_t i = 0; i < t->words; i++) {
        unsigned char b[8];
        if (fread(b, 1, 8, f) != 8) { t->words = i; break; }
        /* Big-endian: byte 0 of the record is IBM bits 0-7, the
           leftmost byte of the word. */
        uint64_t w = 0;
        for (int k = 0; k < 8; k++) w = (w << 8) | b[k];
        t->img[i] = w;
    }
    fclose(f);
    t->loaded = 1;
    if (r == 0)
        fprintf(stderr, "host_tape: mounted %s, %u words\n", path, t->words);
    else
        fprintf(stderr, "host_tape: unit %u: mounted %s, %u words\n",
                r - 1, path, t->words);
}

/* Which reel unit u uses: its own (u+1) when STRETCH_TAPE_<u> is set
   and not empty, else the common reel 0.  Read from the environment
   once per unit (StretchIO evaluates it every clock). */
uint32_t host_tape_unit_reel(uint32_t u)
{
    static int      cached[8];
    static uint32_t which[8];
    if (u >= 8) return 0;
    if (!cached[u]) {
        char name[32];
        snprintf(name, sizeof name, "STRETCH_TAPE_%u", u);
        const char *p = getenv(name);
        which[u] = (p && *p) ? u + 1 : 0;
        cached[u] = 1;
    }
    return which[u];
}

/* The common reel (r = 0) is touched only by a unit with no reel of its
   own, and an own reel only by its unit; nothing loads a reel that no
   transfer, CONTROL or testbench access names. */
uint32_t host_tape_loaded(uint32_t r)
{
    if (r >= REELS) return 0;
    load(r);
    return (uint32_t)g_reel[r].loaded;
}
uint32_t host_tape_words(uint32_t r)
{
    if (r >= REELS) return 0;
    load(r);
    return g_reel[r].words;
}
uint64_t host_tape_read_word(uint32_t r, uint32_t i)
{
    if (r >= REELS) return 0;
    load(r);
    return i < g_reel[r].words ? g_reel[r].img[i] : 0;
}
void     host_tape_write_word(uint32_t r, uint32_t i, uint64_t d)
{
    if (r >= REELS) return;
    load(r);
    if (i < g_reel[r].words) g_reel[r].img[i] = d;   /* write-back to the
                                        file is a separate commit, as in
                                        host_disk_commit() */
    /* STRETCH_TAPE_TRACE: report every word written, so a bench can read
       back what a program put on the reel (tests/check_bss_mcp_go.py,
       stage 7: MCP's label, records and tape marks on the OUTPT reel).
       The common reel's line is exactly as before; an own reel's names
       its unit (TAPE_WRITE_U<u>). */
    static int trace = -1;
    if (trace < 0) trace = getenv("STRETCH_TAPE_TRACE") != NULL;
    if (!trace) return;
    if (r == 0)
        fprintf(stderr, "TAPE_WRITE %u %016llx\n", i, (unsigned long long)d);
    else
        fprintf(stderr, "TAPE_WRITE_U%u %u %016llx\n", r - 1, i,
                (unsigned long long)d);
}

/* THE DISK, for mkDiskSourceFile (StretchDiskSourceFile.bsv).  It lives
   here rather than in a host_disk.c so that every build that already
   links host_tape.c gets it with no change to its link line.  A full
   353, 2^21 words (Reference Manual printed p.157), zero at power-on
   as mkDiskSourceSmall's platter reads (its written mask); 16 MB of host memory.

   THE IMAGE FILE (docs/disk_subsystem.md §9c).  The format is the
   tape's: 8 bytes per word, big-endian (byte 0 is IBM bits 0-7), word
   i at byte 8*i, word i = arc*512 + word-in-arc (DiskIndex).  A saved
   image is always the whole unit, 2^21 * 8 = 16,777,216 bytes.

   STRETCH_DISK=path loads an image the first time the disk is touched.
   A file shorter than the unit is ZERO-FILLED to the end, including the
   missing bytes of a final partial word: the same power-on zero as a
   disk with no image.  A file longer than the unit, or one that cannot
   be opened, stops the run -- a mistyped path must not boot on a blank
   disk and look like a pass.

   STRETCH_DISK_SAVE=path writes the whole unit when the testbench
   finishes (tests/gen_tb.py's finish rule calls host_disk_save).

   With neither set, nothing here reads a file, writes one or prints. */
#define DISK_WORDS (1u << 21)
static uint64_t *g_disk;

static void disk_init(void)
{
    if (g_disk) return;
    g_disk = calloc(DISK_WORDS, sizeof(uint64_t));
    if (!g_disk) { perror("host_disk: calloc"); exit(1); }
    const char *path = getenv("STRETCH_DISK");
    if (!path || !*path) return;
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); fprintf(stderr, "host_disk: STRETCH_DISK cannot be read\n"); exit(1); }
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (n < 0 || (unsigned long)n > (unsigned long)DISK_WORDS * 8) {
        fprintf(stderr, "host_disk: %s is %ld bytes, more than a 353's %u\n",
                path, n, DISK_WORDS * 8);
        exit(1);
    }
    /* Every word of the unit goes through the one buffer.  Bytes the
       file does not have are zeroed HERE, explicitly: past the end,
       fread returns short and b would otherwise still hold the previous
       word (tests/run_disk_image_test.sh's injection). */
    unsigned char b[8];
    for (uint32_t i = 0; i < DISK_WORDS; i++) {
        size_t got = fread(b, 1, 8, f);
        if (got < 8) memset(b + got, 0, 8 - got);
        uint64_t w = 0;
        for (int k = 0; k < 8; k++) w = (w << 8) | b[k];
        g_disk[i] = w;
    }
    fclose(f);
    fprintf(stderr, "host_disk: loaded %s, %ld bytes; %u words zero-filled\n",
            path, n, DISK_WORDS - (uint32_t)((n + 7) / 8));
}

uint64_t host_disk_read_word(uint32_t i)
{
    disk_init();
    return i < DISK_WORDS ? g_disk[i] : 0;
}

void host_disk_write_word(uint32_t i, uint64_t d)
{
    disk_init();
    if (i < DISK_WORDS) g_disk[i] = d;
}

void host_disk_save(void)
{
    const char *path = getenv("STRETCH_DISK_SAVE");
    if (!path || !*path) return;
    disk_init();
    FILE *f = fopen(path, "wb");
    if (!f) { perror(path); fprintf(stderr, "host_disk: STRETCH_DISK_SAVE cannot be written\n"); exit(1); }
    uint32_t i;
    for (i = 0; i < DISK_WORDS; i++) {
        unsigned char b[8];
        for (int k = 0; k < 8; k++) b[k] = (unsigned char)(g_disk[i] >> (56 - 8 * k));
        if (fwrite(b, 1, 8, f) != 8) break;
    }
    if (fclose(f) != 0 || i != DISK_WORDS) {
        perror(path);
        fprintf(stderr, "host_disk: save to %s failed at word %u\n", path, i);
        exit(1);
    }
    fprintf(stderr, "host_disk: saved %s, %u words\n", path, DISK_WORDS);
}

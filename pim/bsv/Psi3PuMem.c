/* Psi3PuMem.c -- BLUESIM ONLY: the memory behind mkPsi3MemFlat and the
 * script reader of Psi3PuTb.bsv.  ref/psi3's memory (kl0_count.Mem) is a flat
 * dict of 40-bit cells: below 80000000 one memory, from there up the running
 * process's own.  A cell is packed [43:40] kind, [39:32] tag, [31:0] value;
 * kind 0 is a cell never written, but from e0000000 up (the trail) it reads
 * as {00, 0} (OURS, kl0_count.Mem.get).  Pages of 4096 cells. */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>

#define PCELLS 4096u
#define HALF (1u << 19)         /* pages in half the address space */
#define SPACES 4096u
static uint64_t **half[SPACES + 1];     /* [0] the low half, [1 + n] process n's high half */
static uint32_t space;

static uint64_t *cell(uint32_t a, int make)
{
    uint64_t ***h = &half[a >> 31 ? 1 + space : 0], **p;
    if (!*h && !(*h = calloc(HALF, sizeof **h)))
        goto full;
    p = &(*h)[(a & 0x7fffffffu) / PCELLS];
    if (!*p && !make)
        return 0;
    if (!*p && !(*p = calloc(PCELLS, sizeof **p)))
        goto full;
    return &(*p)[a % PCELLS];
full:
    fprintf(stderr, "Psi3PuMem: out of memory\n");
    exit(1);
}

void psi3_mem_clear(void)
{
    uint32_t s, i;
    for (s = 0; s <= SPACES; s++)
        if (half[s]) {
            for (i = 0; i < HALF; i++)
                free(half[s][i]);
            free(half[s]);
            half[s] = 0;
        }
    space = 0;
}

void psi3_mem_space(uint32_t n)
{
    if (n >= SPACES) {
        fprintf(stderr, "Psi3PuMem: process space %u\n", n);
        exit(1);
    }
    space = n;
}

void psi3_mem_write(uint32_t a, uint64_t d)
{
    *cell(a, 1) = d;
}

uint64_t psi3_mem_read(uint32_t a)
{
    uint64_t *p = cell(a, 0), d = p ? *p : 0;
    return !(d >> 40) && a >= 0xe0000000u ? 1ull << 40 : d;
}

/* the script, 64-bit little-endian words, from the file PSI3_SCRIPT names;
 * its end reads as 0, the bench's END */
uint64_t psi3_script(void)
{
    static FILE *f;
    uint64_t w;
    if (!f) {
        const char *n = getenv("PSI3_SCRIPT");
        if (!n || !(f = fopen(n, "rb"))) {
            perror(n ? n : "PSI3_SCRIPT");
            exit(1);
        }
    }
    return fread(&w, sizeof w, 1, f) == 1 ? w : 0;
}

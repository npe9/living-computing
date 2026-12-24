/* PimKl1PuMem.c -- BLUESIM ONLY: the sparse 40-bit memory behind mkPuMemBdpi
 * (PimKl1Pu.bsv), the stand-in for the CU and local memory the Bluespec PU
 * needs: ref/pu's memory is a flat dict of 40-bit cells keyed by a 32-bit
 * address (OURS), and the addresses a run touches are sparse (a0000400,
 * f2000000, ...).  A cell is packed [43:40] kind, [39:32] tag, [31:0]
 * value; kind 0 is an absent cell.  Pages of 4096 cells, made when first
 * written (F5, 2026-12-20: PIMOS at its prompt holds 5.9 million cells in
 * about 1460 pages; the hash table before it held one million).
 *
 * pu_mem_load reads a whole memory from build/pu/mem.bin (pairs of
 * little-endian 64-bit words: address, packed cell), written by
 * ref/pu/f5_segments.py and f5_machine.py from a ref/pu checkpoint. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#define PBITS 12
#define PCELLS (1u << PBITS)
#define NPAGES (1u << (32 - PBITS))
static uint64_t *pages[NPAGES];

void pu_mem_clear(void)
{
    uint32_t i;
    for (i = 0; i < NPAGES; i++)
        if (pages[i]) {
            free(pages[i]);
            pages[i] = 0;
        }
}

void pu_mem_write(uint32_t a, uint64_t d)
{
    uint64_t **p = &pages[a >> PBITS];
    if (!*p && !(*p = calloc(PCELLS, sizeof **p))) {
        fprintf(stderr, "PimPuMem: out of memory\n");
        exit(1);
    }
    (*p)[a & (PCELLS - 1)] = d;
}

uint64_t pu_mem_read(uint32_t a)
{
    uint64_t *p = pages[a >> PBITS];
    return p ? p[a & (PCELLS - 1)] : 0;
}

/* F5 CU: the cells a device (the driver) wrote since the last GO, for the
 * CU to drop the lines holding them (PimKl1MachineTb.bsv MSnoop) */
static uint32_t *snooped;
static size_t nsnoop, capsnoop, isnoop;

void pu_mem_write_dev(uint32_t a, uint64_t d)
{
    pu_mem_write(a, d);
    if (nsnoop == capsnoop) {
        capsnoop = capsnoop ? 2 * capsnoop : 4096;
        if (!(snooped = realloc(snooped, capsnoop * sizeof *snooped))) {
            fprintf(stderr, "PimPuMem: out of memory\n");
            exit(1);
        }
    }
    snooped[nsnoop++] = a;
}

uint64_t pu_mem_snooped(void)
{
    if (isnoop < nsnoop)
        return 1ull << 32 | snooped[isnoop++];
    nsnoop = isnoop = 0;
    return 0;
}

void pu_mem_load(void)
{
    static const char name[] = "build/pu/mem.bin";
    uint64_t buf[2 * 4096];
    size_t n, i;
    FILE *f = fopen(name, "rb");
    if (!f) {
        perror(name);
        exit(1);
    }
    pu_mem_clear();
    nsnoop = isnoop = 0;
    while ((n = fread(buf, 16, 4096, f)) > 0)
        for (i = 0; i < n; i++)
            pu_mem_write((uint32_t)buf[2 * i], buf[2 * i + 1]);
    fclose(f);
}

/* the memory against a file of the same pairs: the cells that differ, either
 * way, and the first of them (F5, the machine's boundaries) */
uint64_t pu_mem_compare(const char *name, uint32_t *first)
{
    uint64_t buf[2 * 4096], bad = 0, here = 0, there = 0;
    uint32_t i, j;
    size_t n, k;
    FILE *f = fopen(name, "rb");
    if (!f) {
        perror(name);
        exit(1);
    }
    while ((n = fread(buf, 16, 4096, f)) > 0)
        for (k = 0; k < n; k++) {
            there++;
            if (pu_mem_read((uint32_t)buf[2 * k]) != buf[2 * k + 1] && !bad++)
                *first = (uint32_t)buf[2 * k];
        }
    fclose(f);
    for (i = 0; i < NPAGES; i++)
        if (pages[i])
            for (j = 0; j < PCELLS; j++)
                here += pages[i][j] != 0;
    /* every cell of the file is the memory's: then equal counts, equal memories */
    if (!bad && here != there) {
        bad = here > there ? here - there : there - here;
        *first = 0xffffffff;
    }
    return bad;
}

uint64_t pu_mem_save(const char *name)
{
    uint64_t buf[2], n = 0;
    uint32_t i, j;
    FILE *f = fopen(name, "wb");
    if (!f) {
        perror(name);
        exit(1);
    }
    for (i = 0; i < NPAGES; i++)
        if (pages[i])
            for (j = 0; j < PCELLS; j++)
                if (pages[i][j]) {
                    buf[0] = (uint64_t)i << PBITS | j;
                    buf[1] = pages[i][j];
                    if (fwrite(buf, 16, 1, f) != 1) {
                        perror(name);
                        exit(1);
                    }
                    n++;
                }
    if (fclose(f)) {
        perror(name);
        exit(1);
    }
    return n;
}

/* PimKl1PuMem.c -- BLUESIM ONLY: the sparse 40-bit memory behind mkPuMemBdpi
 * (PimKl1Pu.bsv), the stand-in for the CU and local memory the U4a lockstep
 * needs: ref/pu's memory is a flat dict of 40-bit cells keyed by a 32-bit
 * address (OURS), and the addresses a run touches are sparse (a0000400,
 * f2000000, ...).  A cell is packed [43:40] kind, [39:32] tag, [31:0]
 * value; kind 0 is an absent cell.  Open addressing, linear probing;
 * a removed cell keeps its slot with kind 0. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#define SLOTS (1u << 21)
static uint32_t *keys;
static uint64_t *vals;
static unsigned char *used;
static unsigned long count;

static void init(void)
{
    if (keys)
        return;
    keys = calloc(SLOTS, sizeof *keys);
    vals = calloc(SLOTS, sizeof *vals);
    used = calloc(SLOTS, 1);
    if (!keys || !vals || !used) {
        fprintf(stderr, "PimPuMem: out of memory\n");
        exit(1);
    }
}

static uint32_t slot(uint32_t a)
{
    uint32_t h = (a * 2654435761u) & (SLOTS - 1);
    while (used[h] && keys[h] != a)
        h = (h + 1) & (SLOTS - 1);
    return h;
}

void pu_mem_clear(void)
{
    init();
    memset(used, 0, SLOTS);
    count = 0;
}

void pu_mem_write(uint32_t a, uint64_t d)
{
    uint32_t h;
    init();
    h = slot(a);
    if (!used[h]) {
        if (++count > SLOTS / 2) {
            fprintf(stderr, "PimPuMem: more than %u cells\n", SLOTS / 2);
            exit(1);
        }
        used[h] = 1;
        keys[h] = a;
    }
    vals[h] = d;
}

uint64_t pu_mem_read(uint32_t a)
{
    uint32_t h;
    init();
    h = slot(a);
    return used[h] ? vals[h] : 0;
}

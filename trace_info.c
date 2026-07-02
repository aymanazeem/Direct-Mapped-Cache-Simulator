// trace_info.c
// scans a memory trace file and prints the totals and the address range.
// it reports total reads and writes, the lowest and highest addresses,
// and the address range in words which estimates the array size.
// compile with gcc -o trace_info trace_info.c
// run with ./trace_info tracefile

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

int main(int argc, char *argv[]) {
    if (argc != 2) {
        printf("Usage: %s <trace_filename>\n", argv[0]);
        return 1;
    }

    FILE *fp = fopen(argv[1], "r");
    if (fp == NULL) {
        printf("Error: cannot open file %s\n", argv[1]);
        return 1;
    }

    unsigned int min_addr = 0xFFFFFFFF;
    unsigned int max_addr = 0x00000000;
    unsigned long total_reads = 0;
    unsigned long total_writes = 0;
    unsigned long total_lines = 0;

    char line[256];
    while (fgets(line, sizeof(line), fp) != NULL) {
        total_lines++;

        // skip blank lines and comments
        if (line[0] == '!' || line[0] == '\n' || line[0] == '\r' || line[0] == ' ')
            continue;

        char rw;
        unsigned int addr, data;

        if (sscanf(line, "%c %x %x", &rw, &addr, &data) == 3) {
            if (rw == 'R') {
                total_reads++;
            } else if (rw == 'W') {
                total_writes++;
            }

            if (addr < min_addr) min_addr = addr;
            if (addr > max_addr) max_addr = addr;
        }
    }

    fclose(fp);

    unsigned int range_words = max_addr - min_addr + 1;

    printf("Trace file: %s\n", argv[1]);
    printf("Total lines in file: %lu\n", total_lines);
    printf("Total reads:  %lu\n", total_reads);
    printf("Total writes: %lu\n", total_writes);
    printf("Total accesses: %lu\n", total_reads + total_writes);
    printf("Lowest address:  0x%08X\n", min_addr);
    printf("Highest address: 0x%08X\n", max_addr);
    printf("Address range: %u words (%u bytes)\n", range_words, range_words * 2);
    printf("Estimated array length: %u elements\n", range_words);

    return 0;
}

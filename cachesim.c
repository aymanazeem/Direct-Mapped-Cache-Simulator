// cachesim.c
// direct mapped cache simulator
// the write policy is either wawb or wawt

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

// each cache slot stores tag, valid, dirty
// tag is upper bits of the address that the block came from
// valid is 1 if the slot holds data
// dirty is 1 if cached data has been written to 
typedef struct {
    unsigned int tag;
    int valid;
    int dirty;
} cacheblock;



//returns 1 if n is power of 2
// keep dividing and if we hit odd num before reaching 1 then n isnt power of 2
int poweroftwo(int n) {
    if (n <=0) {
        return 0;
    }

    while (n >1) {
        if (n % 2 != 0) {
            return 0;
        }
        n = n/2;
    }

    return 1;
}



//returns log base 2 of n 
// used to work out how many bits the offset and index fields need
int logbase2(int n) {
    int bits = 0;
    while (n>1) {
        n = n/2;
        bits = bits + 1;
    }
    return bits;
}



int main(int argc, char *argv[]) {

    // validates user innput, argc must be 5
    if (argc !=5) {
        printf("error\n");
        return 1;
    }

    // save all command line arguments
    char *trace_filename = argv[1];
    char *write_policy = argv[2];
    int blocks_in_cache = atoi(argv[3]);
    int words_in_block = atoi(argv[4]);


    // write policy must be WAWB or WAWT
    if (strcmp(write_policy, "WAWB") != 0 && strcmp(write_policy, "WAWT") != 0) {
        printf("error\n");
        return 1;
    }

    // blocks in cache must be between 2 and 512 and a power of 2
    if (blocks_in_cache <2) {
        printf("error\n");
        return 1;
    }

    if (blocks_in_cache >512) {
        printf("error\n");
        return 1;
    }

    if (poweroftwo(blocks_in_cache) == 0) {
        printf("error\n");
        return 1;
    }

    // words in block must be between 2 and 256 and a power of 2
    if (words_in_block <2) {
        printf("error\n");
        return 1;
    }

    if (words_in_block >256) {
        printf("error\n");
        return 1;
    }

    if (poweroftwo(words_in_block) == 0) {
        printf("error\n");
        return 1;
    }


    // work out how many address bits are in the offset and index
    int offsetbits = logbase2(words_in_block);
    int indexbits = logbase2(blocks_in_cache);

    // set flag now so we dont need to keep calling strcmp in main loop
    int writeback;
    if (strcmp(write_policy, "WAWB") == 0) {
        writeback = 1;
    } else {
        writeback = 0;
    }

    // set up cache with every slot empty 
    cacheblock cache[512];
    for (int i = 0; i < blocks_in_cache; i = i +1) {
        cache[i].valid = 0;
    }

    // performance counters all starting at 0
    unsigned int cpur = 0; // cpu reads
    unsigned int cpuw = 0; // cpu writes
    unsigned int nra = 0;  // words read from main mem
    unsigned int nwa = 0;  // words written to main mem
    unsigned int ncrh = 0; // cache read hits
    unsigned int ncrm = 0; // cache read misses  
    unsigned int ncwh = 0; // cache write hits
    unsigned int ncwm = 0; // cache write misses  


    // open the trace file for reading and print error if it doesnt exist
    FILE *tracefile = fopen(trace_filename, "r");
    if (tracefile == NULL) {
        printf("error\n");
        return 1;
    }

    // read trace file
    char line[256];
    while (fgets(line, sizeof(line), tracefile) != NULL) {

        


        // try to read R/W and a hex address from line
        // sscanf returns 2 if it works
        char accesstype;
        unsigned int address;
        if (sscanf(line, "%c %x", &accesstype, &address) != 2) {
        continue;
        }

        // ignore lines that dont start with r or w
        if (accesstype != 'R' && accesstype != 'W') {
            continue;
        }

        // take index and tag out of address
        // bottom offset bits are the offset, next index bits are index, everything above is tag
        unsigned int cacheindex = (address >> offsetbits) & (blocks_in_cache - 1);
        unsigned int tag = address >> (offsetbits + indexbits);
        
        

        if (accesstype == 'R') {
            cpur = cpur +1;

            if (cache[cacheindex].valid && cache[cacheindex].tag == tag) {
                // read hit, block is in cache
                ncrh = ncrh +1;
            } else {
                // read miss, block not in cache
                ncrm = ncrm +1;

                // if were on write back and the old block was modified and dirty, save it to main mem first
                if (writeback && cache[cacheindex].valid && cache[cacheindex].dirty) {
                    nwa = nwa + words_in_block;
                }

                // get the new block from main memory 
                nra = nra + words_in_block;

                // replace slot with new block
                cache[cacheindex].valid = 1;
                cache[cacheindex].tag = tag;
                cache[cacheindex].dirty = 0;
            }

        } else {
            // access type must be w
            cpuw = cpuw +1;

            if (cache[cacheindex].valid && cache[cacheindex].tag == tag) {
                // write hit, block in cache
                ncwh = ncwh +1;
                if (writeback) {
                    // write back, update cache and mark dirty
                    cache[cacheindex].dirty = 1;
                } else {
                    // write through, send new word to main memory
                    nwa = nwa +1;
                }

            } else {
                // write miss, block not in cache
                ncwm = ncwm +1;

                // write back, if block holds different dirty block save it to main memory
                if (writeback && cache[cacheindex].valid && cache[cacheindex].dirty) {
                    nwa = nwa + words_in_block;
                }

                // get block from main memory
                nra = nra + words_in_block;


                // replace slot with new block
                cache[cacheindex].valid = 1;
                cache[cacheindex].tag = tag;

                if (writeback) {
                    // write back, cache is newer than memory so dirty
                    cache[cacheindex].dirty = 1;
                } else {
                    // write through, send new word to main memory
                    nwa = nwa +1;
                }
            }
        }
    }

    fclose(tracefile);

    // print all counters and config
    printf("%u %u %u %u %u %u %u %u %d %d %s %s\n",
           cpur, cpuw, nra, nwa, ncrh, ncrm, ncwh, ncwm,
           words_in_block, blocks_in_cache, trace_filename, write_policy);

    return 0;
}
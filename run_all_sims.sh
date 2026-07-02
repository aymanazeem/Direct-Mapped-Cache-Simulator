#!/bin/bash
# run_all_sims.sh
# runs cachesim for all valid parameter combinations and saves results to a csv.
# run with bash run_all_sims.sh
# before running, edit the two variables below to match your setup.

CACHESIM="./cachesim"                              # path to your compiled cachesim executable
TRACEFILE="insertion_sort_trace_109.txt"            # path to your trace file

OUTFILE="simulation_results.csv"

# csv header
echo "CPUR,CPUW,NRA,NWA,NCRH,NCRM,NCWH,NCWM,WIB,BIC,filename,WP" > "$OUTFILE"

for WP in WAWB WAWT; do
    for BIC in 2 4 8 16 32 64 128 256 512; do
        for WIB in 2 4 8 16 32 64 128 256; do
            echo "running $WP BIC=$BIC WIB=$WIB"
            # run simulator and capture the single output line
            RESULT=$($CACHESIM "$TRACEFILE" "$WP" "$BIC" "$WIB")
            # replace spaces with commas for csv format
            CSV_LINE=$(echo "$RESULT" | tr -s ' ' ',')
            echo "$CSV_LINE" >> "$OUTFILE"
        done
    done
done

echo ""
echo "done, results saved to $OUTFILE"
echo "total configurations $(( $(wc -l < "$OUTFILE") - 1 ))"

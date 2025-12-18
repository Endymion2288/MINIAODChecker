#!/bin/bash
#=============================================================================
#  Run MINIAOD Checker Scripts
#=============================================================================
#  Usage:
#    ./run_check.sh [structure|dump|fwlite|all] [options]
#  
#  Examples:
#    ./run_check.sh structure          # Check file structure (safe, no FWLite)
#    ./run_check.sh dump               # Dump branch structure
#    ./run_check.sh fwlite -n 500      # Physics analysis with FWLite
#    ./run_check.sh all                # Run all checks
#
#  Note: For 'fwlite' analysis, you must first run 'cmsenv' in CMSSW directory
#=============================================================================

# Configuration
MINIAOD_DIR="/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="${SCRIPT_DIR}/output"

# Create output directory
mkdir -p ${OUTPUT_DIR}

# Get first MINIAOD file for testing
FIRST_FILE=$(ls ${MINIAOD_DIR}/*.root 2>/dev/null | head -1)

if [[ -z "$FIRST_FILE" ]]; then
    echo "Error: No ROOT files found in ${MINIAOD_DIR}"
    exit 1
fi

echo "============================================="
echo "MINIAOD Checker for Jpsi+Jpsi+Phi Analysis"
echo "============================================="
echo "MINIAOD directory: ${MINIAOD_DIR}"
echo "First file: $(basename ${FIRST_FILE})"
echo "Output directory: ${OUTPUT_DIR}"
echo ""

run_structure_check() {
    echo "--- Running Structure Check (Safe Mode) ---"
    python3 ${SCRIPT_DIR}/checkStructure.py ${MINIAOD_DIR} -n 5 "$@"
}

run_dump() {
    echo "--- Dumping Branch Structure ---"
    python3 ${SCRIPT_DIR}/dumpBranches.py ${FIRST_FILE} -o ${OUTPUT_DIR}/branches.txt 2>&1 | grep -v "RuntimeWarning"
    echo "Branch list saved to: ${OUTPUT_DIR}/branches.txt"
}

run_fwlite() {
    echo "--- Running Physics Analysis (FWLite) ---"
    echo "Note: This requires CMSSW environment with FWLite"
    echo "      Run 'cmsenv' first if you haven't!"
    echo ""
    python ${SCRIPT_DIR}/fwliteAnalyzer.py ${MINIAOD_DIR} -n 500 -o ${OUTPUT_DIR}/jjp_histograms.root "$@"
}

# Parse command
CMD=${1:-structure}
shift 2>/dev/null || true

case $CMD in
    structure|basic)
        run_structure_check "$@"
        ;;
    dump)
        run_dump "$@"
        ;;
    fwlite|analyze)
        run_fwlite "$@"
        ;;
    all)
        run_structure_check "$@"
        echo ""
        run_dump "$@"
        echo ""
        run_fwlite "$@"
        ;;
    *)
        echo "Unknown command: $CMD"
        echo "Usage: $0 [structure|dump|fwlite|all] [options]"
        exit 1
        ;;
esac

echo ""
echo "============================================="
echo "Check complete!"
echo "============================================="

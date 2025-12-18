#!/usr/bin/env python3
"""
=============================================================================
  Safe MINIAOD Structure Checker
=============================================================================
  This script checks MINIAOD file structure without reading event data,
  avoiding potential ROOT version compatibility issues.
=============================================================================
"""

import ROOT
import os
import sys
import glob

# Disable ROOT batch mode warnings
ROOT.gROOT.SetBatch(True)
ROOT.gErrorIgnoreLevel = ROOT.kError

def check_file_structure(filepath):
    """Check MINIAOD file structure safely"""
    
    print(f"\n{'='*60}")
    print(f"File: {os.path.basename(filepath)}")
    print(f"{'='*60}")
    
    # Open file
    f = ROOT.TFile.Open(filepath, "READ")
    if not f or f.IsZombie():
        print("ERROR: Cannot open file")
        return False
    
    # Check for Events tree
    events = f.Get("Events")
    if not events:
        print("ERROR: No 'Events' tree found")
        f.Close()
        return False
    
    n_events = events.GetEntries()
    n_branches = events.GetNbranches()
    
    print(f"Total events: {n_events}")
    print(f"Total branches: {n_branches}")
    
    # Get all branch names
    branch_names = [b.GetName() for b in events.GetListOfBranches()]
    
    # Required collections for MultiLepPAT
    required = {
        'slimmedMuons': {
            'pattern': 'patMuons_slimmedMuons',
            'description': 'PAT Muons (for Jpsi)',
            'required': True
        },
        'packedPFCandidates': {
            'pattern': 'patPackedCandidates_packedPFCandidates',
            'description': 'Packed PF Candidates (for tracks/K mesons)',
            'required': True
        },
        'offlineSlimmedPrimaryVertices': {
            'pattern': 'recoVertexs_offlineSlimmedPrimaryVertices',
            'description': 'Primary Vertices',
            'required': True
        },
        'offlineBeamSpot': {
            'pattern': 'recoBeamSpot_offlineBeamSpot',
            'description': 'Beam Spot',
            'required': True
        },
        'TriggerResults_HLT': {
            'pattern': 'edmTriggerResults_TriggerResults__HLT',
            'description': 'HLT Trigger Results',
            'required': True
        },
        'prunedGenParticles': {
            'pattern': 'recoGenParticles_prunedGenParticles',
            'description': 'Gen Particles (MC truth)',
            'required': False
        },
    }
    
    print(f"\n--- Checking Required Collections ---")
    
    all_found = True
    results = {}
    
    for name, info in required.items():
        pattern = info['pattern'].lower()
        matches = [b for b in branch_names if pattern in b.lower()]
        
        found = len(matches) > 0
        results[name] = {
            'found': found,
            'matches': matches
        }
        
        if found:
            print(f"  [OK] {name}")
            print(f"       Branch: {matches[0]}")
        else:
            if info['required']:
                print(f"  [FAIL] {name} - REQUIRED but not found!")
                all_found = False
            else:
                print(f"  [WARN] {name} - Optional, not found")
    
    # Additional useful collections
    print(f"\n--- Additional Collections ---")
    
    additional = {
        'slimmedElectrons': 'patElectrons_slimmedElectrons',
        'slimmedPhotons': 'patPhotons_slimmedPhotons', 
        'slimmedJets': 'patJets_slimmedJets',
        'slimmedMETs': 'patMETs_slimmedMETs',
        'lostTracks': 'patPackedCandidates_lostTracks',
    }
    
    for name, pattern in additional.items():
        matches = [b for b in branch_names if pattern.lower() in b.lower()]
        if matches:
            print(f"  [OK] {name}")
    
    # Summary
    print(f"\n--- Summary ---")
    if all_found:
        print("  All required collections are present!")
        print("  This MINIAOD file should work with MultiLepPAT NtupleMaker.")
    else:
        print("  WARNING: Some required collections are missing!")
        print("  Please check if the MINIAOD was produced correctly.")
    
    f.Close()
    return all_found


def check_multiple_files(path, max_files=5):
    """Check multiple MINIAOD files"""
    
    # Find files
    if os.path.isfile(path):
        files = [path]
    elif os.path.isdir(path):
        files = glob.glob(os.path.join(path, "*.root"))
    else:
        files = glob.glob(path)
    
    if not files:
        print(f"No ROOT files found at: {path}")
        return False
    
    print(f"Found {len(files)} ROOT file(s)")
    
    # Check each file
    results = []
    for i, f in enumerate(files[:max_files]):
        result = check_file_structure(f)
        results.append((f, result))
    
    # Final summary
    print(f"\n{'='*60}")
    print("FINAL SUMMARY")
    print(f"{'='*60}")
    
    n_ok = sum(1 for _, r in results if r)
    n_fail = sum(1 for _, r in results if not r)
    
    print(f"Files checked: {len(results)}")
    print(f"  - OK: {n_ok}")
    print(f"  - Failed: {n_fail}")
    
    if n_ok == len(results):
        print("\nAll files passed the check!")
        print("Your MINIAOD files are ready for NtupleMaker analysis.")
    
    return n_ok == len(results)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Check MINIAOD file structure')
    parser.add_argument('input', nargs='?',
                        default='/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/',
                        help='Input file or directory')
    parser.add_argument('-n', '--max-files', type=int, default=3,
                        help='Maximum files to check')
    
    args = parser.parse_args()
    
    print("="*60)
    print("MINIAOD Structure Checker for Jpsi+Jpsi+Phi Analysis")
    print("="*60)
    print(f"Input: {args.input}")
    
    success = check_multiple_files(args.input, args.max_files)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

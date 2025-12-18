#!/usr/bin/env python3
"""
=============================================================================
  Detailed MINIAOD Content Dump
=============================================================================
  This script dumps the detailed structure of a MINIAOD file,
  showing all branches and their types.
  
  This is useful for debugging and understanding the file structure.
=============================================================================
"""

import ROOT
import sys
import os

def dump_branches(filepath, output_file=None):
    """Dump all branches from a MINIAOD file"""
    
    print(f"Opening file: {filepath}")
    f = ROOT.TFile.Open(filepath, "READ")
    if not f or f.IsZombie():
        print("Error: Cannot open file")
        return
    
    events = f.Get("Events")
    if not events:
        print("Error: No 'Events' tree found")
        f.Close()
        return
    
    print(f"Total events: {events.GetEntries()}")
    print(f"Total branches: {events.GetNbranches()}")
    
    # Get all branches
    branches = []
    for b in events.GetListOfBranches():
        name = b.GetName()
        title = b.GetTitle()
        branches.append((name, title))
    
    # Sort branches
    branches.sort(key=lambda x: x[0])
    
    # Group branches by collection
    collections = {}
    for name, title in branches:
        # Extract collection name (first part before underscore)
        parts = name.split('_')
        if len(parts) > 1:
            coll = parts[1]  # Usually format is type_collection_producer_process
        else:
            coll = name
        
        if coll not in collections:
            collections[coll] = []
        collections[coll].append((name, title))
    
    # Output
    output = []
    output.append("="*80)
    output.append(f"MINIAOD Branch Dump: {os.path.basename(filepath)}")
    output.append("="*80)
    output.append(f"Total events: {events.GetEntries()}")
    output.append(f"Total branches: {events.GetNbranches()}")
    output.append("")
    
    # Key collections for MultiLepPAT analysis
    key_patterns = [
        'slimmedMuons',
        'packedPFCandidates', 
        'offlineSlimmedPrimaryVertices',
        'offlineBeamSpot',
        'TriggerResults',
        'prunedGenParticles',
        'genParticles',
        'slimmedElectrons',
        'slimmedPhotons',
    ]
    
    output.append("="*80)
    output.append("KEY COLLECTIONS FOR ANALYSIS")
    output.append("="*80)
    
    for pattern in key_patterns:
        matching = [(n, t) for n, t in branches if pattern.lower() in n.lower()]
        output.append(f"\n--- {pattern} ({len(matching)} branches) ---")
        for name, title in matching[:20]:  # Show first 20
            output.append(f"  {name}")
        if len(matching) > 20:
            output.append(f"  ... and {len(matching)-20} more")
    
    output.append("\n" + "="*80)
    output.append("ALL COLLECTIONS (grouped)")
    output.append("="*80)
    
    for coll in sorted(collections.keys()):
        branch_list = collections[coll]
        output.append(f"\n--- {coll} ({len(branch_list)} branches) ---")
        for name, title in branch_list[:10]:
            output.append(f"  {name}")
        if len(branch_list) > 10:
            output.append(f"  ... and {len(branch_list)-10} more")
    
    # Print or save
    text = "\n".join(output)
    
    if output_file:
        with open(output_file, 'w') as f:
            f.write(text)
        print(f"\nOutput saved to: {output_file}")
    else:
        print(text)
    
    f.Close()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Dump MINIAOD file structure')
    parser.add_argument('input', help='Input ROOT file')
    parser.add_argument('-o', '--output', help='Output text file')
    
    args = parser.parse_args()
    
    dump_branches(args.input, args.output)


if __name__ == "__main__":
    main()

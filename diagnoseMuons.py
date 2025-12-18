#!/usr/bin/env python
"""
=============================================================================
  MINIAOD Diagnostic Tool - Check Muon pT and Acceptance
=============================================================================
  This script diagnoses why events may not pass selection cuts.
  It prints detailed muon pT/eta distributions and acceptance studies.
  
  Run in CMSSW environment with FWLite
=============================================================================
"""

from __future__ import print_function
import sys
import os
import math
import ROOT
ROOT.gROOT.SetBatch(True)

def analyze_acceptance(input_file, max_events=500):
    """Analyze muon acceptance in detail"""
    
    print("="*60)
    print("MINIAOD Diagnostic: Muon Acceptance Study")
    print("="*60)
    
    try:
        from DataFormats.FWLite import Events, Handle
    except ImportError:
        print("ERROR: FWLite not available. Run 'cmsenv' first!")
        return
    
    # Setup
    muon_handle = Handle("std::vector<pat::Muon>")
    genpart_handle = Handle("std::vector<reco::GenParticle>")
    
    events = Events(input_file)
    n_total = events.size()
    n_to_check = min(max_events, n_total)
    
    print("File: {}".format(os.path.basename(input_file)))
    print("Events to check: {}".format(n_to_check))
    
    # Collect statistics
    all_muon_pts = []
    all_muon_etas = []
    gen_muon_pts = []
    
    event_n_muons = []
    event_n_goodmu_pt1 = []  # pt > 1 GeV
    event_n_goodmu_pt2 = []  # pt > 2 GeV
    event_n_goodmu_pt3 = []  # pt > 3 GeV
    
    for i, event in enumerate(events):
        if i >= max_events:
            break
        
        # Reco muons
        try:
            event.getByLabel("slimmedMuons", muon_handle)
            muons = muon_handle.product()
            
            n_mu = muons.size()
            n_pt1 = 0
            n_pt2 = 0
            n_pt3 = 0
            
            for mu in muons:
                pt = mu.pt()
                eta = abs(mu.eta())
                
                all_muon_pts.append(pt)
                all_muon_etas.append(eta)
                
                if eta < 2.4:
                    if pt > 1.0:
                        n_pt1 += 1
                    if pt > 2.0:
                        n_pt2 += 1
                    if pt > 3.0:
                        n_pt3 += 1
            
            event_n_muons.append(n_mu)
            event_n_goodmu_pt1.append(n_pt1)
            event_n_goodmu_pt2.append(n_pt2)
            event_n_goodmu_pt3.append(n_pt3)
            
        except:
            pass
        
        # Gen muons from Jpsi
        try:
            event.getByLabel("prunedGenParticles", genpart_handle)
            genparts = genpart_handle.product()
            
            for gp in genparts:
                if abs(gp.pdgId()) == 13:  # muon
                    mom = gp.mother()
                    if mom and abs(mom.pdgId()) == 443:  # from Jpsi
                        gen_muon_pts.append(gp.pt())
        except:
            pass
    
    # Print results
    print("\n" + "="*60)
    print("RECO MUON STATISTICS")
    print("="*60)
    
    n_events = len(event_n_muons)
    
    print("\nMuon pT distribution:")
    pt_bins = [0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 10, 50]
    for i in range(len(pt_bins)-1):
        count = sum(1 for pt in all_muon_pts if pt_bins[i] <= pt < pt_bins[i+1])
        pct = 100 * count / len(all_muon_pts) if all_muon_pts else 0
        print("  {:5.1f} - {:5.1f} GeV: {:5d} ({:5.1f}%)".format(
            pt_bins[i], pt_bins[i+1], count, pct))
    
    print("\nMuon |eta| distribution:")
    eta_bins = [0, 0.5, 1.0, 1.5, 2.0, 2.4, 3.0]
    for i in range(len(eta_bins)-1):
        count = sum(1 for eta in all_muon_etas if eta_bins[i] <= eta < eta_bins[i+1])
        pct = 100 * count / len(all_muon_etas) if all_muon_etas else 0
        print("  {:4.1f} - {:4.1f}: {:5d} ({:5.1f}%)".format(
            eta_bins[i], eta_bins[i+1], count, pct))
    
    print("\nEvents with N muons (any pt):")
    for n in range(8):
        count = sum(1 for x in event_n_muons if x == n)
        print("  N = {}: {:5d} ({:5.1f}%)".format(n, count, 100*count/n_events))
    count_ge4 = sum(1 for x in event_n_muons if x >= 4)
    print("  N >= 4: {:5d} ({:5.1f}%)".format(count_ge4, 100*count_ge4/n_events))
    
    print("\nEvents with N good muons (|eta|<2.4):")
    for pt_cut, counts in [("pt>1 GeV", event_n_goodmu_pt1),
                           ("pt>2 GeV", event_n_goodmu_pt2),
                           ("pt>3 GeV", event_n_goodmu_pt3)]:
        count_ge4 = sum(1 for x in counts if x >= 4)
        print("  {}: {:5d} events with >=4 muons ({:5.1f}%)".format(
            pt_cut, count_ge4, 100*count_ge4/n_events))
    
    # Gen muon info
    if gen_muon_pts:
        print("\n" + "="*60)
        print("GEN MUON (from Jpsi) STATISTICS")
        print("="*60)
        
        print("\nGen muon pT distribution:")
        for i in range(len(pt_bins)-1):
            count = sum(1 for pt in gen_muon_pts if pt_bins[i] <= pt < pt_bins[i+1])
            pct = 100 * count / len(gen_muon_pts) if gen_muon_pts else 0
            print("  {:5.1f} - {:5.1f} GeV: {:5d} ({:5.1f}%)".format(
                pt_bins[i], pt_bins[i+1], count, pct))
    
    # Recommendations
    print("\n" + "="*60)
    print("RECOMMENDATIONS")
    print("="*60)
    
    # Find best pt cut
    best_cut = None
    for pt_cut, counts in [("1.0", event_n_goodmu_pt1),
                           ("2.0", event_n_goodmu_pt2),
                           ("3.0", event_n_goodmu_pt3)]:
        count_ge4 = sum(1 for x in counts if x >= 4)
        if count_ge4 > 0 and best_cut is None:
            best_cut = pt_cut
    
    if best_cut:
        print("Suggested muon pT cut: {} GeV".format(best_cut))
    else:
        print("WARNING: Very few events pass 4-muon requirement!")
        print("Consider:")
        print("  1. Lowering muon pT threshold further")
        print("  2. Checking generator-level muon pT distribution")
        print("  3. Verifying MINIAOD muon reconstruction efficiency")
    
    avg_pt = sum(all_muon_pts) / len(all_muon_pts) if all_muon_pts else 0
    print("\nAverage reco muon pT: {:.2f} GeV".format(avg_pt))
    
    if gen_muon_pts:
        avg_gen_pt = sum(gen_muon_pts) / len(gen_muon_pts)
        print("Average gen muon pT (from Jpsi): {:.2f} GeV".format(avg_gen_pt))


def main():
    import argparse
    import glob
    
    parser = argparse.ArgumentParser()
    parser.add_argument('input', nargs='?',
                        default='/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/')
    parser.add_argument('-n', '--max-events', type=int, default=500)
    
    args = parser.parse_args()
    
    # Find input file
    if os.path.isdir(args.input):
        files = sorted(glob.glob(os.path.join(args.input, "*.root")))
        if files:
            input_file = files[0]
        else:
            print("No ROOT files found!")
            return 1
    else:
        input_file = args.input
    
    analyze_acceptance(input_file, args.max_events)
    return 0


if __name__ == "__main__":
    sys.exit(main())

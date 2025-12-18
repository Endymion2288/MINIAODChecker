#!/usr/bin/env python
"""
=============================================================================
  FWLite MINIAOD Analyzer for Jpsi+Jpsi+Phi
=============================================================================
  This script uses CMSSW/FWLite to analyze MINIAOD files in detail.
  It checks muon content, track content, and reconstructs Jpsi/Phi candidates.
  
  IMPORTANT: Must be run in CMSSW environment!
  
  Usage:
    cd /eos/home-x/xcheng/learn_MC/loopmix_pythia/CMSSW_12_4_14_patch3/src
    cmsenv
    python MINIAODChecker/fwliteAnalyzer.py
=============================================================================
"""

from __future__ import print_function
import sys
import os
import math
import ROOT

# Particle masses (GeV)
MU_MASS = 0.1056583745
K_MASS = 0.493677
JPSI_MASS = 3.096900
PHI_MASS = 1.019461

# Selection cuts
MUON_PT_MIN = 2.0
MUON_ETA_MAX = 2.4
TRACK_PT_MIN = 0.5
TRACK_ETA_MAX = 2.5

# Mass windows
JPSI_MASS_MIN = 2.9
JPSI_MASS_MAX = 3.3
PHI_MASS_MIN = 0.98
PHI_MASS_MAX = 1.06

def deltaR(eta1, phi1, eta2, phi2):
    """Calculate deltaR between two objects"""
    deta = eta1 - eta2
    dphi = phi1 - phi2
    while dphi > math.pi:
        dphi -= 2*math.pi
    while dphi < -math.pi:
        dphi += 2*math.pi
    return math.sqrt(deta*deta + dphi*dphi)

def analyze_miniaod(input_files, max_events=1000, output_file=None):
    """
    Analyze MINIAOD files using FWLite
    """
    print("="*60)
    print("FWLite MINIAOD Analyzer for Jpsi+Jpsi+Phi")
    print("="*60)
    
    # Import FWLite
    try:
        from DataFormats.FWLite import Events, Handle
    except ImportError:
        print("\nERROR: FWLite not available!")
        print("Please run in CMSSW environment:")
        print("  cd /eos/home-x/xcheng/learn_MC/loopmix_pythia/CMSSW_12_4_14_patch3/src")
        print("  cmsenv")
        return None
    
    # Setup handles
    muon_handle = Handle("std::vector<pat::Muon>")
    vertex_handle = Handle("std::vector<reco::Vertex>")
    track_handle = Handle("std::vector<pat::PackedCandidate>")
    genpart_handle = Handle("std::vector<reco::GenParticle>")
    beamspot_handle = Handle("reco::BeamSpot")
    
    # Labels
    muon_label = "slimmedMuons"
    vertex_label = "offlineSlimmedPrimaryVertices"
    track_label = "packedPFCandidates"
    genpart_label = "prunedGenParticles"
    beamspot_label = "offlineBeamSpot"
    
    # Statistics
    stats = {
        'n_events': 0,
        'n_muons': 0,
        'n_good_muons': 0,
        'n_tracks': 0,
        'n_good_tracks': 0,
        'events_4mu': 0,
        'events_4goodmu': 0,
        'events_1jpsi': 0,
        'events_2jpsi': 0,
        'events_1phi': 0,
        'events_2jpsi_1phi': 0,
        'gen_jpsi': 0,
        'gen_phi': 0,
    }
    
    # Histograms
    histograms = {}
    histograms['n_muons'] = ROOT.TH1F('n_muons', 'Number of muons per event;N muons;Events', 20, 0, 20)
    histograms['muon_pt'] = ROOT.TH1F('muon_pt', 'Muon pT;pT [GeV];Entries', 100, 0, 50)
    histograms['muon_eta'] = ROOT.TH1F('muon_eta', 'Muon eta;#eta;Entries', 60, -3, 3)
    histograms['n_tracks'] = ROOT.TH1F('n_tracks', 'Number of tracks per event;N tracks;Events', 100, 0, 500)
    histograms['track_pt'] = ROOT.TH1F('track_pt', 'Track pT;pT [GeV];Entries', 100, 0, 20)
    histograms['dimuon_mass'] = ROOT.TH1F('dimuon_mass', 'Dimuon mass;M(#mu#mu) [GeV];Entries', 150, 0, 15)
    histograms['jpsi_mass'] = ROOT.TH1F('jpsi_mass', 'Jpsi candidate mass;M(#mu#mu) [GeV];Entries', 100, 2.8, 3.4)
    histograms['kk_mass'] = ROOT.TH1F('kk_mass', 'KK mass;M(KK) [GeV];Entries', 100, 0.9, 1.2)
    histograms['phi_mass'] = ROOT.TH1F('phi_mass', 'Phi candidate mass;M(KK) [GeV];Entries', 100, 0.98, 1.06)
    histograms['gen_jpsi_pt'] = ROOT.TH1F('gen_jpsi_pt', 'Gen Jpsi pT;pT [GeV];Entries', 100, 0, 50)
    histograms['gen_phi_pt'] = ROOT.TH1F('gen_phi_pt', 'Gen Phi pT;pT [GeV];Entries', 100, 0, 30)
    
    # Process files
    if isinstance(input_files, str):
        input_files = [input_files]
    
    print("\nProcessing {} file(s)...".format(len(input_files)))
    
    events = Events(input_files)
    n_total = events.size()
    n_to_process = min(max_events, n_total) if max_events > 0 else n_total
    
    print("Total events in files: {}".format(n_total))
    print("Events to process: {}".format(n_to_process))
    
    for i, event in enumerate(events):
        if max_events > 0 and i >= max_events:
            break
        
        stats['n_events'] += 1
        
        if (i+1) % 100 == 0:
            print("  Processed {}/{} events...".format(i+1, n_to_process))
        
        # ===== Analyze Muons =====
        try:
            event.getByLabel(muon_label, muon_handle)
            muons = muon_handle.product()
            
            n_mu = muons.size()
            histograms['n_muons'].Fill(n_mu)
            stats['n_muons'] += n_mu
            
            good_muons = []
            for mu in muons:
                pt = mu.pt()
                eta = mu.eta()
                phi = mu.phi()
                charge = mu.charge()
                
                histograms['muon_pt'].Fill(pt)
                histograms['muon_eta'].Fill(eta)
                
                if pt > MUON_PT_MIN and abs(eta) < MUON_ETA_MAX:
                    good_muons.append({
                        'pt': pt, 'eta': eta, 'phi': phi, 'charge': charge
                    })
                    stats['n_good_muons'] += 1
            
            if n_mu >= 4:
                stats['events_4mu'] += 1
            if len(good_muons) >= 4:
                stats['events_4goodmu'] += 1
            
            # Find Jpsi candidates
            jpsi_candidates = []
            for i1 in range(len(good_muons)):
                for i2 in range(i1+1, len(good_muons)):
                    mu1 = good_muons[i1]
                    mu2 = good_muons[i2]
                    
                    if mu1['charge'] * mu2['charge'] < 0:
                        p1 = ROOT.TLorentzVector()
                        p2 = ROOT.TLorentzVector()
                        p1.SetPtEtaPhiM(mu1['pt'], mu1['eta'], mu1['phi'], MU_MASS)
                        p2.SetPtEtaPhiM(mu2['pt'], mu2['eta'], mu2['phi'], MU_MASS)
                        mass = (p1 + p2).M()
                        
                        histograms['dimuon_mass'].Fill(mass)
                        
                        if JPSI_MASS_MIN < mass < JPSI_MASS_MAX:
                            histograms['jpsi_mass'].Fill(mass)
                            jpsi_candidates.append({
                                'mass': mass, 'i1': i1, 'i2': i2
                            })
            
            if len(jpsi_candidates) >= 1:
                stats['events_1jpsi'] += 1
            if len(jpsi_candidates) >= 2:
                stats['events_2jpsi'] += 1
                
        except Exception as e:
            pass
        
        # ===== Analyze Tracks =====
        phi_candidates = []
        try:
            event.getByLabel(track_label, track_handle)
            tracks = track_handle.product()
            
            n_trk = tracks.size()
            histograms['n_tracks'].Fill(min(n_trk, 499))
            stats['n_tracks'] += n_trk
            
            good_tracks = []
            for trk in tracks:
                pt = trk.pt()
                eta = trk.eta()
                phi = trk.phi()
                charge = trk.charge()
                
                if abs(charge) > 0 and pt > TRACK_PT_MIN and abs(eta) < TRACK_ETA_MAX:
                    histograms['track_pt'].Fill(pt)
                    good_tracks.append({
                        'pt': pt, 'eta': eta, 'phi': phi, 'charge': charge
                    })
                    stats['n_good_tracks'] += 1
            
            # Find Phi candidates
            for i1 in range(min(len(good_tracks), 100)):  # Limit to avoid combinatorics
                for i2 in range(i1+1, min(len(good_tracks), 100)):
                    trk1 = good_tracks[i1]
                    trk2 = good_tracks[i2]
                    
                    if trk1['charge'] * trk2['charge'] < 0:
                        p1 = ROOT.TLorentzVector()
                        p2 = ROOT.TLorentzVector()
                        p1.SetPtEtaPhiM(trk1['pt'], trk1['eta'], trk1['phi'], K_MASS)
                        p2.SetPtEtaPhiM(trk2['pt'], trk2['eta'], trk2['phi'], K_MASS)
                        mass = (p1 + p2).M()
                        
                        if 0.9 < mass < 1.2:
                            histograms['kk_mass'].Fill(mass)
                        
                        if PHI_MASS_MIN < mass < PHI_MASS_MAX:
                            histograms['phi_mass'].Fill(mass)
                            phi_candidates.append({
                                'mass': mass, 'i1': i1, 'i2': i2
                            })
            
            if len(phi_candidates) >= 1:
                stats['events_1phi'] += 1
                
        except Exception as e:
            pass
        
        # Combined candidates
        if len(jpsi_candidates) >= 2 and len(phi_candidates) >= 1:
            stats['events_2jpsi_1phi'] += 1
        
        # ===== Analyze Gen Particles =====
        try:
            event.getByLabel(genpart_label, genpart_handle)
            genparts = genpart_handle.product()
            
            for gp in genparts:
                pdgId = abs(gp.pdgId())
                if pdgId == 443:  # Jpsi
                    stats['gen_jpsi'] += 1
                    histograms['gen_jpsi_pt'].Fill(gp.pt())
                elif pdgId == 333:  # Phi
                    stats['gen_phi'] += 1
                    histograms['gen_phi_pt'].Fill(gp.pt())
        except:
            pass
    
    # Print summary
    print_summary(stats)
    
    # Save histograms
    if output_file:
        print("\nSaving histograms to: {}".format(output_file))
        f = ROOT.TFile(output_file, "RECREATE")
        for name, hist in histograms.items():
            hist.Write()
        f.Close()
    
    return stats, histograms


def print_summary(stats):
    """Print analysis summary"""
    print("\n" + "="*60)
    print("ANALYSIS SUMMARY")
    print("="*60)
    
    n = stats['n_events']
    if n == 0:
        print("No events processed!")
        return
    
    print("\nTotal events processed: {}".format(n))
    
    print("\n--- Muon Statistics ---")
    print("  Total muons: {}".format(stats['n_muons']))
    print("  Average muons/event: {:.2f}".format(stats['n_muons']/n))
    print("  Total good muons (pt>{}, |eta|<{}): {}".format(MUON_PT_MIN, MUON_ETA_MAX, stats['n_good_muons']))
    print("  Events with >= 4 muons: {} ({:.1f}%)".format(stats['events_4mu'], 100*stats['events_4mu']/n))
    print("  Events with >= 4 good muons: {} ({:.1f}%)".format(stats['events_4goodmu'], 100*stats['events_4goodmu']/n))
    
    print("\n--- Jpsi Reconstruction ---")
    print("  Events with >= 1 Jpsi candidate: {} ({:.1f}%)".format(stats['events_1jpsi'], 100*stats['events_1jpsi']/n))
    print("  Events with >= 2 Jpsi candidates: {} ({:.1f}%)".format(stats['events_2jpsi'], 100*stats['events_2jpsi']/n))
    
    print("\n--- Phi Reconstruction ---")
    print("  Events with >= 1 Phi candidate: {} ({:.1f}%)".format(stats['events_1phi'], 100*stats['events_1phi']/n))
    
    print("\n--- Combined Candidates ---")
    print("  Events with 2 Jpsi + 1 Phi: {} ({:.1f}%)".format(stats['events_2jpsi_1phi'], 100*stats['events_2jpsi_1phi']/n))
    
    if stats['gen_jpsi'] > 0:
        print("\n--- Gen-level (MC) ---")
        print("  Gen Jpsi count: {}".format(stats['gen_jpsi']))
        print("  Gen Phi count: {}".format(stats['gen_phi']))
    
    print("\n" + "="*60)
    print("RECOMMENDATIONS")
    print("="*60)
    
    if stats['events_4goodmu'] > 0:
        print("[OK] Found events with 4+ good muons - suitable for Jpsi+Jpsi analysis")
    else:
        print("[WARN] No events with 4 good muons found - check muon selection cuts")
    
    if stats['events_2jpsi'] > 0:
        print("[OK] Found events with 2+ Jpsi candidates")
    else:
        print("[WARN] No events with 2 Jpsi candidates found")
    
    if stats['events_2jpsi_1phi'] > 0:
        print("[OK] Found {} events with full Jpsi+Jpsi+Phi candidates!".format(stats['events_2jpsi_1phi']))
        print("     Your MINIAOD files are suitable for the full analysis.")
    else:
        print("[INFO] No complete Jpsi+Jpsi+Phi candidates found in checked events")
        print("       This may be expected due to low statistics or strict cuts")


def main():
    import argparse
    import glob
    
    parser = argparse.ArgumentParser(description='FWLite MINIAOD Analyzer')
    parser.add_argument('input', nargs='*',
                        default=['/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/'],
                        help='Input files or directory')
    parser.add_argument('-n', '--max-events', type=int, default=500,
                        help='Maximum events to process')
    parser.add_argument('-o', '--output', type=str, default='jjp_histograms.root',
                        help='Output ROOT file for histograms')
    
    args = parser.parse_args()
    
    # Find input files
    input_files = []
    for inp in args.input:
        if os.path.isdir(inp):
            input_files.extend(sorted(glob.glob(os.path.join(inp, "*.root")))[:5])  # First 5 files
        elif os.path.isfile(inp):
            input_files.append(inp)
        else:
            input_files.extend(glob.glob(inp))
    
    if not input_files:
        print("ERROR: No input files found!")
        return 1
    
    print("Input files: {}".format(len(input_files)))
    for f in input_files:
        print("  - {}".format(os.path.basename(f)))
    
    # Run analysis
    analyze_miniaod(input_files, args.max_events, args.output)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
=============================================================================
  FWLite Event Analyzer for Jpsi+Jpsi+Phi
=============================================================================
  This script performs detailed physics-level analysis of MINIAOD files
  using FWLite, checking for:
  - Muon content and quality
  - Track content for Phi reconstruction
  - Jpsi candidate reconstruction
  - Phi candidate reconstruction
  - Gen-level matching (for MC)
  
  Required: CMSSW environment with FWLite
=============================================================================
"""

import ROOT
import sys
import os
import math
from collections import defaultdict

# Particle masses (GeV)
MU_MASS = 0.1056583745
K_MASS = 0.493677
PI_MASS = 0.13957039
JPSI_MASS = 3.096900
PHI_MASS = 1.019461

# Mass windows
JPSI_MASS_MIN = 2.9
JPSI_MASS_MAX = 3.3
PHI_MASS_MIN = 0.98
PHI_MASS_MAX = 1.06

# Selection cuts
MUON_PT_MIN = 2.0
MUON_ETA_MAX = 2.4
TRACK_PT_MIN = 0.5
TRACK_ETA_MAX = 2.5


def deltaR(eta1, phi1, eta2, phi2):
    """Calculate deltaR between two objects"""
    deta = eta1 - eta2
    dphi = phi1 - phi2
    while dphi > math.pi:
        dphi -= 2*math.pi
    while dphi < -math.pi:
        dphi += 2*math.pi
    return math.sqrt(deta*deta + dphi*dphi)


def make_lorentz_vector(pt, eta, phi, mass):
    """Create TLorentzVector from pt, eta, phi, mass"""
    p4 = ROOT.TLorentzVector()
    p4.SetPtEtaPhiM(pt, eta, phi, mass)
    return p4


class JpsiJpsiPhiAnalyzer:
    """Analyze MINIAOD for Jpsi+Jpsi+Phi content"""
    
    def __init__(self, input_files, max_events=-1, verbose=False):
        self.input_files = input_files if isinstance(input_files, list) else [input_files]
        self.max_events = max_events
        self.verbose = verbose
        
        # Statistics
        self.stats = defaultdict(int)
        self.histograms = {}
        
        # Setup histograms
        self._setup_histograms()
        
    def _setup_histograms(self):
        """Setup analysis histograms"""
        self.histograms['muon_pt'] = ROOT.TH1F('muon_pt', 'Muon pT;pT [GeV];Entries', 100, 0, 50)
        self.histograms['muon_eta'] = ROOT.TH1F('muon_eta', 'Muon eta;#eta;Entries', 50, -2.5, 2.5)
        self.histograms['n_muons'] = ROOT.TH1F('n_muons', 'Number of muons;N muons;Events', 20, 0, 20)
        self.histograms['n_good_muons'] = ROOT.TH1F('n_good_muons', 'Number of good muons;N good muons;Events', 20, 0, 20)
        
        self.histograms['track_pt'] = ROOT.TH1F('track_pt', 'Track pT;pT [GeV];Entries', 100, 0, 20)
        self.histograms['n_tracks'] = ROOT.TH1F('n_tracks', 'Number of tracks;N tracks;Events', 100, 0, 500)
        
        self.histograms['dimuon_mass'] = ROOT.TH1F('dimuon_mass', 'Dimuon mass;M(#mu#mu) [GeV];Entries', 100, 2.0, 12.0)
        self.histograms['jpsi_mass'] = ROOT.TH1F('jpsi_mass', 'Jpsi candidate mass;M(#mu#mu) [GeV];Entries', 100, 2.8, 3.4)
        
        self.histograms['kk_mass'] = ROOT.TH1F('kk_mass', 'KK mass;M(KK) [GeV];Entries', 100, 0.9, 1.2)
        self.histograms['phi_mass'] = ROOT.TH1F('phi_mass', 'Phi candidate mass;M(KK) [GeV];Entries', 100, 0.98, 1.06)
        
        # Gen-level
        self.histograms['gen_jpsi_pt'] = ROOT.TH1F('gen_jpsi_pt', 'Gen Jpsi pT;pT [GeV];Entries', 100, 0, 50)
        self.histograms['gen_phi_pt'] = ROOT.TH1F('gen_phi_pt', 'Gen Phi pT;pT [GeV];Entries', 100, 0, 30)
        
    def analyze(self):
        """Run the analysis"""
        try:
            from DataFormats.FWLite import Events, Handle
        except ImportError:
            print("Error: FWLite not available. Run in CMSSW environment.")
            print("  cd /eos/home-x/xcheng/learn_MC/loopmix_pythia/CMSSW_12_4_14_patch3/src")
            print("  cmsenv")
            return False
        
        # Create handles
        muon_handle = Handle("std::vector<pat::Muon>")
        vertex_handle = Handle("std::vector<reco::Vertex>")
        track_handle = Handle("std::vector<pat::PackedCandidate>")
        genpart_handle = Handle("std::vector<reco::GenParticle>")
        beamspot_handle = Handle("reco::BeamSpot")
        trigger_handle = Handle("edm::TriggerResults")
        
        # Labels
        muon_label = "slimmedMuons"
        vertex_label = "offlineSlimmedPrimaryVertices"
        track_label = "packedPFCandidates"
        genpart_label = "prunedGenParticles"
        beamspot_label = "offlineBeamSpot"
        trigger_label = ("TriggerResults", "", "HLT")
        
        # Loop over files
        for input_file in self.input_files:
            print(f"\nProcessing: {os.path.basename(input_file)}")
            
            events = Events(input_file)
            n_events_file = events.size()
            print(f"  Total events in file: {n_events_file}")
            
            n_to_process = n_events_file
            if self.max_events > 0:
                n_to_process = min(self.max_events, n_events_file)
            
            for i, event in enumerate(events):
                if self.max_events > 0 and i >= self.max_events:
                    break
                    
                self.stats['n_events'] += 1
                
                if (i+1) % 100 == 0:
                    print(f"  Processed {i+1}/{n_to_process} events...")
                
                # Analyze muons
                try:
                    event.getByLabel(muon_label, muon_handle)
                    muons = muon_handle.product()
                    self._analyze_muons(muons)
                except Exception as e:
                    if self.verbose:
                        print(f"  Error reading muons: {e}")
                
                # Analyze tracks
                try:
                    event.getByLabel(track_label, track_handle)
                    tracks = track_handle.product()
                    self._analyze_tracks(tracks)
                except Exception as e:
                    if self.verbose:
                        print(f"  Error reading tracks: {e}")
                
                # Analyze gen particles (MC only)
                try:
                    event.getByLabel(genpart_label, genpart_handle)
                    genparts = genpart_handle.product()
                    self._analyze_gen(genparts)
                except:
                    pass  # May not be available
                
                # Check for complete candidates
                self._check_candidates()
        
        self._print_summary()
        return True
    
    def _analyze_muons(self, muons):
        """Analyze muon collection"""
        self.current_muons = []
        self.current_good_muons = []
        
        n_muons = muons.size()
        self.histograms['n_muons'].Fill(n_muons)
        self.stats['total_muons'] += n_muons
        
        for mu in muons:
            pt = mu.pt()
            eta = mu.eta()
            phi = mu.phi()
            charge = mu.charge()
            
            self.histograms['muon_pt'].Fill(pt)
            self.histograms['muon_eta'].Fill(eta)
            
            self.current_muons.append({
                'pt': pt, 'eta': eta, 'phi': phi, 'charge': charge,
                'p4': make_lorentz_vector(pt, eta, phi, MU_MASS),
                'isGlobal': mu.isGlobalMuon(),
                'isTracker': mu.isTrackerMuon(),
                'isPF': mu.isPFMuon(),
            })
            
            # Good muon selection
            if pt > MUON_PT_MIN and abs(eta) < MUON_ETA_MAX:
                self.current_good_muons.append(self.current_muons[-1])
        
        self.histograms['n_good_muons'].Fill(len(self.current_good_muons))
        
        if n_muons >= 4:
            self.stats['events_4mu'] += 1
        if len(self.current_good_muons) >= 4:
            self.stats['events_4goodmu'] += 1
        
        # Look for Jpsi candidates
        jpsi_candidates = []
        for i in range(len(self.current_good_muons)):
            for j in range(i+1, len(self.current_good_muons)):
                mu1 = self.current_good_muons[i]
                mu2 = self.current_good_muons[j]
                
                if mu1['charge'] * mu2['charge'] < 0:  # Opposite charge
                    mass = (mu1['p4'] + mu2['p4']).M()
                    self.histograms['dimuon_mass'].Fill(mass)
                    
                    if JPSI_MASS_MIN < mass < JPSI_MASS_MAX:
                        self.histograms['jpsi_mass'].Fill(mass)
                        jpsi_candidates.append({
                            'mass': mass,
                            'mu1_idx': i,
                            'mu2_idx': j,
                            'p4': mu1['p4'] + mu2['p4']
                        })
        
        self.current_jpsi = jpsi_candidates
        
        if len(jpsi_candidates) >= 1:
            self.stats['events_1jpsi'] += 1
        if len(jpsi_candidates) >= 2:
            self.stats['events_2jpsi'] += 1
    
    def _analyze_tracks(self, tracks):
        """Analyze track collection for Phi reconstruction"""
        self.current_tracks = []
        self.current_good_tracks = []
        
        n_tracks = tracks.size()
        self.histograms['n_tracks'].Fill(min(n_tracks, 499))
        
        for trk in tracks:
            pt = trk.pt()
            eta = trk.eta()
            phi = trk.phi()
            charge = trk.charge()
            pdgId = trk.pdgId()
            
            # Store all charged tracks
            if abs(charge) > 0 and pt > 0.3:
                self.histograms['track_pt'].Fill(pt)
                
                self.current_tracks.append({
                    'pt': pt, 'eta': eta, 'phi': phi, 'charge': charge,
                    'pdgId': pdgId,
                    'p4': make_lorentz_vector(pt, eta, phi, K_MASS),  # Assume kaon mass
                    'fromPV': trk.fromPV() if hasattr(trk, 'fromPV') else 0,
                })
                
                # Good track selection
                if pt > TRACK_PT_MIN and abs(eta) < TRACK_ETA_MAX:
                    self.current_good_tracks.append(self.current_tracks[-1])
        
        # Look for Phi candidates
        phi_candidates = []
        for i in range(len(self.current_good_tracks)):
            for j in range(i+1, len(self.current_good_tracks)):
                trk1 = self.current_good_tracks[i]
                trk2 = self.current_good_tracks[j]
                
                if trk1['charge'] * trk2['charge'] < 0:  # Opposite charge
                    mass = (trk1['p4'] + trk2['p4']).M()
                    
                    if 0.9 < mass < 1.2:
                        self.histograms['kk_mass'].Fill(mass)
                    
                    if PHI_MASS_MIN < mass < PHI_MASS_MAX:
                        self.histograms['phi_mass'].Fill(mass)
                        phi_candidates.append({
                            'mass': mass,
                            'trk1_idx': i,
                            'trk2_idx': j,
                            'p4': trk1['p4'] + trk2['p4']
                        })
        
        self.current_phi = phi_candidates
        
        if len(phi_candidates) >= 1:
            self.stats['events_1phi'] += 1
    
    def _analyze_gen(self, genparts):
        """Analyze gen-level particles"""
        for gp in genparts:
            pdgId = abs(gp.pdgId())
            status = gp.status()
            
            # Jpsi
            if pdgId == 443:
                self.histograms['gen_jpsi_pt'].Fill(gp.pt())
                self.stats['gen_jpsi'] += 1
            
            # Phi
            if pdgId == 333:
                self.histograms['gen_phi_pt'].Fill(gp.pt())
                self.stats['gen_phi'] += 1
    
    def _check_candidates(self):
        """Check for complete Jpsi+Jpsi+Phi candidates"""
        if hasattr(self, 'current_jpsi') and hasattr(self, 'current_phi'):
            if len(self.current_jpsi) >= 2 and len(self.current_phi) >= 1:
                self.stats['events_2jpsi_1phi'] += 1
    
    def _print_summary(self):
        """Print analysis summary"""
        print("\n" + "="*60)
        print("ANALYSIS SUMMARY")
        print("="*60)
        
        n = self.stats['n_events']
        if n == 0:
            print("No events processed!")
            return
        
        print(f"\nTotal events processed: {n}")
        print(f"\n--- Muon Statistics ---")
        print(f"  Total muons: {self.stats['total_muons']}")
        print(f"  Average muons/event: {self.stats['total_muons']/n:.2f}")
        print(f"  Events with >= 4 muons: {self.stats['events_4mu']} ({100*self.stats['events_4mu']/n:.1f}%)")
        print(f"  Events with >= 4 good muons: {self.stats['events_4goodmu']} ({100*self.stats['events_4goodmu']/n:.1f}%)")
        
        print(f"\n--- Jpsi Candidates ---")
        print(f"  Events with >= 1 Jpsi: {self.stats['events_1jpsi']} ({100*self.stats['events_1jpsi']/n:.1f}%)")
        print(f"  Events with >= 2 Jpsi: {self.stats['events_2jpsi']} ({100*self.stats['events_2jpsi']/n:.1f}%)")
        
        print(f"\n--- Phi Candidates ---")
        print(f"  Events with >= 1 Phi: {self.stats['events_1phi']} ({100*self.stats['events_1phi']/n:.1f}%)")
        
        print(f"\n--- Combined Candidates ---")
        print(f"  Events with 2 Jpsi + 1 Phi: {self.stats['events_2jpsi_1phi']} ({100*self.stats['events_2jpsi_1phi']/n:.1f}%)")
        
        if self.stats['gen_jpsi'] > 0:
            print(f"\n--- Gen-level (MC) ---")
            print(f"  Gen Jpsi count: {self.stats['gen_jpsi']}")
            print(f"  Gen Phi count: {self.stats['gen_phi']}")
        
        print("\n" + "="*60)
        
        # Recommendations
        print("\nRECOMMENDATIONS FOR NtupleMaker:")
        print("-"*40)
        
        if self.stats['events_4goodmu'] < n * 0.5:
            print("  [WARN] Less than 50% of events have 4 good muons")
            print("         Consider loosening muon pT/eta cuts")
        
        if self.stats['events_2jpsi'] < n * 0.1:
            print("  [WARN] Less than 10% of events have 2 Jpsi candidates")
            print("         Check muon selection and mass window")
        
        if self.stats['events_2jpsi_1phi'] > 0:
            print(f"  [OK] Found {self.stats['events_2jpsi_1phi']} events with full Jpsi+Jpsi+Phi candidates")
            print("       Your MINIAOD files appear suitable for the analysis!")
        else:
            print("  [WARN] No complete Jpsi+Jpsi+Phi candidates found")
            print("         This might be due to limited statistics or selection cuts")
    
    def save_histograms(self, output_file):
        """Save histograms to ROOT file"""
        f = ROOT.TFile(output_file, "RECREATE")
        for name, hist in self.histograms.items():
            hist.Write()
        f.Close()
        print(f"\nHistograms saved to: {output_file}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Analyze MINIAOD for Jpsi+Jpsi+Phi')
    parser.add_argument('input', nargs='*',
                        default=['/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/'],
                        help='Input files or directory')
    parser.add_argument('-n', '--max-events', type=int, default=1000,
                        help='Maximum events to analyze')
    parser.add_argument('-o', '--output', type=str, default='jjp_analysis.root',
                        help='Output histogram file')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose output')
    
    args = parser.parse_args()
    
    # Find input files
    import glob
    input_files = []
    for inp in args.input:
        if os.path.isdir(inp):
            input_files.extend(glob.glob(os.path.join(inp, "*.root")))
        elif os.path.isfile(inp):
            input_files.append(inp)
        else:
            input_files.extend(glob.glob(inp))
    
    if not input_files:
        print("No input files found!")
        return 1
    
    print(f"Found {len(input_files)} input file(s)")
    
    # Run analysis
    analyzer = JpsiJpsiPhiAnalyzer(input_files, args.max_events, args.verbose)
    if analyzer.analyze():
        analyzer.save_histograms(args.output)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

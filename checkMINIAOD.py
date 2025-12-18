#!/usr/bin/env python3
"""
=============================================================================
  MINIAOD Checker for Jpsi+Jpsi+Phi Analysis
=============================================================================
  This script checks if the MINIAOD files contain the required collections
  and variables needed by the NtupleMaker (MultiLepPAT.cc).
  
  Required Collections for MultiLepPAT:
    - offlineSlimmedPrimaryVertices (reco::VertexCollection)
    - slimmedMuons (pat::Muon)
    - packedPFCandidates (pat::PackedCandidate) - for tracks (K mesons)
    - offlineBeamSpot (reco::BeamSpot)
    - TriggerResults::HLT (edm::TriggerResults)
    - prunedGenParticles/genParticles (reco::GenParticleCollection) - for MC
  
  Author: Auto-generated
  Date: 2024
=============================================================================
"""

import ROOT
import os
import sys
import glob
from collections import defaultdict

# Enable ROOT batch mode
ROOT.gROOT.SetBatch(True)

class MINIAODChecker:
    """Check MINIAOD files for required collections and variables"""
    
    # Required collections for MultiLepPAT NtupleMaker
    REQUIRED_COLLECTIONS = {
        # Collection name pattern: (description, minimum entries per event, required)
        "slimmedMuons": ("PAT Muons for Jpsi reconstruction", 4, True),  # Need 4 muons for 2 Jpsi
        "offlineSlimmedPrimaryVertices": ("Primary Vertices", 1, True),
        "packedPFCandidates": ("Packed PF Candidates for tracks", 2, True),  # Need 2 K for Phi
        "offlineBeamSpot": ("Beam Spot", 1, True),
        "TriggerResults": ("HLT Trigger Results", 0, True),
        "prunedGenParticles": ("Gen Particles for MC truth", 0, False),  # Optional for MC
    }
    
    # Muon quality requirements (from MultiLepPAT)
    MUON_PT_CUT = 2.0  # GeV - typical soft muon pt cut
    MUON_ETA_CUT = 2.4
    
    # Jpsi mass window
    JPSI_MASS_MIN = 2.9  # GeV
    JPSI_MASS_MAX = 3.3  # GeV
    
    # Phi mass window
    PHI_MASS_MIN = 0.99  # GeV
    PHI_MASS_MAX = 1.05  # GeV
    
    # Particle masses
    MU_MASS = 0.1056583745  # GeV
    K_MASS = 0.493677  # GeV
    
    def __init__(self, input_path, max_events=100, verbose=True):
        """
        Initialize the checker
        
        Args:
            input_path: Path to MINIAOD file or directory containing files
            max_events: Maximum number of events to check per file
            verbose: Print detailed information
        """
        self.input_path = input_path
        self.max_events = max_events
        self.verbose = verbose
        self.files = []
        self.results = defaultdict(dict)
        
        # Setup ROOT for CMSSW
        self._setup_root()
        
    def _setup_root(self):
        """Setup ROOT/FWLite for reading MINIAOD"""
        try:
            # Load FWLite libraries
            ROOT.gSystem.Load("libFWCoreFWLite.so")
            ROOT.gSystem.Load("libDataFormatsFWLite.so")
            ROOT.FWLiteEnabler.enable()
        except Exception as e:
            print(f"Warning: Could not load FWLite: {e}")
            print("Will try to use PyROOT directly")
            
    def find_files(self):
        """Find all MINIAOD root files in the input path"""
        if os.path.isfile(self.input_path):
            self.files = [self.input_path]
        elif os.path.isdir(self.input_path):
            self.files = glob.glob(os.path.join(self.input_path, "*.root"))
        else:
            # Try as glob pattern
            self.files = glob.glob(self.input_path)
        
        if not self.files:
            print(f"Error: No ROOT files found at {self.input_path}")
            return False
            
        print(f"Found {len(self.files)} ROOT file(s)")
        return True
        
    def check_file(self, filepath):
        """Check a single MINIAOD file"""
        print(f"\n{'='*60}")
        print(f"Checking: {os.path.basename(filepath)}")
        print(f"{'='*60}")
        
        result = {
            'filepath': filepath,
            'valid': True,
            'collections': {},
            'n_events': 0,
            'events_with_4mu': 0,
            'events_with_2K': 0,
            'events_with_jpsi_candidate': 0,
            'events_with_phi_candidate': 0,
            'issues': []
        }
        
        try:
            # Open file
            f = ROOT.TFile.Open(filepath, "READ")
            if not f or f.IsZombie():
                result['valid'] = False
                result['issues'].append("Cannot open file")
                return result
            
            # Get the Events tree
            events = f.Get("Events")
            if not events:
                result['valid'] = False
                result['issues'].append("No 'Events' tree found")
                f.Close()
                return result
            
            result['n_events'] = events.GetEntries()
            print(f"Total events in file: {result['n_events']}")
            
            # Check for required branches/collections
            branch_list = [b.GetName() for b in events.GetListOfBranches()]
            
            print(f"\n--- Checking Required Collections ---")
            for collection, (desc, min_entries, required) in self.REQUIRED_COLLECTIONS.items():
                # Find matching branches
                matching = [b for b in branch_list if collection in b]
                if matching:
                    result['collections'][collection] = {
                        'found': True,
                        'branches': matching[:5],  # Show first 5
                        'total_branches': len(matching)
                    }
                    print(f"  [OK] {collection}: {len(matching)} branches found")
                else:
                    result['collections'][collection] = {
                        'found': False,
                        'branches': [],
                        'total_branches': 0
                    }
                    status = "MISSING (Required)" if required else "Not found (Optional)"
                    print(f"  [{'FAIL' if required else 'WARN'}] {collection}: {status}")
                    if required:
                        result['issues'].append(f"Missing required collection: {collection}")
            
            # Detailed event-level analysis
            print(f"\n--- Event-Level Analysis (checking up to {self.max_events} events) ---")
            self._analyze_events(events, result)
            
            f.Close()
            
        except Exception as e:
            result['valid'] = False
            result['issues'].append(f"Error: {str(e)}")
            
        return result
    
    def _analyze_events(self, events, result):
        """Analyze events for physics content"""
        n_check = min(self.max_events, events.GetEntries())
        
        muon_counts = []
        track_counts = []
        good_muon_counts = []
        
        for i in range(n_check):
            events.GetEntry(i)
            
            # Count muons
            try:
                n_muons = events.nSlimmedMuons if hasattr(events, 'nSlimmedMuons') else 0
                # Alternative method
                if n_muons == 0:
                    n_muons = getattr(events, 'patMuons_slimmedMuons__PAT.obj.size()', 0)
            except:
                n_muons = 0
            
            muon_counts.append(n_muons)
            
            if n_muons >= 4:
                result['events_with_4mu'] += 1
        
        # Summary statistics
        if muon_counts:
            avg_muons = sum(muon_counts) / len(muon_counts)
            max_muons = max(muon_counts)
            min_muons = min(muon_counts)
            print(f"  Muon statistics (from {n_check} events):")
            print(f"    - Average: {avg_muons:.2f}")
            print(f"    - Min/Max: {min_muons}/{max_muons}")
            print(f"    - Events with >= 4 muons: {result['events_with_4mu']} ({100*result['events_with_4mu']/n_check:.1f}%)")
        
        # Check for required branches more carefully
        print(f"\n  Key branch availability:")
        key_branches = [
            ('slimmedMuons', 'patMuons_slimmedMuons'),
            ('packedPFCandidates', 'patPackedCandidates_packedPFCandidates'),
            ('primaryVertices', 'recoVertexs_offlineSlimmedPrimaryVertices'),
            ('beamSpot', 'recoBeamSpot_offlineBeamSpot'),
            ('triggerResults', 'edmTriggerResults_TriggerResults'),
            ('genParticles', 'recoGenParticles_prunedGenParticles'),
        ]
        
        branch_list = [b.GetName() for b in events.GetListOfBranches()]
        for name, pattern in key_branches:
            matches = [b for b in branch_list if pattern.lower() in b.lower()]
            if matches:
                print(f"    [OK] {name}: found")
            else:
                alt_matches = [b for b in branch_list if name.lower() in b.lower()]
                if alt_matches:
                    print(f"    [OK] {name}: found (alternative pattern)")
                else:
                    print(f"    [WARN] {name}: not found")
    
    def check_all(self):
        """Check all files"""
        if not self.find_files():
            return False
        
        for filepath in self.files:
            self.results[filepath] = self.check_file(filepath)
        
        self._print_summary()
        return True
    
    def _print_summary(self):
        """Print overall summary"""
        print(f"\n{'='*60}")
        print("SUMMARY")
        print(f"{'='*60}")
        
        n_valid = sum(1 for r in self.results.values() if r['valid'] and not r['issues'])
        n_with_issues = sum(1 for r in self.results.values() if r['issues'])
        n_invalid = sum(1 for r in self.results.values() if not r['valid'])
        
        print(f"Files checked: {len(self.files)}")
        print(f"  - Valid (no issues): {n_valid}")
        print(f"  - Valid (with issues): {n_with_issues}")
        print(f"  - Invalid: {n_invalid}")
        
        total_events = sum(r['n_events'] for r in self.results.values())
        total_4mu = sum(r['events_with_4mu'] for r in self.results.values())
        
        print(f"\nTotal events: {total_events}")
        print(f"Events with >= 4 muons: {total_4mu}")
        
        if n_with_issues > 0 or n_invalid > 0:
            print(f"\n--- Issues Found ---")
            for filepath, result in self.results.items():
                if result['issues']:
                    print(f"\n{os.path.basename(filepath)}:")
                    for issue in result['issues']:
                        print(f"  - {issue}")


def check_with_fwlite(filepath, max_events=10):
    """
    Alternative check using FWLite for more detailed analysis
    """
    print("\n" + "="*60)
    print("FWLite Detailed Check")
    print("="*60)
    
    try:
        from DataFormats.FWLite import Events, Handle
        
        events = Events(filepath)
        
        # Handles for various collections
        muon_handle = Handle("vector<pat::Muon>")
        vertex_handle = Handle("vector<reco::Vertex>")
        track_handle = Handle("vector<pat::PackedCandidate>")
        trigger_handle = Handle("edm::TriggerResults")
        genpart_handle = Handle("vector<reco::GenParticle>")
        beamspot_handle = Handle("reco::BeamSpot")
        
        # Labels (MINIAOD standard)
        muon_label = ("slimmedMuons", "", "PAT")
        vertex_label = ("offlineSlimmedPrimaryVertices", "", "RECO")
        track_label = ("packedPFCandidates", "", "PAT")
        trigger_label = ("TriggerResults", "", "HLT")
        genpart_label = ("prunedGenParticles", "", "PAT")
        beamspot_label = ("offlineBeamSpot", "", "RECO")
        
        # Statistics
        n_events = 0
        n_with_4mu = 0
        n_with_good_4mu = 0
        n_with_jpsi = 0
        n_with_tracks = 0
        
        muon_pt_list = []
        muon_eta_list = []
        track_pt_list = []
        
        print(f"\nAnalyzing up to {max_events} events with FWLite...")
        
        for i, event in enumerate(events):
            if i >= max_events:
                break
            n_events += 1
            
            # Check muons
            try:
                event.getByLabel(muon_label[0], muon_label[1], muon_label[2], muon_handle)
                muons = muon_handle.product()
                
                n_muons = muons.size()
                good_muons = []
                
                for mu in muons:
                    pt = mu.pt()
                    eta = abs(mu.eta())
                    muon_pt_list.append(pt)
                    muon_eta_list.append(eta)
                    
                    # Basic muon selection (soft muon like cuts)
                    if pt > 2.0 and eta < 2.4:
                        good_muons.append(mu)
                
                if n_muons >= 4:
                    n_with_4mu += 1
                if len(good_muons) >= 4:
                    n_with_good_4mu += 1
                    
                # Check for Jpsi candidates
                if len(good_muons) >= 2:
                    for i1 in range(len(good_muons)):
                        for i2 in range(i1+1, len(good_muons)):
                            mu1, mu2 = good_muons[i1], good_muons[i2]
                            if mu1.charge() * mu2.charge() < 0:  # opposite charge
                                # Calculate invariant mass
                                p1 = ROOT.TLorentzVector()
                                p2 = ROOT.TLorentzVector()
                                p1.SetPtEtaPhiM(mu1.pt(), mu1.eta(), mu1.phi(), 0.1057)
                                p2.SetPtEtaPhiM(mu2.pt(), mu2.eta(), mu2.phi(), 0.1057)
                                mass = (p1 + p2).M()
                                if 2.9 < mass < 3.3:  # Jpsi mass window
                                    n_with_jpsi += 1
                                    break
                        else:
                            continue
                        break
                        
            except Exception as e:
                print(f"  Event {i}: Error reading muons: {e}")
            
            # Check tracks
            try:
                event.getByLabel(track_label[0], track_label[1], track_label[2], track_handle)
                tracks = track_handle.product()
                if tracks.size() >= 2:
                    n_with_tracks += 1
                    for j, trk in enumerate(tracks):
                        if j < 100:  # Sample first 100 tracks
                            track_pt_list.append(trk.pt())
            except:
                pass
            
            # Print progress
            if (i+1) % 10 == 0:
                print(f"  Processed {i+1} events...")
        
        print(f"\n--- FWLite Analysis Results ---")
        print(f"Events analyzed: {n_events}")
        print(f"Events with >= 4 muons: {n_with_4mu} ({100*n_with_4mu/max(1,n_events):.1f}%)")
        print(f"Events with >= 4 good muons (pt>2, |eta|<2.4): {n_with_good_4mu}")
        print(f"Events with Jpsi candidate: {n_with_jpsi}")
        print(f"Events with >= 2 tracks: {n_with_tracks}")
        
        if muon_pt_list:
            print(f"\nMuon pt statistics:")
            print(f"  Mean: {sum(muon_pt_list)/len(muon_pt_list):.2f} GeV")
            print(f"  Min/Max: {min(muon_pt_list):.2f}/{max(muon_pt_list):.2f} GeV")
        
        if track_pt_list:
            print(f"\nTrack pt statistics:")
            print(f"  Mean: {sum(track_pt_list)/len(track_pt_list):.2f} GeV")
            print(f"  Min/Max: {min(track_pt_list):.2f}/{max(track_pt_list):.2f} GeV")
        
        return True
        
    except ImportError:
        print("FWLite not available. Run in CMSSW environment.")
        return False
    except Exception as e:
        print(f"FWLite check failed: {e}")
        return False


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Check MINIAOD files for Jpsi+Jpsi+Phi analysis')
    parser.add_argument('input', nargs='?', 
                        default='/eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/',
                        help='Input file or directory')
    parser.add_argument('-n', '--max-events', type=int, default=100,
                        help='Maximum events to check per file')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose output')
    parser.add_argument('--fwlite', action='store_true',
                        help='Use FWLite for detailed analysis')
    parser.add_argument('--file', type=str, default=None,
                        help='Check specific file')
    
    args = parser.parse_args()
    
    print("="*60)
    print("MINIAOD Checker for Jpsi+Jpsi+Phi Analysis")
    print("="*60)
    print(f"Input path: {args.input}")
    print(f"Max events per file: {args.max_events}")
    
    input_path = args.file if args.file else args.input
    
    # Basic check using TFile
    checker = MINIAODChecker(input_path, args.max_events, args.verbose)
    checker.check_all()
    
    # Detailed FWLite check if requested
    if args.fwlite and checker.files:
        check_with_fwlite(checker.files[0], min(args.max_events, 50))


if __name__ == "__main__":
    main()

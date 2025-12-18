# MINIAOD Checker for Jpsi+Jpsi+Phi Analysis

这个项目用于检查MINIAOD文件是否包含NtupleMaker (MultiLepPAT.cc) 所需的所有集合和变量。

## 目录结构

```
MINIAODChecker/
├── README.md           # 本文件
├── run_check.sh        # 运行脚本
├── checkStructure.py   # 文件结构检查（安全模式，不读取事例数据）
├── dumpBranches.py     # 输出branch结构
├── fwliteAnalyzer.py   # FWLite物理分析
├── diagnoseMuons.py    # Muon pT/eta诊断工具
└── output/             # 输出目录
```

## 检查结果摘要

### 文件结构检查 ✅
所有必需的集合都存在于MINIAOD文件中：
- `slimmedMuons` - PAT Muons ✅
- `packedPFCandidates` - Tracks ✅  
- `offlineSlimmedPrimaryVertices` - Primary Vertices ✅
- `offlineBeamSpot` - Beam Spot ✅
- `TriggerResults::HLT` - HLT Triggers ✅
- `prunedGenParticles` - MC Truth ✅

### 物理内容检查

**⚠️ 重要发现：Muon pT分布偏低**

诊断分析显示：
- 约66%的reco muon pT在0.5-2.0 GeV范围内
- 约68%的muon在前向区域 (|eta| > 1.5)
- Gen level muon平均pT约2.07 GeV

**选择效率：**
| Muon pT Cut | Events with ≥4 good muons |
|-------------|---------------------------|
| pt > 1 GeV  | ~12% |
| pt > 2 GeV  | ~0%  |
| pt > 3 GeV  | ~0%  |

### 建议

1. **降低Muon pT阈值**：建议将MultiLepPAT中的`MuPt_c`参数从2.0 GeV降低到1.0 GeV
2. **考虑使用Soft Muon ID**：由于是低pT样本
3. **验证触发效率**：检查低pT Jpsi触发器是否可用

## 需要检查的集合

根据 MultiLepPAT.cc，以下集合是必需的：

| 集合名称 | 用途 | 必需 |
|---------|------|------|
| `slimmedMuons` | PAT Muons，用于Jpsi重建 | ✓ |
| `offlineSlimmedPrimaryVertices` | Primary Vertices | ✓ |
| `packedPFCandidates` | Tracks，用于Phi重建 (K+K-) | ✓ |
| `offlineBeamSpot` | Beam Spot | ✓ |
| `TriggerResults::HLT` | HLT触发结果 | ✓ |
| `prunedGenParticles` | MC真值信息 | 可选 |

## 使用方法

### 1. 设置CMSSW环境

```bash
cd /eos/home-x/xcheng/learn_MC/loopmix_pythia/CMSSW_12_4_14_patch3/src
cmsenv
```

### 2. 运行检查

#### 基础检查（不需要FWLite）
```bash
cd MINIAODChecker
./run_check.sh basic
```

#### 输出branch结构
```bash
./run_check.sh dump
```

#### 物理分析（需要FWLite）
```bash
./run_check.sh analyze -n 500  # 分析500个事例
```

#### 运行所有检查
```bash
./run_check.sh all
```

### 3. 直接运行Python脚本

```bash
# 基础检查
python3 checkMINIAOD.py /eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/ -n 100

# 检查特定文件
python3 checkMINIAOD.py --file /path/to/specific/file.root

# FWLite详细检查
python3 checkMINIAOD.py /path/to/file.root --fwlite

# 物理分析
python3 analyzeJJP.py /eos/home-x/xcheng/learn_MC/JJP_DPS_MC_output/MINIAOD/ -n 1000 -o output.root
```

## 输出解读

### 基础检查输出

- `[OK]` - 集合存在
- `[FAIL]` - 必需集合缺失
- `[WARN]` - 可选集合缺失

### 物理分析输出

分析会检查：
1. 每个事例的muon数量
2. 通过基本选择的"good muon"数量
3. Jpsi候选（不变质量在2.9-3.3 GeV范围内的反号muon对）
4. Phi候选（不变质量在0.98-1.06 GeV范围内的反号track对）
5. 完整的Jpsi+Jpsi+Phi候选

## MultiLepPAT需要的变量

### Muon变量
- `pt`, `eta`, `phi`, `charge`
- `d0`, `dz`
- `isGlobalMuon`, `isTrackerMuon`, `isPFMuon`
- `pixelHits`, `stripHits`
- `chi2`, `ndof`
- Trigger matching

### Track变量（用于K介子）
- `pt`, `eta`, `phi`, `charge`
- `fromPV`, `pvAssocQuality`
- `dxy`, `dz`

### Vertex变量
- `x`, `y`, `z`
- `chi2`, `ndof`
- `isValid`

## 注意事项

1. **CMSSW版本兼容性**: 确保MINIAOD的CMSSW版本与分析环境兼容
2. **事例数量**: 建议至少检查100-1000个事例以获得可靠统计
3. **选择效率**: 如果事例通过率很低，可能需要调整NtupleMaker中的选择条件

# MVICH — Multi-View Invariant Context Hypergraph Learning for Cross-Project Defect Prediction

MVICH learns local contexts from labeled source projects and connects them to compatible unlabeled target modules through weighted hyperedges. This package accompanies the study of 23 projects across five dataset families.

| Repository item | Contents |
|---|---|
| [Dataset/](Final-Dataset-MVICH/) | Benchmark projects grouped by dataset family |
| [Mvich.py](MVICH.py) | MVICH implementation |
| [Baseline implementations/](Baseline%20implementations/) | Implementations of the six RQ1 comparison methods |
| README.md | Dataset definitions, metric mappings, experimental settings and results |

## Datasets

Each project serves once as the target. The remaining projects in the same family form the source pool. A label of 1 denotes a defective instance.

| Family | Projects | Metrics | Semantic views | Label column | Positive value |
|---|---|---:|---:|---|---|
| AEEEM | Equinox, Jdt, Lucene, Mylyn, Pde | 61 | 4 | `class` | `buggy` |
| GitHub | Corefx, Django, Nova | 14 | 3 | `contains_bug` | Positive count |
| JIRA | Activemq-5.0.0, Camel-2.10.0, Derby-10.2.1.6, Groovy-1_5_7, Hbase-0.94.0, Hive-0.10.0, Jruby-1.1, Lucene-2.3.0, Wicket-1.3.0.a-1 | 65 | 5 | `RealBug` | `TRUE` |
| Kamei | Bugzilla, Columba, Postgres | 14 | 3 | `bug` | `1` |
| ReLink | Apache, Safe, Zxing | 26 | 2 | `isDefective` | `buggy` |

<details>
<summary>Dataset sources</summary>

- **AEEEM** — D’Ambros, Lanza and Robbes. *Evaluating defect prediction approaches: A benchmark and an extensive comparison.* Empirical Software Engineering 17, 531–577.
- **GitHub** — Song and Minku. *A procedure to continuously evaluate predictive performance of just-in-time software defect prediction models during software development.* IEEE Transactions on Software Engineering 49(2), 646–666.
- **JIRA** — Yatish et al. *Mining software defects: Should we consider affected releases?* ICSE 2019.
- **Kamei** — Kamei et al. *A large-scale empirical study of just-in-time quality assurance.* IEEE Transactions on Software Engineering 39(6), 757–773.
- **ReLink** — Wu et al. *ReLink: Recovering links between bugs and changes.* ESEC/FSE 2011.

</details>

## Metric definitions and semantic views

Each retained metric belongs to one predefined semantic view in its family. The assignments remain fixed across folds. The full-space layer uses all retained metrics jointly and is excluded from the semantic view count.

<details>
<summary>AEEEM — 61 metrics in 4 views</summary>

| Metric | Definition | Semantic view |
|---|---|---|
| `ck_oo_wmc` | Weighted method count | Complexity / Size |
| `ck_oo_noa` | Number of attributes | Complexity / Size |
| `ck_oo_nopa` | Number of public attributes | Complexity / Size |
| `ck_oo_nopra` | Number of private attributes | Complexity / Size |
| `ck_oo_loc` | Number of lines of code | Complexity / Size |
| `ck_oo_nom` | Number of methods | Complexity / Size |
| `ck_oo_nopm` | Number of public methods | Complexity / Size |
| `ck_oo_noprm` | Number of private methods | Complexity / Size |
| `ck_oo_rfc` | Response for class | Coupling / Cohesion |
| `ck_oo_cbo` | Coupling between objects | Coupling / Cohesion |
| `ck_oo_lcom` | Lack of cohesion in methods | Coupling / Cohesion |
| `ck_oo_fanin` | Number of other classes that reference the class | Coupling / Cohesion |
| `ck_oo_fanout` | Number of other classes referenced by the class | Coupling / Cohesion |
| `ck_oo_dit` | Depth of inheritance tree | Inheritance |
| `ck_oo_noc` | Number of children | Inheritance |
| `ck_oo_noai` | Number of attributes inherited | Inheritance |
| `ck_oo_nomt` | Number of methods inherited | Inheritance |
| `WCHU_wmc` | Weighted churn of weighted method count | Evolution / History |
| `WCHU_dit` | Weighted churn of depth of inheritance tree | Evolution / History |
| `WCHU_rfc` | Weighted churn of response for class | Evolution / History |
| `WCHU_noc` | Weighted churn of number of children | Evolution / History |
| `WCHU_cbo` | Weighted churn of coupling between objects | Evolution / History |
| `WCHU_lcom` | Weighted churn of lack of cohesion in methods | Evolution / History |
| `WCHU_fanin` | Weighted churn of number of other classes that reference the class | Evolution / History |
| `WCHU_fanout` | Weighted churn of number of other classes referenced by the class | Evolution / History |
| `WCHU_noa` | Weighted churn of number of attributes | Evolution / History |
| `WCHU_nopa` | Weighted churn of number of public attributes | Evolution / History |
| `WCHU_nopra` | Weighted churn of number of private attributes | Evolution / History |
| `WCHU_noai` | Weighted churn of number of attributes inherited | Evolution / History |
| `WCHU_loc` | Weighted churn of number of lines of code | Evolution / History |
| `WCHU_nom` | Weighted churn of number of methods | Evolution / History |
| `WCHU_nopm` | Weighted churn of number of public methods | Evolution / History |
| `WCHU_noprm` | Weighted churn of number of private methods | Evolution / History |
| `WCHU_nomt` | Weighted churn of number of methods inherited | Evolution / History |
| `LDHH_wmc` | Linearly decayed history entropy of weighted method count | Evolution / History |
| `LDHH_dit` | Linearly decayed history entropy of depth of inheritance tree | Evolution / History |
| `LDHH_rfc` | Linearly decayed history entropy of response for class | Evolution / History |
| `LDHH_noc` | Linearly decayed history entropy of number of children | Evolution / History |
| `LDHH_cbo` | Linearly decayed history entropy of coupling between objects | Evolution / History |
| `LDHH_lcom` | Linearly decayed history entropy of lack of cohesion in methods | Evolution / History |
| `LDHH_fanin` | Linearly decayed history entropy of number of other classes that reference the class | Evolution / History |
| `LDHH_fanout` | Linearly decayed history entropy of number of other classes referenced by the class | Evolution / History |
| `LDHH_noa` | Linearly decayed history entropy of number of attributes | Evolution / History |
| `LDHH_nopa` | Linearly decayed history entropy of number of public attributes | Evolution / History |
| `LDHH_nopra` | Linearly decayed history entropy of number of private attributes | Evolution / History |
| `LDHH_noai` | Linearly decayed history entropy of number of attributes inherited | Evolution / History |
| `LDHH_loc` | Linearly decayed history entropy of number of lines of code | Evolution / History |
| `LDHH_nom` | Linearly decayed history entropy of number of methods | Evolution / History |
| `LDHH_nopm` | Linearly decayed history entropy of number of public methods | Evolution / History |
| `LDHH_noprm` | Linearly decayed history entropy of number of private methods | Evolution / History |
| `LDHH_nomt` | Linearly decayed history entropy of number of methods inherited | Evolution / History |
| `CvsEntropy` | Entropy of CVS change log | Evolution / History |
| `CvsWEntropy` | Weighted Entropy of CVS change log | Evolution / History |
| `CvsLogEntropy` | Logarithmic Entropy of CVS change log | Evolution / History |
| `CvsExpEntropy` | Exponential Entropy of CVS change log | Evolution / History |
| `CvsLinEntropy` | Linear Entropy of CVS change log | Evolution / History |
| `numberOfNonTrivialBugsFoundUntil` | Number of non-trivial bugs found until the corresponding fix | Evolution / History |
| `numberOfCriticalBugsFoundUntil` | Number of critical bugs found until the corresponding fix | Evolution / History |
| `numberOfHighPriorityBugsFoundUntil` | Number of high priority bugs found until the corresponding fix | Evolution / History |
| `numberOfMajorBugsFoundUntil` | Number of major bugs found until the corresponding fix | Evolution / History |
| `numberOfBugsFoundUntil` | Number of bugs found until the corresponding fix | Evolution / History |

</details>

<details>
<summary>GitHub — 14 metrics in 3 views</summary>

| Metric | Definition | Semantic view |
|---|---|---|
| `ns` | Number of modified subsystems in the change | Change Diffusion |
| `nd` | Number of modified code directories | Change Diffusion |
| `nf` | Number of files modified | Change Diffusion |
| `entropy` | Distribution of code changes across files, computed using information entropy | Change Diffusion |
| `la` | Lines of code added | Change Size |
| `ld` | Lines of code deleted | Change Size |
| `lt` | Lines of code in a file before the change | Change Size |
| `fix` | Whether or not the change is a defect fix | Development History / Experience |
| `ndev` | Number of developers who previously modified the changed files | Development History / Experience |
| `age` | Average time interval between the last and the current change | Development History / Experience |
| `nuc` | Number of unique prior changes to the modified files | Development History / Experience |
| `exp` | Developer overall experience | Development History / Experience |
| `rexp` | Developer recent experience | Development History / Experience |
| `sexp` | Developer experience within the modified subsystem | Development History / Experience |

</details>

<details>
<summary>JIRA — 65 metrics in 5 views</summary>

| Metric | Definition | Semantic view |
|---|---|---|
| `AvgCyclomatic` | Average cyclomatic complexity for all nested functions or methods | Complexity / Size |
| `SumCyclomatic` | Sum of cyclomatic complexity of all nested functions or methods | Complexity / Size |
| `AvgCyclomaticModified` | Average modified cyclomatic complexity for all nested functions or methods | Complexity / Size |
| `SumCyclomaticModified` | Sum of modified cyclomatic complexity of all nested functions | Complexity / Size |
| `AvgCyclomaticStrict` | Average strict cyclomatic complexity for all nested functions or methods | Complexity / Size |
| `SumCyclomaticStrict` | Sum of strict cyclomatic complexity of all nested functions or methods | Complexity / Size |
| `AvgEssential` | Average essential complexity for all nested functions or methods | Complexity / Size |
| `SumEssential` | Sum of essential complexity of all nested functions or methods | Complexity / Size |
| `AvgLine` | Average number of lines for all nested functions or methods | Complexity / Size |
| `AvgLineBlank` | Average number of blank lines for all nested functions or methods | Complexity / Size |
| `AvgLineCode` | Average number of lines containing source code for all nested functions | Complexity / Size |
| `AvgLineComment` | Average number of comment lines for all nested functions or methods | Complexity / Size |
| `CountDeclClass` | Number of classes | Complexity / Size |
| `CountDeclClassMethod` | Number of class methods | Complexity / Size |
| `CountDeclClassVariable` | Number of class variables | Complexity / Size |
| `CountDeclFunction` | Number of functions | Complexity / Size |
| `CountDeclInstanceMethod` | Number of instance methods | Complexity / Size |
| `CountDeclInstanceVariable` | Number of instance variables | Complexity / Size |
| `CountDeclMethod` | Number of local (non-inherited) methods | Complexity / Size |
| `CountDeclMethodDefault` | Number of local default methods | Complexity / Size |
| `CountDeclMethodPrivate` | Number of local (non-inherited) private methods | Complexity / Size |
| `CountDeclMethodProtected` | Number of local protected methods | Complexity / Size |
| `CountDeclMethodPublic` | Number of local (non-inherited) public methods | Complexity / Size |
| `CountLine` | Number of physical lines | Complexity / Size |
| `CountLineBlank` | Number of blank lines | Complexity / Size |
| `CountLineCode` | Number of lines containing source code | Complexity / Size |
| `CountLineCodeDecl` | Number of lines containing declarative source code | Complexity / Size |
| `CountLineCodeExe` | Number of lines containing executable source code | Complexity / Size |
| `CountLineComment` | Number of lines containing comments | Complexity / Size |
| `CountSemicolon` | Number of semicolons | Complexity / Size |
| `CountStmt` | Number of statements | Complexity / Size |
| `CountStmtDecl` | Number of declarative statements | Complexity / Size |
| `CountStmtExe` | Number of executable statements | Complexity / Size |
| `MaxCyclomatic` | Maximum cyclomatic complexity of all nested functions or methods | Complexity / Size |
| `MaxCyclomaticModified` | Maximum modified cyclomatic complexity of nested functions or methods | Complexity / Size |
| `MaxCyclomaticStrict` | Maximum strict cyclomatic complexity of nested functions or methods | Complexity / Size |
| `RatioCommentToCode` | Ratio of comment lines to code lines | Complexity / Size |
| `CountPath_Min` | Min number of unique paths through a body of code | Complexity / Size |
| `CountPath_Mean` | Mean number of unique paths through a body of code | Complexity / Size |
| `CountPath_Max` | Max number of unique paths through a body of code | Complexity / Size |
| `MaxNesting_Min` | Min of maximum nesting level of control constructs in the function | Complexity / Size |
| `MaxNesting_Mean` | Mean of maximum nesting level of control constructs in the function | Complexity / Size |
| `MaxNesting_Max` | Max of maximum nesting level of control constructs in the function | Complexity / Size |
| `CountClassCoupled` | Number of other classes to which the class is coupled | Coupling / Dependency |
| `CountInput_Min` | Min number of calling subprograms plus global variables read | Coupling / Dependency |
| `CountInput_Mean` | Mean number of calling subprograms plus global variables read | Coupling / Dependency |
| `CountInput_Max` | Max number of calling subprograms plus global variables read | Coupling / Dependency |
| `CountOutput_Min` | Min number of called subprograms plus global variables set | Coupling / Dependency |
| `CountOutput_Mean` | Mean number of called subprograms plus global variables set | Coupling / Dependency |
| `CountOutput_Max` | Max number of called subprograms plus global variables set | Coupling / Dependency |
| `CountClassBase` | Number of immediate base classes | Inheritance / Cohesion |
| `CountClassDerived` | Number of immediate subclasses | Inheritance / Cohesion |
| `MaxInheritanceTree` | Maximum depth of class in inheritance tree | Inheritance / Cohesion |
| `PercentLackOfCohesion` | 100% minus the average cohesion for package entities | Inheritance / Cohesion |
| `COMM` | Number of Git commits | Change Activity |
| `ADDED_LINES` | Normalized number of lines added to the module | Change Activity |
| `DEL_LINES` | Normalized number of lines deleted from the module | Change Activity |
| `ADEV` | Number of active developers | Developer Activity / Ownership |
| `DDEV` | Number of distinct developers | Developer Activity / Ownership |
| `MINOR_COMMIT` | Developers contributing less than 5% of total code changes | Developer Activity / Ownership |
| `MINOR_LINE` | Developers contributing less than 5% of total LOC | Developer Activity / Ownership |
| `MAJOR_COMMIT` | Developers contributing more than 5% of total code changes | Developer Activity / Ownership |
| `MAJOR_LINES` | Developers contributing more than 5% of total LOC | Developer Activity / Ownership |
| `OWN_COMMIT` | Proportion of code changes by top contributor | Developer Activity / Ownership |
| `OWN_LINE` | Proportion of lines of code by top contributor | Developer Activity / Ownership |

</details>

<details>
<summary>Kamei — 14 metrics in 3 views</summary>

| Metric | Definition | Semantic view |
|---|---|---|
| `NS` | Number of modified subsystems | Change Diffusion |
| `ND` | Number of modified directories | Change Diffusion |
| `NF` | Number of modified files | Change Diffusion |
| `Entropy` | Distribution of modified code across each file, measuring the spread of changes | Change Diffusion |
| `LA` | Lines of code added during the change | Change Size |
| `LD` | Lines of code deleted during the change | Change Size |
| `LT` | Lines of code in a file before the change | Change Size |
| `FIX` | Binary indicator of whether the change is a defect fix (`1`) or not (`0`) | Development History / Experience |
| `NDEV` | Number of distinct developers who previously modified the affected files | Development History / Experience |
| `PD` | Average time interval between the current and previous changes to the files | Development History / Experience |
| `NPT` | Number of unique previous changes to the files | Development History / Experience |
| `EXP` | Developer’s overall experience, typically measured by number of prior commits | Development History / Experience |
| `REXP` | Developer’s recent experience, often computed with time-decay weighting | Development History / Experience |
| `SEXP` | Developer’s experience within the specific subsystem of the modified files | Development History / Experience |

</details>

<details>
<summary>ReLink — 26 metrics in 2 views</summary>

| Metric | Definition | Semantic view |
|---|---|---|
| `AvgCyclomatic` | Average Cyclomatic Complexity | Complexity |
| `AvgCyclomaticModified` | Average Modified Cyclomatic Complexity | Complexity |
| `AvgCyclomaticStrict` | Average Strict Cyclomatic Complexity | Complexity |
| `AvgEssential` | Average Essential Complexity | Complexity |
| `MaxCyclomatic` | Maximum Cyclomatic Complexity of all nested functions | Complexity |
| `MaxCyclomaticModified` | Maximum Modified Cyclomatic Complexity of all nested functions | Complexity |
| `MaxCyclomaticStrict` | Maximum Strict Cyclomatic Complexity of all nested functions | Complexity |
| `SumCyclomatic` | Sum of Cyclomatic Complexity of all nested functions | Complexity |
| `SumCyclomaticModified` | Sum of Modified Cyclomatic Complexity of all nested functions | Complexity |
| `SumCyclomaticStrict` | Sum of Strict Cyclomatic Complexity of all nested functions | Complexity |
| `SumEssential` | Sum of Essential Complexity of all nested functions | Complexity |
| `AvgLine` | Average Lines | Size / Code Volume |
| `AvgLineBlank` | Average Blank Lines | Size / Code Volume |
| `AvgLineCode` | Average Code Lines | Size / Code Volume |
| `AvgLineComment` | Average Comment Lines | Size / Code Volume |
| `CountLine` | Number of Lines | Size / Code Volume |
| `CountLineBlank` | Number of Blank Lines | Size / Code Volume |
| `CountLineCode` | Number of Code Lines | Size / Code Volume |
| `CountLineCodeDecl` | Number of Declarative Code Lines | Size / Code Volume |
| `CountLineCodeExe` | Number of Executable Code Lines | Size / Code Volume |
| `CountLineComment` | Number of Comment Lines | Size / Code Volume |
| `CountSemicolon` | Number of Semicolons | Size / Code Volume |
| `CountStmt` | Number of Statements | Size / Code Volume |
| `CountStmtDecl` | Number of Declarative Statements | Size / Code Volume |
| `CountStmtExe` | Number of executable statements | Size / Code Volume |
| `RatioCommentToCode` | Ratio of Comment Lines to Code Lines | Size / Code Volume |

</details>

## Experimental settings

Each target result is the mean of 30 runs. MVICH and its controlled variants use the same seed sequence. The target features are available during compatibility estimation and hypergraph construction. Target labels are used only after prediction for evaluation and the RQ4 diagnostic analysis.

| Component | MVICH setting |
|---|---|
| Preprocessing | Retain shared metrics and remove identifiers and leakage variables. Impute with source medians. Apply the source-weighted median and interquartile range to both source and target data. |
| Project balancing | For scaling and clustering, each source module receives the reciprocal of its project size. |
| Context discovery | Run weighted K-means independently in each semantic view and the full-space layer. Apply the logarithmic source-pool rule in Eq. (11). |
| Context prototype | Average the project-specific prototypes with equal weight. |
| Reliability | Average coverage, compactness, stability and defect discriminativeness. Omit stability when only one project is represented. |
| Context radius | Average the project-specific 90th percentiles of distances to the context prototype. |
| Target selection | Use γ = 1. Keep the nearest eligible targets up to the ceiling of target size divided by the number of valid contexts in the layer. Resolve ties by fixed module order. |
| Hyperedges | Connect the complete source context to its selected targets. Skip contexts without selected targets. Confidence is source reliability times target compatibility. |
| Propagation | Give each nonempty layer the same coefficient and normalize confidence within each layer. Concatenate scaled, one-step and two-step features as `[X, SX, S²X]`. |
| Source weights | Use 1 plus mean incident confidence, or 1 for an isolated module. Multiply by the source class weight and normalize to unit mean. |
| Classifier | scikit-learn Gradient Boosting with 100 estimators, learning rate 0.1, maximum tree depth 3 and subsampling ratio 1.0 |
| Decision threshold | Estimate from source-only out-of-fold predictions and apply unchanged to the target. |

### Baseline implementations

The six methods use the same within-family target folds and evaluation measures.

| Method | Implementation source | Method-specific procedure |
|---|---|---|
| CFPS | Reimplementation based on [[1]](#baseline-1) | Project similarity and historical prediction performance |
| DSSDPP | [Author resources](https://zenodo.org/records/6651565) and [[2]](#baseline-2) | Distribution-based selection, sampling and domain programming |
| ARRAY | Reimplementation based on [[3]](#baseline-3) | Feature and instance weighting for transfer Naive Bayes |
| SSE | [Author repository](https://github.com/18ywchen2/SSE) and [[4]](#baseline-4) | Semantic and syntactic code encoding |
| MASTER | Reimplementation based on [[5]](#baseline-5) | Source relevance, adaptation and weighted ensembles |
| FEDL | Reimplementation based on [[6]](#baseline-6) | Fuzzy embedding and deep learning |

#### Baseline references

<a name="baseline-1"></a>**[1]** Zhongbin Sun et al. (2021). CFPS: Collaborative filtering based source projects selection for cross-project defect prediction. *Applied Soft Computing*, 99, 106940.

<a name="baseline-2"></a>**[2]** Zhiqiang Li et al. (2022). DSSDPP: Data selection and sampling based domain programming predictor for cross-project defect prediction. *IEEE Transactions on Software Engineering*, 49(4), 1941–1963.

<a name="baseline-3"></a>**[3]** Haonan Tong et al. (2023). ARRAY: Adaptive triple feature-weighted transfer Naive Bayes for cross-project defect prediction. *Journal of Systems and Software*, 202, 111721.

<a name="baseline-4"></a>**[4]** Siyu Jiang et al. (2024). Cross-project defect prediction via semantic and syntactic encoding. *Empirical Software Engineering*, 29(4), 80.

<a name="baseline-5"></a>**[5]** Haonan Tong et al. (2024). MASTER: Multi-source transfer weighted ensemble learning for multiple sources cross-project defect prediction. *IEEE Transactions on Software Engineering*, 50(5), 1281–1305.

<a name="baseline-6"></a>**[6]** Mohammad Azzeh and Mohammad J. Abdel-Rahman (2026). Cross-project software defects prediction using fuzzy embedding and deep learning. *Information and Software Technology*, 190, 107968.

## RQ1 — Comparative performance

### MVICH averages across 23 target projects

| Evaluation metric | Mean |
|---|---:|
| ROC-AUC | 0.78 |
| MCC | 0.33 |
| G-Mean | 0.69 |
| Precision | 0.44 |
| Recall | 0.76 |
| F1-score | 0.56 |

Precision, recall and F1-score are reported only as averages for MVICH.

### Comparison with six baselines

Each project contributes equally to the mean. Brackets show the reported 95% confidence intervals across the 23 projects.

| Method | AUC | MCC | G-Mean |
|---|---:|---:|---:|
| MVICH | 0.78 [0.75, 0.81] | 0.33 [0.29, 0.37] | 0.69 [0.66, 0.72] |
| CFPS | 0.75 [0.72, 0.78] | 0.28 [0.24, 0.33] | 0.53 [0.47, 0.60] |
| DSSDPP | 0.67 [0.64, 0.70] | 0.28 [0.23, 0.33] | 0.63 [0.59, 0.67] |
| ARRAY | 0.74 [0.72, 0.76] | 0.28 [0.24, 0.31] | 0.66 [0.64, 0.67] |
| SSE | 0.69 [0.66, 0.72] | 0.26 [0.22, 0.29] | 0.64 [0.60, 0.68] |
| MASTER | 0.75 [0.72, 0.77] | 0.26 [0.21, 0.31] | 0.53 [0.45, 0.60] |
| FEDL | 0.73 [0.70, 0.77] | 0.25 [0.21, 0.29] | 0.50 [0.44, 0.55] |

<details>
<summary>AUC by target project</summary>

| Target Project | MVICH | CFPS | DSSDPP | ARRAY | SSE | MASTER | FEDL |
|---|---:|---:|---:|---:|---:|---:|---:|
| Equinox | 0.74 | 0.69 | 0.64 | 0.72 | 0.62 | 0.73 | 0.63 |
| Jdt | 0.80 | 0.77 | 0.71 | 0.78 | 0.64 | 0.77 | 0.71 |
| Lucene | 0.75 | 0.72 | 0.67 | 0.73 | 0.71 | 0.72 | 0.74 |
| Mylyn | 0.75 | 0.69 | 0.62 | 0.71 | 0.66 | 0.68 | 0.63 |
| Pde | 0.74 | 0.67 | 0.62 | 0.71 | 0.64 | 0.70 | 0.68 |
| Corefx | 0.70 | 0.66 | 0.53 | 0.66 | 0.62 | 0.69 | 0.62 |
| Django | 0.77 | 0.70 | 0.56 | 0.71 | 0.70 | 0.73 | 0.66 |
| Nova | 0.76 | 0.66 | 0.60 | 0.71 | 0.67 | 0.73 | 0.62 |
| Activemq-5.0.0 | 0.83 | 0.79 | 0.80 | 0.78 | 0.78 | 0.81 | 0.82 |
| Camel-2.10.0 | 0.82 | 0.77 | 0.75 | 0.80 | 0.79 | 0.81 | 0.79 |
| Derby-10.2.1.6 | 0.76 | 0.80 | 0.70 | 0.77 | 0.69 | 0.78 | 0.78 |
| Groovy-1_5_7 | 0.85 | 0.84 | 0.73 | 0.80 | 0.82 | 0.80 | 0.84 |
| Hbase-0.94.0 | 0.87 | 0.85 | 0.64 | 0.76 | 0.70 | 0.79 | 0.82 |
| Hive-0.10.0 | 0.89 | 0.83 | 0.68 | 0.80 | 0.78 | 0.82 | 0.83 |
| Jruby-1.1 | 0.90 | 0.89 | 0.81 | 0.83 | 0.79 | 0.88 | 0.89 |
| Lucene-2.3.0 | 0.86 | 0.79 | 0.74 | 0.73 | 0.67 | 0.70 | 0.85 |
| Wicket-1.3.0.a-1 | 0.85 | 0.73 | 0.81 | 0.83 | 0.77 | 0.85 | 0.75 |
| Bugzilla | 0.73 | 0.70 | 0.59 | 0.69 | 0.64 | 0.63 | 0.72 |
| Columba | 0.73 | 0.73 | 0.63 | 0.70 | 0.65 | 0.71 | 0.72 |
| Postgres | 0.76 | 0.76 | 0.66 | 0.74 | 0.65 | 0.76 | 0.74 |
| Apache | 0.68 | 0.73 | 0.66 | 0.71 | 0.68 | 0.69 | 0.74 |
| Safe | 0.81 | 0.80 | 0.69 | 0.80 | 0.62 | 0.78 | 0.72 |
| Zxing | 0.64 | 0.62 | 0.59 | 0.62 | 0.58 | 0.63 | 0.56 |
| **Average** | **0.78** | 0.75 | 0.67 | 0.74 | 0.69 | 0.75 | 0.73 |

</details>

<details>
<summary>MCC by target project</summary>

| Target Project | MVICH | CFPS | DSSDPP | ARRAY | SSE | MASTER | FEDL |
|---|---:|---:|---:|---:|---:|---:|---:|
| Equinox | 0.29 | 0.18 | 0.29 | 0.32 | 0.26 | 0.17 | 0.22 |
| Jdt | 0.31 | 0.29 | 0.28 | 0.26 | 0.21 | 0.29 | 0.23 |
| Lucene | 0.35 | 0.25 | 0.24 | 0.24 | 0.25 | 0.36 | 0.30 |
| Mylyn | 0.26 | 0.20 | 0.21 | 0.20 | 0.17 | 0.15 | 0.18 |
| Pde | 0.27 | 0.21 | 0.17 | 0.21 | 0.19 | 0.20 | 0.16 |
| Corefx | 0.13 | 0.12 | 0.03 | 0.11 | 0.11 | 0.11 | 0.09 |
| Django | 0.37 | 0.28 | 0.10 | 0.36 | 0.33 | 0.10 | 0.19 |
| Nova | 0.34 | 0.13 | 0.18 | 0.31 | 0.27 | 0.11 | 0.10 |
| Activemq-5.0.0 | 0.41 | 0.30 | 0.46 | 0.32 | 0.39 | 0.38 | 0.29 |
| Camel-2.10.0 | 0.27 | 0.20 | 0.25 | 0.17 | 0.21 | 0.26 | 0.20 |
| Derby-10.2.1.6 | 0.37 | 0.36 | 0.45 | 0.37 | 0.34 | 0.35 | 0.35 |
| Groovy-1_5_7 | 0.39 | 0.37 | 0.27 | 0.15 | 0.27 | 0.35 | 0.38 |
| Hbase-0.94.0 | 0.51 | 0.49 | 0.36 | 0.34 | 0.31 | 0.35 | 0.41 |
| Hive-0.10.0 | 0.45 | 0.38 | 0.37 | 0.29 | 0.36 | 0.34 | 0.39 |
| Jruby-1.1 | 0.46 | 0.49 | 0.47 | 0.34 | 0.37 | 0.53 | 0.46 |
| Lucene-2.3.0 | 0.47 | 0.32 | 0.44 | 0.30 | 0.19 | 0.17 | 0.25 |
| Wicket-1.3.0.a-1 | 0.28 | 0.17 | 0.35 | 0.22 | 0.24 | 0.27 | 0.24 |
| Bugzilla | 0.29 | 0.22 | 0.18 | 0.27 | 0.24 | -0.01 | 0.14 |
| Columba | 0.31 | 0.24 | 0.24 | 0.28 | 0.24 | 0.24 | 0.27 |
| Postgres | 0.30 | 0.26 | 0.29 | 0.34 | 0.21 | 0.32 | 0.32 |
| Apache | 0.23 | 0.45 | 0.33 | 0.43 | 0.44 | 0.38 | 0.19 |
| Safe | 0.48 | 0.45 | 0.36 | 0.46 | 0.21 | 0.47 | 0.33 |
| Zxing | 0.15 | 0.13 | 0.13 | 0.14 | 0.09 | 0.14 | 0.12 |
| **Average** | **0.33** | 0.28 | 0.28 | 0.28 | 0.26 | 0.26 | 0.25 |

</details>

<details>
<summary>G-Mean by target project</summary>

| Target Project | MVICH | CFPS | DSSDPP | ARRAY | SSE | MASTER | FEDL |
|---|---:|---:|---:|---:|---:|---:|---:|
| Equinox | 0.60 | 0.26 | 0.59 | 0.63 | 0.62 | 0.39 | 0.49 |
| Jdt | 0.69 | 0.66 | 0.68 | 0.64 | 0.55 | 0.71 | 0.52 |
| Lucene | 0.67 | 0.34 | 0.65 | 0.66 | 0.69 | 0.54 | 0.31 |
| Mylyn | 0.66 | 0.36 | 0.55 | 0.63 | 0.54 | 0.32 | 0.54 |
| Pde | 0.67 | 0.44 | 0.59 | 0.63 | 0.61 | 0.49 | 0.29 |
| Corefx | 0.63 | 0.60 | 0.36 | 0.60 | 0.58 | 0.64 | 0.58 |
| Django | 0.69 | 0.54 | 0.49 | 0.66 | 0.66 | 0.24 | 0.37 |
| Nova | 0.64 | 0.34 | 0.56 | 0.64 | 0.64 | 0.24 | 0.30 |
| Activemq-5.0.0 | 0.75 | 0.38 | 0.80 | 0.69 | 0.75 | 0.53 | 0.35 |
| Camel-2.10.0 | 0.67 | 0.48 | 0.74 | 0.71 | 0.69 | 0.51 | 0.45 |
| Derby-10.2.1.6 | 0.70 | 0.48 | 0.64 | 0.67 | 0.65 | 0.61 | 0.52 |
| Groovy-1_5_7 | 0.83 | 0.74 | 0.71 | 0.67 | 0.84 | 0.80 | 0.67 |
| Hbase-0.94.0 | 0.81 | 0.78 | 0.56 | 0.67 | 0.64 | 0.69 | 0.66 |
| Hive-0.10.0 | 0.75 | 0.58 | 0.63 | 0.69 | 0.74 | 0.66 | 0.58 |
| Jruby-1.1 | 0.82 | 0.80 | 0.81 | 0.72 | 0.77 | 0.80 | 0.76 |
| Lucene-2.3.0 | 0.69 | 0.40 | 0.72 | 0.65 | 0.61 | 0.45 | 0.32 |
| Wicket-1.3.0.a-1 | 0.77 | 0.67 | 0.81 | 0.69 | 0.73 | 0.54 | 0.64 |
| Bugzilla | 0.60 | 0.41 | 0.53 | 0.62 | 0.52 | 0.12 | 0.30 |
| Columba | 0.67 | 0.62 | 0.61 | 0.62 | 0.61 | 0.52 | 0.57 |
| Postgres | 0.68 | 0.48 | 0.64 | 0.67 | 0.62 | 0.53 | 0.65 |
| Apache | 0.61 | 0.73 | 0.62 | 0.69 | 0.63 | 0.69 | 0.55 |
| Safe | 0.71 | 0.65 | 0.69 | 0.70 | 0.60 | 0.69 | 0.63 |
| Zxing | 0.56 | 0.49 | 0.53 | 0.53 | 0.45 | 0.43 | 0.43 |
| **Average** | **0.69** | 0.53 | 0.63 | 0.66 | 0.64 | 0.53 | 0.50 |

</details>

<details>
<summary>Statistical comparisons</summary>

The Friedman test compares the seven methods across projects. Paired Wilcoxon signed-rank tests compare MVICH with each baseline. Benjamini–Hochberg correction is applied separately within each measure at α = 0.05.

| Metric | Friedman χ² | p-value |
|---|---:|---:|
| AUC | 77.74 | 1.05 × 10⁻¹⁴ |
| MCC | 35.68 | 3.18 × 10⁻⁶ |
| G-Mean | 58.11 | 1.09 × 10⁻¹⁰ |

Each cell reports the Vargha–Delaney A12 effect size, magnitude (M = medium, L = large) and adjusted p-value.

| Comparison | AUC: A12-Magnitude (pBH) | MCC: A12-Magnitude (pBH) | G-Mean: A12-Magnitude (pBH) |
|---|---|---|---|
| MVICH vs CFPS | 0.64-M (1.37 × 10⁻³) | 0.65-M (2.14 × 10⁻³) | 0.81-L (2.10 × 10⁻⁴) |
| MVICH vs DSSDPP | 0.86-L (1.18 × 10⁻⁴) | 0.64-M (7.02 × 10⁻³) | 0.68-M (6.02 × 10⁻³) |
| MVICH vs ARRAY | 0.67-M (2.30 × 10⁻⁴) | 0.65-M (4.62 × 10⁻³) | 0.64-M (6.02 × 10⁻³) |
| MVICH vs SSE | 0.81-L (1.18 × 10⁻⁴) | 0.74-L (1.12 × 10⁻³) | 0.68-M (1.26 × 10⁻³) |
| MVICH vs MASTER | 0.65-M (3.37 × 10⁻⁴) | 0.65-M (4.62 × 10⁻³) | 0.79-L (2.10 × 10⁻⁴) |
| MVICH vs FEDL | 0.68-M (4.26 × 10⁻⁴) | 0.71-L (3.40 × 10⁻⁴) | 0.90-L (1.62 × 10⁻⁴) |

</details>

## Supplementary computational measurements

The timing experiment used one available layer for AEEEM, JIRA and ReLink and two for GitHub and Kamei. These measurements describe this reduced-layer configuration only. Each method was measured over 30 runs per target across 23 targets.

| Method | Mean elapsed time per run | Mean sampled peak memory |
|---|---:|---:|
| Pooled Gradient Boosting | 5.43 s | 365.03 MiB |
| MVICH | 7.31 s | 392.63 MiB |
| MVICH-G | 12.03 s | 393.18 MiB |

Elapsed time covers fold alignment through evaluation, excluding shared data loading. MVICH classifier training averaged 6.84 s. Peak memory is resident memory sampled every 20 ms in a shared process.

| MVICH measurement | Result |
|---|---|
| Mean incidence density | 15.87% |
| Mean incidence sparsity | 84.13% |
| Range of project-average sparsity | 72.17%–94.79% |
| Mean runtime at 25%, 50%, 75% and 100% of source data | 1.86 s, 3.69 s, 5.52 s and 7.31 s, respectively |

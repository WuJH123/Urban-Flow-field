# Beyond coverage: Information loss and mobile–static sensing trade-offs in urban flood flow reconstruction

Research Article draft for Computers, Environment and Urban Systems

Author names, affiliations, corresponding author, funding, competing interests and final repository accession: to be supplied and confirmed by the authors. This is a bounded mechanism manuscript, not a certified operational sensing method.

## Abstract

Mobile cameras can expand flood observations, but coverage does not establish the value of their information for dynamic state reconstruction. We examine the transfer from visual velocity measurements to hydraulic corrections using published urban laboratory experiments, a geographical urban flood model, controlled camera sequences and a new independent street-network geometry. Area- and time-weighted losses are decomposed into update alignment and amplitude, while matched-budget and age-only interventions separate sensing-resource effects from background-error dependence. Complete prescribed BFHGO3 velocity supports yield conditional EPE improvements of 9.26–57.62%, whereas image errors and conservative updates can suppress available information. Repeated same-source measurements preserve two common state–bias ambiguities in a two-component control model. Independent vector constraints remove these ambiguities structurally, but noisy anchors can worsen recovery. On the new controlled streets, mobile sensing leads for a broad pulse and fixed sensing leads for a double pulse under both tested background-error families. Contrasting strategy rankings also persist across three native grid scales in two historical processes. Older observations can help or hinder despite matched positions and counts; both correction amplitude and direction matter. Reliable cross-domain value prediction and external mobile-platform validation remain unresolved. The results support process- and error-dependent sensing design, with explicitly limited geographical and operational generalization.

Keywords: urban flood; mobile sensing; image velocimetry; observation value; hydraulic connectivity; identifiability

## 1. Introduction

Urban flooding changes rapidly along streets, intersections and open spaces. Buildings divide flows and create pathways through which a local observation may inform a distant location, or remain useful only near the camera. Mobile cameras can visit multiple locations and potentially observe conditions between conventional instruments. Their mobility also introduces changes in pose, surface projection and observation time. Consequently, a larger collection of visual vectors is not necessarily a larger collection of useful hydraulic information. The relevant question is which part of the error in the current background can be corrected by the observations that are actually available.

Research on mobile and static urban sensing already recognizes that resource allocation and population or geographical coverage affect performance (Hou et al., 2025). Flood assimilation studies establish that observation location, timing, frequency and quality affect model updates (Dasgupta et al., 2021; Waller et al., 2018). Image velocimetry research supplies synthetic references and real hydraulic datasets for evaluating measurement quality (Bodart et al., 2022; Li et al., 2022). These studies do not justify treating coverage as a surrogate for the correction value of asynchronous, correlated visual velocity measurements. The present study connects these issues through a common set of actual observations, background estimates and stored reconstruction arrays.

Two distinctions are essential. First, measurement accuracy is a property of an observation relative to an appropriately supported reference; reconstruction value is the reduction of error in a specified state estimate. Accurate local observations may be weakly connected to the target error, and a conservative estimator may apply only a negligible correction. Second, additional measurements need not supply independent information. A shared camera or scale error can remain indistinguishable from a coherent state increment. Bias-aware assimilation has long recognized this difficulty (Dee, 2005); here we test its consequences for finite visual-observation designs rather than propose a new identifiability theory.

We address three questions. RQ1 asks which reconstruction benefits can be demonstrated with source-supported real velocity measurements and their actual spatial and temporal supports. RQ2 asks how errors, shared ambiguities and update suppression reduce the usefulness of mobile visual information. RQ3 asks how background error and urban spatial structure change the relative value of fixed and mobile sensing. The contribution is a controlled, evidence-graded comparison, including negative results. We do not develop a further observation-value predictor, require universal positive gains, or claim autonomous urban vehicle velocimetry.

## 2. Experimental data and numerical scenarios

### 2.1 Physical experiments and reference semantics

The Liège dataset provides eight urban layouts with published steady visual velocity means (Li et al., 2022). We retain all prescribed spatial tasks and four surface/depth conversion sensitivities. CO was used in earlier development, and all historical hydraulic results are exposed. Six layouts excluding CO and CE form the main transfer assessment; the CE layout remains a sensitivity case because its source coordinate extent cannot be uniquely reconciled with the array dimensions. Source Fudaa reports support a nominal 0.02 m interrogation width in the views actually inspected. A common published visual reference is not an independent dense instrument truth.

BFHGO3 provides non-steady city-block experiments with different storage configurations (Mejía-Morales et al., 2023). We use the three available HLSS configurations and the complete prescribed local velocity supports at PRS and PLS. Rows sampled every 0.04 s represent overlapping 2 s PIV statistics. Targets are therefore thinned at the prescribed 2 s interval rather than interpreted as independent 25 Hz instantaneous measurements. Raw source velocity values are retained; no missing reference velocity is filled. Source inflow ceases before some velocity records end. Zero-after-record and held-endpoint continuations are conditional forcing sensitivities, not measured tails. Time-anchor shifts of −1, 0 and +1 s and surface/depth conversions are retained.

Instrumental stage and discharge are assessed separately from local visual velocities. Improving a velocity reconstruction does not demonstrate improved water level, discharge or mass conservation. Fagour profiles, River Tweed, VGC2020, Bodart and the earlier real-city video audits remain source-context evidence in the historical registry. They are not relabelled as new final experiments or as paired measurements of the numerical city event.

### 2.2 Urban geographical and camera scenarios

The Rive-de-Gier numerical model uses an existing geographical domain, terrain and building representation. H04–H11 are historical exposed evidence. H06–H09 cross four prescribed non-steady processes with amplitude, delay and roughness background errors. Each process is assessed with fixed, moving and multipath schedules, three revisit settings and ideal or empirical image-error observations. Equal retained-vector and equal attempted-vector budgets answer different questions and are reported separately. Initial maps and nominal surface assumptions are supplied in the camera studies. These are controlled geographical camera experiments, not unassisted flood videos from a moving vehicle.

The final independent capacity test uses a frozen 80 × 60 m controlled street geometry with three building obstacles, a planar sloping bed and two distinct inflow-stage histories. A public geographical-data request returned HTTP406, so the permitted controlled fallback is explicitly used. J01 has a broad triangular pulse; J02 has two separated pulses. Native ANUGA references use Manning n=0.03. Backgrounds use an amplitude factor of 0.8 or n=0.05, with predeclared neighbouring ensemble members. The model runs for 180 s at 1 s output and nominal 3 m mesh scale. Its synthetic forcing is not a reconstructed historical urban flood. This design provides an additional spatial mechanism control, not cross-city geographical certification.

### 2.3 External mobile measurement audit

We audit both official MARV releases associated with Legleiter et al. (2023, 2026). Actual ADCP files, source metadata and image catalogues were acquired. The 2025 image archives have nominal sizes from 5.73 to 24.68 GB, but requests to the supplied archive endpoints returned a short HTML page rather than a ZIP archive. HTTP206 alone was insufficient evidence of successful image acquisition. The 2021 source directs users to EarthExplorer; its catalogue contains actual image names, dates, projections and footprints, but the required image pair was not acquired in this execution.

Source ADCP quantities are depth-averaged east and north velocities. The 2021 measurements and imagery were collected on successive days, and the 2025 tables also require an explicit timing and representativeness assessment. A published method or available DOI does not establish a local instantaneous surface-velocity pairing. We therefore report no external mobile velocity accuracy. This negative access/qualification result limits the manuscript's real-platform claims.

## 3. Methodology

### 3.1 Observation supports and evidence grades

Each observation has a location, spatial support, interval start and end, availability time, physical variable, quality information and source. Intervals are sampled with piecewise-linear integration when the estimator uses interval supports. Steady Liège fields use a logical support variable rather than fictitious seconds. Causal experiments only use intervals available by the target time; the main full-field reconstructions can use observations before and after targets and are explicitly offline. Direct estimates, numerical references, interpolation and source visual means retain distinct labels.

We distinguish independent physical instruments (A), visual references (B), controlled numerical states (C) and algorithmic or interpolated products (D). These labels describe evidence type rather than a universal accuracy ordering. Synthetic controls can isolate mechanisms but cannot certify field accuracy. The real-city manual trajectories accepted in earlier work remain limited local visual evidence; no new human labels are generated here.

### 3.2 Reconstruction methods and fixed comparison rules

Existing V0, V1 and V2 implementations are frozen. V0 uses a coverage-related score, V1 uses a simpler reliability formulation and V2 uses topology, interval support and shared-error sensitivity. The predictors consume background ensembles, static geometry, observed velocities, timestamps and observable quality. Test reference states, reference wetness and injected-error labels are excluded from predictor inputs. The model covariance, time scale, spatial scale and H04 development residual model are not retuned in the final experiments.

Prediction scores and update engines are separate components. Because V2 changes both, apparent performance differences cannot automatically be attributed to its score. We therefore retain a common-V1-engine selection ablation: candidate scores choose a strategy, but realized value is evaluated using the same V1 update for all scorers. Always-accept, reject-to-background and reference-dependent oracle controls provide context. The oracle is retrospective and is never an operational rule.

### 3.3 Information-loss decomposition

Let r be reference minus background and δ be reconstruction minus background. On one fixed physical support, W contains normalized area and time weights. The squared-vector-error reduction is ΔL=2rᵀWδ−δᵀWδ. With q=||δ||W/||r||W and a=rᵀWδ/(||r||W||δ||W), normalized squared-loss gain is 2qa−q². This is the standard expansion of squared error, not a new mathematical result. Scalar BFH velocities use the corresponding scalar expression. Degenerate zero-norm cases retain absolute losses and undefined ratios remain missing.

EPE is the weighted mean Euclidean endpoint error and is reported separately; it cannot be substituted into the squared-loss identity. Historical value-prediction scores use component MSE, which differs by a factor of two from squared vector norm for two components. The final decomposition explicitly names its convention. Alignment and needed corrections use evaluation references and are restricted to post-evaluation interpretation.

We apply this calculation to all qualified stored arrays, including ordered O0–O5 replacements and interaction controls. Replacement stages distinguish image motion, camera pose, surface geometry, physical representativeness and spatiotemporal support. These sequential changes interact; their differences are not presented as independent additive error contributions. Background structure is summarized with component biases, fixed-lag temporal correlation and near-neighbour residual directional agreement, which are proxies rather than fitted universal correlation lengths.

### 3.4 Shared-error identifiability and independent anchors

The controlled observation model is d=HΔU+Zβ+ε. Its imposed state template is the earlier Ref-layout published visual mean minus its numerical background; this is a controlled template, not an independently measured true state error. State and clip-shared bias are both velocity increments in m/s, avoiding arbitrary unit-induced condition numbers. We inspect [H,Z], its singular values and null space. Original one-component designs have ranks 60/61 and 63/64; the explicit two-component, four-clip final system has two common-offset null modes. Repetitions of 1, 4 and 16 add same-source measurements without changing the original ambiguity.

Constraints include one scalar state anchor, parallel directional anchors, an independent velocity vector, an independent additive-bias vector and two nonparallel directions. Their projection onto the original null space determines whether they remove the ambiguity. A zero-mean-bias regularizer is included as a mathematical solution-selection control, not physical independent evidence. Additive-bias anchors are not claimed to reproduce a full multiplicative camera-scale calibration.

Visual noise is 0.01 m/s in the controlled model. Anchor noise standard deviations are 0.001, 0.01, 0.05 and 0.1 m/s. At four repetitions we run 32 declared noise realizations per applicable setting and report mean and empirical P10–P90 recovery errors. These describe the imposed noise model, not calibrated field confidence intervals. Rank tolerances are varied relative to the largest singular value. Full rank establishes structural identifiability; it does not guarantee a smaller recovery error at finite noise.

### 3.5 Matched sensing interventions

Historical strategy pairs are matched by process, background, method, quality, revisit and budget. Equal attempts permit rejection to change retained count; equal retained count isolates another resource comparison. Geometry screening uses observable static obstacles and background wetness. Temporal-age controls hold positions, vector count and ideal quality fixed, changing only the source interval relative to target time. They are causal counterfactuals and not demonstrations of feasible time-shifted vehicle trajectories.

The independent controlled geometry uses the same predeclared observation-generation rules and at most 60 retained vectors per strategy. Both the actual retained counts and spatial coverage are saved. Numerical reference values generate controlled measurements, while H04 residual blocks provide the empirical-error condition. These blocks are a transferred error model, not a new real-camera acquisition. The reference state is used to generate the synthetic experiment and to evaluate it, not to select observation locations or tune the estimator.

### 3.6 Native-grid robustness and independent readback

We preserve historical H08/H09 roughness-grid results and add amplitude-error background solves at 3, 1.5 and 1 m nominal scales. Fine references and backgrounds are actual native computations, not interpolated coarse solutions. The new amplitude comparison holds target coordinates, area/time weights, observation schedules and coarse-source observation values fixed; covariance is also held at the coarse planning ensemble. Each grid supplies its own reference and background values at these fixed coordinates, with line-of-sight restrictions on interpolation. This is a defined reference-grid sensitivity experiment, not proof of convergence of every forcing and camera condition.

A standalone verifier imports no production analysis modules. It reopens actual prediction/reference arrays, reconstructs supports, recomputes EPE and squared gains, checks rank and anchor recovery, and evaluates the actual raster-image control. A separately extracted evidence package is verified in a fresh process. Hash checks establish file consistency, not scientific validity. Layouts, processes and geographical backgrounds are the independent units; the many design variants are not treated as independent floods, and no pixel-based significance claims are made.

## 4. Results

### 4.1 Source-supported physical velocity information

The complete prescribed BFH full-period, unit-conversion and zero-anchor comparisons yield 9.257–57.622% EPE improvement for topology updates across the conditional tail treatments, causal/offline modes and local sites. Figure3 shows these designs individually. The range does not mean every phase, time anchor or conversion improves equally. Historical source h/Q checks remain distinct from these velocity results. Liège results retain all tasks and conversion sensitivities, with CO development and CE coordinate uncertainty explicitly identified.

These experiments demonstrate that source-supported velocity information can help reconstruct unobserved visual-velocity targets. They do not establish dense independent instrumental velocity accuracy. In particular, agreement with a published LSPIV mean is visual consistency under a steady experimental condition. BFH timing is stronger for local transients but still has finite 2 s support and conditional forcing tails. The physical experiment contribution is consequently useful and bounded rather than a universal physical validation certificate.

### 4.2 Information loss and prediction transfer

The final decomposition covers 8,638 actual design/support rows, including 100 ordered visual replacement and interaction rows. These counts describe repeated support evaluations, not independent experiments. The directly computed squared-loss reduction agrees with the inner-product decomposition to numerical precision. This consistency is necessary for explanation but contributes no independent proof of the mechanism.

O0 controls show that even accurate observed velocities need not generate a large or well-directed full-state correction. In CEUS_H06, the frozen conservative O0/common update has q about 0.0115 and alignment about 0.104, yielding roughly 0.090% EPE improvement. A more aggressive development update increases q while retaining weak alignment and produces a negative gain. Thus near-zero benefit can reflect both measurement limitations and the way an estimator transports information; reducing regularization is not automatically a remedy. Sequential O0–O5 differences and crossed error replacements remain interaction-sensitive.

The original predictive failure persists. V2's rank correlation is 0.854286 on historical new numerical processes, compared with V1's 0.885283; the six real-layout V2 correlation is 0.283169. Real-layout negative-case specificity remains zero. Approximately 72.22% of accepted design point estimates are nonpositive. This is not an operational probability of harmful field use: layouts, conversions and strategies are dependent, and visual reference uncertainty is not known. Covariance transfer, shared errors and physical representativeness remain plausible joint explanations; the experiment does not uniquely identify their separate causal contributions. Figure5 and supplementary common-engine controls preserve this failure.

### 4.3 Shared ambiguity and noisy independent information

Same-source repetitions leave two null modes in the final two-component model. One scalar anchor or two parallel directional anchors leave one remaining null mode. An independent velocity vector, independent additive-bias vector or two nonparallel directional anchors remove both. The result follows from actual constraint projections and singular values, rather than from a regularized inverse alone. A zero-mean constraint also produces a full-rank mathematical system but can select a physically biased solution.

Noise changes the practical conclusion. At four repetitions, the controlled mean state RMSE for an independent velocity-vector anchor rises from approximately 0.0034 m/s at anchor SD 0.001 m/s to 0.0777 m/s at SD 0.1 m/s. The unanchored minimum-norm control has mean RMSE about 0.0067 m/s for the imposed truth. Some noisier full-rank systems therefore recover the actual state worse than that particular ambiguous minimum-norm solution. This does not validate the unanchored estimate; it distinguishes accidental closeness for one imposed state from independently identifiable recovery. Figure5 reports the complete noise distribution rather than selecting only favourable anchors.

### 4.4 Process-dependent mobile–static trade-offs

Historical H06–H09 matched-budget effects change with background-error family. The same process can change its fixed/mobile ranking across amplitude, delay and roughness backgrounds. Both methods and all prescribed revisits, qualities and budget definitions are retained. The contrasts demonstrate that resource matching alone is insufficient to specify strategy value. They do not establish that any particular path, revisit time or background class is globally optimal.

The independent controlled street geometry preserves a clear process contrast. For ideal observations with V2, mobile-minus-fixed EPE gain is 4.980 percentage points for J01 amplitude error and 8.643 points for J01 roughness error. The corresponding J02 effects are -3.267 and -4.146 points. V1 and the empirical-error controls preserve the broad J01/J02 contrast. These two histories supply independent controlled evidence against universal mobile superiority; they do not provide enough independent geographical units to estimate a general city-level law.

### 4.5 Freshness, spatial barriers and reference sensitivity

In the age-only moving-observation control at target 120 s, H08 V2 EPE gain rises from about 31.81% with current support to 40.94% with 24 s-old support. H09 falls from 32.26% to 19.25%. V1 shows the same direction of change, so the pattern does not depend solely on V2's shared-error correction. Locations, count and ideal quality are fixed, excluding simple coverage or quantity explanations.

The stronger interpretation that old H08 observations have better direction is not supported: its historical/current residual cosine decreases from approximately 1.000 to 0.929, and update alignment decreases slightly. Its update norm ratio nevertheless increases from approximately 0.359 to 0.481, producing a more effective finite correction in this case. H09 loses much more historical/current residual agreement and update amplitude. The evidence supports a joint amplitude–direction account of temporal transfer, not freshness or directional agreement alone.

Hydraulic-path and barrier comparisons across real layouts are heterogeneous. Some blocked supports can benefit from topology, while Euclidean or simpler reliability updates can lead elsewhere. The physical-path distance ratios, sampled reachable area and local inscribed diameter are explicitly defined; they are not surveyed road widths or vehicle-route accessibility. Therefore connectivity conditions the transport of information but is not a demonstrated universal improvement guarantee.

In the new amplitude-grid sensitivity, H08 retains mobile superiority and H09 retains fixed superiority at all three native scales for V1 and V2. Absolute gains and advantage sizes change substantially, so stability of a sign does not imply converged hydraulic accuracy. The minimal actual image control yields 0.431877 m/s uncompensated EPE and 0.060905 m/s with known camera translation on 157 common vectors. This demonstrates the importance of camera-motion separation in the controlled raster setting, not end-to-end field pose recovery. External MARV accuracy remains uncomputed for the access and pairing reasons in Section2.3.

## 5. Discussion

### 5.1 Observation value is relational

The operationally useful interpretation is that a measurement has value relative to a background, a target support and an update mechanism. Coverage and count describe where samples exist; freshness describes a temporal difference. None specifies whether the resulting update corrects the error that is present. Controlled age interventions and background-factor contrasts provide evidence beyond the squared-loss identity because they change observation conditions while keeping key resource factors fixed. The new process contrast and native-grid sensitivity provide bounded replication. These findings support relational observation value, while the small set of geometries and imposed errors prevents a universal predictive law.

Complementarity includes amplitude as well as direction. H08 is an explicit guard against an attractive but unsupported narrative: older observations do not help because their directions become more accurate. In that case, larger transferred corrections offset a small loss of directional agreement. Conversely, excessive amplitude can turn a partly aligned update into a loss. This distinction matters for urban sensing plans, where adding vectors, changing revisit schedules or weakening conservatism may alter update strength without improving its relationship to the current error.

### 5.2 Urban structure conditions information transfer

Built obstacles restrict hydraulic and statistical relationships. A camera's geometric field of view and the flow-connected support relevant to a target are different quantities. Barrier-aware covariances and path distances are therefore meaningful computational tools (Bakka et al., 2019). However, a plausible spatial model can still have a wrong covariance amplitude or temporal transfer assumption. Our heterogeneous real-layout results argue for reporting conditional local effects rather than assuming topology superiority. The central CEUS increment is the connection of urban spatial constraints with background-error-dependent sensing trade-offs under matched resources, not a new shortest-path or kriging theory.

The independent geometry contains controlled buildings and slope, not a newly calibrated real city. Its process reversal provides a replication of conditional strategy value but cannot isolate a general causal effect of city morphology. Additional geographical units would be needed for that broader claim. We stop at this limitation rather than generate increasingly favourable layouts. Static and mobile paths are simplified sensing schedules; street accessibility, safety, travel-time constraints and physical camera occlusions are not fully operationalized.

### 5.3 Independent information and measurement design

Rank-deficient shared-error systems explain why acquiring more frames with the same systematic error can improve random precision without resolving an unknown common offset. Useful independent information must constrain the unresolved mode. A single scalar anchor cannot identify both components of a two-dimensional bias. Likewise, declaring mean bias zero may stabilize a calculation but does not demonstrate a physically correct solution. These are established identifiability principles made concrete in the visual-hydraulic observation design.

The noisy-anchor controls show why instrumentation should be selected for both independence and precision. Structurally informative but noisy constraints may transmit their errors to a coherent state mode. Real instrument supports, alignment and surface/depth conversion must therefore be characterized before claiming a useful anchor. MARV supplies relevant independent field methodology, but our unsuccessful image acquisition and non-instantaneous measurement dates prevent a local replication. Numerical capacity is not promoted to field certification.

### 5.4 Limits and reproducibility

Several limitations jointly bound inference. Real laboratory velocity references are visual means or 2 s local statistics; they are not dense instantaneous instrument fields. Surface-to-depth mappings are sensitivity assumptions. CE coordinates remain unresolved. BFH forcing tails are conditional. Rendered particles and known static maps simplify field observation conditions. Velocity-only corrections do not enforce hydraulic mass and momentum consistency. V1/V2 score transfer fails in the real-layout assessment, and post-reference diagnostic alignment cannot be used to claim reliable operational selection.

All historical failures remain preserved. The final package separates historical array recomputation, newly executed PDE/anchor/raster experiments and hash-only consistency checks. Access failures have actual URLs, response statuses and content-type evidence; missing values remain missing. The isolated verifier checks the arrays directly instead of trusting producer PASS fields. Formal public data deposition, author responsibility and current journal-specific submission details still require author confirmation; no DOI or public release is invented. These limits are scientific findings and publication risks, not reasons to initiate another unbounded model-optimization cycle.

## 6. Conclusions

High-quality local velocity information can improve source-supported urban flow reconstruction, but expanded visual coverage is insufficient to ensure useful state updates. Across the tested designs, benefit depends on how measurement support and update direction and amplitude match the current background error. Older observations can help or hinder under identical spatial resources, and fixed/mobile rankings depend on process and background structure. Independent constraints remove particular shared-error ambiguities, while finite noise can still make state recovery unstable. Native-grid and controlled independent-geometry results support bounded mechanism claims. Reliable real-domain value prediction and external mobile-platform accuracy remain unestablished. The appropriate outcome is a limited mechanism manuscript, with a clear distinction between physical experiments, controlled numerical evidence and unverified operational applications.

## Data, code and declarations

The local research evidence package contains derived arrays, protocols, provenance and a standalone numeric verifier. Primary sources retain their original citations and redistribution terms. Code is prepared on the ceus-final branch of the project repository; final commit and package hash are recorded separately after verification. Public archive DOI: not assigned. Funding, competing interests, author contributions and author-approved AI disclosure must be completed before submission. The data-availability, code-availability and AI-assistance drafts are supplied as separate files.

## Figure captions

See figures/captions.md for Figures1–7, source-table links and evidence limitations.

## References
Hou, Yuan-Qiao and Chen, Xiao-Jian and Huang, Zhou and Peng, Xia and Liu, Yu (2025). Advancing population-targeted urban sensing: A comparative study on mobile and static sensing paradigms. *Computers, Environment and Urban Systems*. https://doi.org/10.1016/j.compenvurbsys.2025.102288

Dasgupta, Antara and Hostache, Renaud and Ramsankaran, RAAJ and Schumann, Guy J.‐P. and Grimaldi, Stefania and Pauwels, Valentijn R. N. and Walker, Jeffrey P. (2021). On the Impacts of Observation Location, Timing, and Frequency on Flood Extent Assimilation Performance. *Water Resources Research*. https://doi.org/10.1029/2020wr028238

Dee, D. P. (2005). Bias and data assimilation. *Quarterly Journal of the Royal Meteorological Society*. https://doi.org/10.1256/qj.05.137

Bakka, Haakon and Vanhatalo, Jarno and Illian, Janine B. and Simpson, Daniel and Rue, Håvard (2019). Non-stationary Gaussian models with physical barriers. *Spatial Statistics*. https://doi.org/10.1016/j.spasta.2019.01.002

Bodart, G. and Le Coz, J. and Jodeau, M. and Hauet, A. (2022). Synthetic River Flow Videos for Evaluating Image‐Based Velocimetry Methods. *Water Resources Research*. https://doi.org/10.1029/2022wr032251

Li, Xuefang and Erpicum, Sébastien and Mignot, Emmanuel and Archambeau, Pierre and Pirotton, Michel and Dewals, Benjamin (2022). Laboratory modelling of urban flooding. *Scientific Data*. https://doi.org/10.1038/s41597-022-01282-w

Mejía‐Morales, Miguel Angel and Mignot, Emmanuel and Paquier, André and Proust, Sébastien (2023). Laboratory Investigation Into the Effect of the Storage Capacity of a City Block on Unsteady Urban Flood Flows. *Water Resources Research*. https://doi.org/10.1029/2022wr032984

Waller, Joanne A. and García-Pintado, Javier and Mason, David C. and Dance, Sarah L. and Nichols, Nancy K. (2018). Technical note: Assessment of observation quality  for data assimilation in flood models. *Hydrology and Earth System Sciences*. https://doi.org/10.5194/hess-22-3983-2018

Legleiter, Carl J. and Kinzel, Paul J. and Laker, Mark and Conaway, Jeffrey S. (2023). Moving Aircraft River Velocimetry (MARV): Framework and Proof‐of‐Concept on the Tanana River. *Water Resources Research*. https://doi.org/10.1029/2022wr033822

Legleiter, Carl J. and Kinzel, Paul J. and Laker, Mark and Conaway, Jeffrey S. (2026). Refinement of a Framework for Moving Aircraft River Velocimetry (MARV) and Application to Particle Tracking Along Alaskan Rivers. *Water Resources Research*. https://doi.org/10.1029/2025wr043181

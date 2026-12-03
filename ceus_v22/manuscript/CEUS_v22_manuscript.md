# When is mobile visual sensing informative for urban flood flow reconstruction? A geospatial framework for observation value and information loss

Evidence-based research draft for Computers, Environment and Urban Systems. The tested framework supports bounded mechanisms; reliable predictive observation acceptance is not established. Author details and final archival licensing remain to be completed by the research authors.

## Abstract

Mobile visual sensing offers geographically selective information about urban flood flows, but observation coverage does not determine reconstruction value. We investigate this gap through complete source-supported laboratory comparisons, controlled measurement-bias experiments, truth-free value prediction and crossed sensing strategies. Eight laboratory layouts and three unsteady storage configurations provide visual velocity references, with instrument depth/discharge checks treated separately. We retain uncertain coordinate extents, source averaging support, missing forcing tails and surface/depth conversion as explicit sensitivity conditions. A low-rank ensemble framework predicts weighted mean-square error reduction without held-out velocities or reference wetness. In two new numerical histories, its V2 scorer achieves rank correlation 0.854, compared with 0.885 for a standard reliability scorer. However, source visual-reference transfer remains weak: excluding development and unresolved-coordinate layouts gives correlation 0.283, and reliable identification of detrimental updates is not established. Crossed background-error experiments and same-location observation-age interventions show why fixed/mobile rankings cannot be attributed to hydrograph shape alone. Three paired meshes preserve one controlled strategy ordering while changing absolute errors. The evidence supports a geospatial diagnostic framework, but not a calibrated deployment policy or operational mobile flood-velocity accuracy.

Keywords: urban flood sensing; observation value; asynchronous support; hydraulic connectivity; shared measurement bias; independent validation.

## 1. Introduction

The practical question in urban flood monitoring is not simply how many velocity vectors a camera produces. Information must constrain the locations and times relevant to an inference task. Fixed cameras repeatedly observe limited corridors, whereas mobile cameras can extend coverage while revisiting each location less often. Buildings alter hydraulic connectivity, and camera motion or uncertain water geometry can introduce video-wide biases. More observations can therefore increase coverage without reducing uncertainty or error.

Several component ideas are established. Gaussian-process sensor placement provides mature information-value theory (Krause, Singh and Guestrin,2008). Flood assimilation must account for observation and representation errors (Waller et al.,2018; DOI10.5194/hess-22-3983-2018). Observation location, timing and frequency affect flood-extent assimilation (Dasgupta et al.,2021; DOI10.1029/2020WR028238), and physical barriers should alter spatial dependencies (Bakka et al.,2019; DOI10.1016/j.spasta.2019.01.002). State-dependent sampling can also distort inference (Diggle et al.,2010; DOI10.1111/j.1467-9876.2009.00701.x). None of these principles alone establishes the value of an uncertain asynchronous urban velocity observation.

Hou et al.(2025; DOI10.1016/j.compenvurbsys.2025.102288) compare population coverage by mobile and static urban sensing. Franchi et al.(2026; DOI10.1038/s41467-026-75938-1) study flood detection from dashboard imagery. Coverage and flood detection differ from quantitative water-surface velocity inference. This distinction motivates linking physical support, measurement error and state reconstruction, rather than rebranding existing sensing or Gaussian-process theory as new.

Earlier experiments established conditional information value but nearly zero actual-image fusion gains. The present work is a final focused strengthening rather than another dataset version. It asks whether experimental conclusions survive complete support, whether a truth-free value model transfers to independent cases, and which spatial/temporal mechanisms change fixed/mobile advantages. Failure to validate predictive use is retained as a result.

## 2. Data and experimental evidence

### 2.1 Laboratory urban layouts

Li et al.(2022; DOI10.1038/s41597-022-01282-w; dataset10.5281/zenodo.5254164) provide eight urban layouts with mean visual velocities and depth/discharge observations. We use the actual HDF5 arrays and source processing documentation. Paper-coordinate axes are distinguished from the swapped Fudaa coordinates. The source CE array has260×188 entries; its documented1cm spacing and0.2m origin conflict with the stated terminal x coordinate. The array contains no coordinate vectors resolving that conflict. We therefore retain CE diagnostics and report both inclusion and exclusion, without choosing an axis or origin by minimum velocity error.

Source visual fields are means from separate views and are not synchronous instantaneous2D truth. Source zeros have ambiguous missing-value semantics and are excluded from the velocity reference. Local source rapports confirm20pixel interrogation support corresponding to0.02m. The existing0.04m observation/target separation protects the verified supports, but is not proof that every uninspected historical view has independent geometric certification.

All eight reconstruction methods, six holdout designs and four surface-conversion scenarios are retained. CO is a fusion development layout; other layouts have earlier hydraulic exposure. Excluding CO leaves seven fusion holdouts, and additionally excluding CE gives six less coordinate-ambiguous cases. Neither group is described as a completely new hydraulic blind dataset.

### 2.2 Unsteady laboratory speed support

The BFHGO3 source (Mejía-Morales et al.,2023; DOI10.1029/2022WR032984; dataset10.57745/BFHGO3) provides local PRS/PLS PIV speeds for HLSS conditions. Three actual storage configurations are used. Other hydrographs without corresponding velocity measurements remain depth/discharge evidence, not invented speed sequences.

The source speed uses2s/50image averaging. Rows spaced0.04s are strongly overlapping, so evaluation uses every50th actual valid row as a prespecified2s target. Source/retained first and last times are explicitly tabulated; these are not independent instantaneous25Hz measurements. Unknown time anchoring is tested at−1,0,+1s. Causal availability is conservatively source time+2s.

Recorded inflow terminates before some velocity references. Source descriptions indicate no base flow, while low-discharge tails are below instrument support. We simulate from the explicit thin initial layer through the complete speed period under zero-after-record and held-endpoint continuations. Both are hypotheses, not measured forcing. All retained velocity targets are inside model support, and no reference velocity is zero-filled or interpolated across missing observations. Full, rising, peak and recession scores are reported per location. Independent measured depths and outlet flows are also compared with the background on their valid supports; velocity reconstruction is not claimed to improve them.

### 2.3 Surface representation and geographic numerical controls

Surface and depth-average quantities differ in urban flows (Li et al.,2024; DOI10.1029/2023WR035149). We preserve unit mapping, an external straight-profile median1.1057347 and empirical percentile alternatives from dataset10.57745/IEQVN6. These are conditional assumptions, not universal conversions calibrated on target velocities. Percentages normalized by a characteristic velocity are not interpreted as percentages of every local speed.

H06–H09 are exposed geographically constrained numerical histories. Their backgrounds are crossed by amplitude, lag and roughness errors instead of binding each history to one error type. H10 long recession and H11 double pulse are generated after an initial method freeze; H11 includes a predetermined artificial obstacle in the same geographic model. It is a controlled geometry intervention, not a second real city or a reconstruction of a historical flood event. Two environment/grid bookkeeping amendments are documented without changing the learned value parameters or using independent losses for tuning.

Three actual meshes, approximately1,033,3,847 and8,701cells, are used for paired H08/H09 experiments. Common geographic positions, coarse planning support, area/time weights and observation schedules are fixed across meshes. Model interpolation rejects links through solid polygons. Mesh sensitivity is not treated as calibrated real-world uncertainty.

## 3. Methodology

### 3.1 Spatiotemporal observation support

The observation operator integrates a piecewise-linear model trajectory over the actual measurement interval, splitting at every model output. Input locations, timestamps, acquired image quality and static/background geometry are observable inputs. True wetness, held-out velocities and realized observation errors are excluded from the prediction interface. Known numerical state fields are used to generate controlled observations outside that interface, then retained only for evaluation.

City targets are selected static geographic model locations, weighted by native coarse-cell area and endpoint-corrected time quadrature. Planning wetness comes from the background. A dry numerical cell has a model velocity convention of zero; that is not an observed zero water velocity. The primary support is fixed by the background, and limitations of this conditional state loss are explicit. Steady laboratory computations use a logical constant-support coordinate, not invented1s physical measurements.

### 3.2 Observation uncertainty and shared error

H04 development residuals provide component biases, correlation-stratified working variances and video-shared variability. They are not certified field error distributions. External source visual measurements use a declared working uncertainty inherited from development, with unresolved absolute reference accuracy. Background ensembles use actual parameter simulations; low-rank anomalies are supplemented by a shrinkage spatial covariance.

The model y=H(b+delta)+Z beta+epsilon can confound a spatially coherent state increment with a shared measurement bias. Four controlled cases isolate measurement bias, state error, both, and nonuniform multi-clip signals. State templates and imposed nuisance terms are known controls, not newly measured instrument truth. We inspect design rank and posterior state/nuisance correlation and compare no-shared, free-shared, historical-prior and joint-clip estimates. An empirical historical prior is not relabelled as a new independent geometric calibration.

### 3.3 Hydraulic residual propagation

Solid-aware graph edges remain inside the experimental fluid polygon. A normalized resolvent of I+ell²L gives a positive-definite working covariance. Separate comparisons use Euclidean propagation, direct-line barrier constraints, hydraulic paths and joint reliability/topology. Geometry-only strata use nearest hydraulic/Euclidean distance ratios fixed before evaluation, with cut points1.25 and1.75 and an unreachable class.

Physical descriptors include hydraulic reachable reference-grid area, effective observation distance, component coverage, covariance effective rank and local fluid-inscribed diameter. They do not represent vehicle accessibility, road intersection density or surveyed city-wide building coverage. A local advantage is tested in those predefined strata rather than selected after inspecting where a method wins.

### 3.4 Predictive observation value

V0 represents coverage value; V1 is a standard diagonal-reliability comparator; V2 adds hydraulic covariance, interval support, shared errors and a second-moment risk sensitivity. In an unbiased independent linear setting, expected target error reduction is the weighted trace difference between prior and posterior covariance. This classical nonnegative quantity is not a new theory and cannot alone explain detrimental actual updates.

For a fixed update K, analysis error is (I−KH)e_b+K e_o. Nonzero means and cross-moments contribute to the full second moment. We use a declared working correlation sensitivity rho in−0.5,0,+0.5 and historical shared-bias uncertainty, reporting conservative value bounds rather than a calibrated probability interval. Low-rank background/observation cross-covariances avoid dense whole-field covariance matrices. An exact trace identity accelerates computation and is checked against the full matrix expression.

Predicted and realized values share the weighted component-MSE loss in m²/s². EPE and relative EPE gain are separate quantities. A positive lower predicted value permits updating; otherwise the action is background retention. This is conditional post-acquisition evaluation before assimilation. It does not predict unknown future image quality or certify an advance vehicle route. The main event reconstruction is offline; causal BFH and age-only experiments are labelled separately.

### 3.5 Selection and matched budgets

Fixed, moving and multipath candidates are compared on common targets. A retained-vector experiment matches the minimum feasible count across strategies, with120 as the requested budget. A separate120-attempt experiment allows visibility, background wetness and quality rejection to reduce the usable count. Potential repeated measurements have distinct time supports and are not counted as independent geometric area.

Each candidate's expected value is computed without target truth; realized losses are then used only to evaluate ranking, calibration, false acceptance/rejection and regret. The oracle includes background retention but is never an inference input. Different scorers also use different update structures, so end-to-end selection results are complemented by a fixed-V1-engine scorer-transfer ablation. This distinction avoids attributing a better update engine to a better value predictor.

### 3.6 Mechanism and independent checks

Background amplitude, delay and roughness are crossed within each exposed history. A separate age-only counterfactual fixes locations, quantity and ideal quality while moving measurement support0,8,24s before target times80,120,160s. Observations are available before each target and future measurements are excluded. The age-only spatial intervention is not asserted to be a physically feasible vehicle trajectory.

H10/H11 provide new process-level checks after the initial freeze. H08/H09 are separately re-evaluated across three meshes with identical targets and schedules. Numerical mass balance, recorded minimum depths and high speeds are retained. A potential extra public Phi75 holdout is not used because its storage geometry was not independently established; another configuration is not substituted for it.

Actual rendered-image frontends compare NCC, Farneback and two-pass deformation PIV on the same frames and estimated camera poses. Known2px/1px translation verifies axis conventions. Representative H06/H07 phases follow the known forcing schedule, while identical early controls are retained as controls rather than independent dynamic evidence. A fixed Bodart particle crop adds an external synthetic comparison under forward/next/centre reference-time hypotheses. No method is trained, no new annotation is produced and no unrun RAFT result is asserted.

## 4. Results

### 4.1 Experimental evidence of velocity information value

Complete tables retain all layout/task/conversion combinations rather than the best case. Source CE ambiguity does not disappear under velocity fitting; inclusion/exclusion changes the appropriate scope. Source rapports provide a direct physical window check for available views. Full-support BFH unit-mapping, centre-anchor comparisons range from9.26% to57.62% improvement over background across locations, modes and continuation hypotheses. These are full-period local visual-reference results, not universal improvements in every stage or a dense instantaneous validation.

The continuation alternatives change results, especially in the recession. They demonstrate that measured forcing support must be distinguished from an assumed tail even when all speed targets can be modeled. Conversion and time-anchor sensitivities remain material. Independent depth/discharge checks describe background quality but do not establish that velocity corrections improve conservation, depth or flow rate.

### 4.2 Information loss and shared-signal confusion

Single-clip state/bias designs have rank60 for61parameters. Repeating four clips gives rank63 for64parameters, preserving a global offset ambiguity. More vectors therefore do not guarantee more independently identifiable state information. Shared models can suppress imposed measurement bias, while a no-shared model can better retain some imposed state increments. Neither observation count nor a prior-driven posterior estimate proves that the two causes were identified by data.

Different image frontends change common-support errors, but estimated-pose errors in representative dynamic clips remain of order1–4m/s in some cases. This result cannot be explained solely by the choice of NCC. On the fixed external Bodart crop and forward reference hypothesis, common58-point NCC/PIV/Farneback EPE is approximately0.06424/0.06593/0.71635m/s. The other time hypotheses are preserved. The crop is not a reproduction of whole-video published accuracy, and its dense finite Farneback output is not evidence of accuracy.

### 4.3 Predicting useful and detrimental observations

The no-truth computational pathway is executable and auditable. In the new numerical histories V2 rank correlation is0.854286, but standard V1 reaches0.885283. Ranking exists within this numerical setting without establishing a distinctive V2 advantage or magnitude calibration.

The new-history raw sign accuracy is98.611%, while an always-use action already reaches99.537% because positive realized values dominate. Balanced accuracy is0.495349; negative-case specificity is0.000. Thus a seemingly strong accuracy is mostly a class-prevalence result. The model does not demonstrate safe identification of detrimental observations.

Transfer to six real-reference fusion-held-out layouts, after excluding CO and CE, gives rank correlation0.283169. Its balanced sign accuracy is0.500, and72.22% of accepted design point estimates are nonpositive. This frequency is not a probability of physical harm: conversion scenarios are dependent and source measurement uncertainty is unknown. It is evidence that the proposed expected-value model is not sufficiently calibrated to substantiate a reliable cross-domain acceptance claim.

Selection regret and fixed-engine transfer tables preserve the distinction between a scorer and a fusion engine. Oracle utility is an evaluation bound over tested candidates, not a deployment decision rule or certified theoretical optimum. V2's end-to-end utility cannot be assigned solely to better observation-value prediction when its update structure differs from V1.

### 4.4 Urban topology and fixed/mobile trade-offs

Within-history crossing shows that changing background-error type changes the moving-minus-fixed sign. Original history-level reversals are consequently confounded if each history retains only its original background. Hydraulic geometry, placement, background wet support and error structure jointly determine which residuals can be corrected.

Predefined geometry strata also produce heterogeneous propagation results. The analysis does not support the universal rule that a larger hydraulic/Euclidean distance ratio always makes the topology method superior. The relevant descriptors describe fluid connectivity and sampled information gaps; they do not imply a validated city traffic or safe-access network.

The age-only counterfactual removes changing point locations and count. Its phase-dependent curves show how measuring the same support earlier alters inference, while the background, geometry and quality model remain fixed. These causal interventions are narrower than the offline main reconstruction. A relationship between age diagnostics and offline gain is not presented as proof that the main method is a causal flood forecast.

Age is not uniformly detrimental in these controls. At target120s the selected H08 moving-support V2 gain rises from about31.81% to40.94% across0–24s age, whereas H09 falls from32.26% to19.25%. V1 has the same qualitative contrast, so shared-bias correction alone does not explain it. A separately stored post-evaluation identity expresses realized MSE reduction as the alignment cross-term with the required current correction minus update energy. It links these outcomes to time-varying background residuals without turning a reference-derived diagnostic into an operational feature or claiming a universal flood-dynamics law.

### 4.5 Independent validation and numerical robustness

H10/H11 introduce distinct boundary evolution, with a controlled obstacle modification in H11. They do not establish cross-real-city generalization. Their predicted-value scores and realized targets are retained regardless of sign, with model parameter hashes frozen before generation. Environment preprocessing and fixed-grid support amendments are recorded rather than hidden.

In the selected roughness-error,24s-revisit ideal-control experiment, V2's moving strategy is better than fixed at all three tested meshes for both H08 and H09. Absolute EPE nevertheless changes substantially. Ranking stability in this narrow condition is more defensible than absolute mesh-independent velocity precision, but does not extend automatically to every error type, revisit or actual image observation.

Separate readback code recalculates actual array losses, ranks, source scalar supports, common masks and design ranks. Algebra and truth-column interventions check the value implementation separately. This is reproducible computational evidence, not independent implementation of the entire forecaster or a physical measurement certificate. All files in the frozen historical protection manifest are rehashed without changes.

## 5. Discussion and conclusions

The experiments close several evidential gaps while leaving the central predictive-use claim unsupported. Complete source support makes the laboratory conclusions easier to interpret, but cannot create missing forcing observations or uniquely resolve absent coordinate metadata. A declared bracket or excluded ambiguous layout is scientifically preferable to a favourable fitted interpretation.

Identifiability is a second limitation. A common state offset and a common measurement bias can be observationally equivalent. Historical priors choose an allocation between them; they do not necessarily reveal which is physically correct. More images or vectors will not resolve that ambiguity without complementary constraints. An independently auditable bias anchor and representative background/observation second moments are more relevant than additional uncontrolled parameter combinations.

The value framework illustrates a third limitation: truth-free calculation is necessary but insufficient for useful prediction. Classical positive expected covariance reduction assumes an adequate error model. Risk sensitivity can broaden that model, yet a high numerical ranking or raw classification accuracy does not demonstrate calibration or safe rejection. The observed transfer failure prevents a reliable deployment claim, even though selected end-to-end numerical reconstructions improve substantially.

Spatial and temporal mechanisms remain informative within their scope. Fixed/mobile comparisons require the same budget and target, and should separate hydrograph evolution from background-error type. Controlled same-support age interventions and solid-aware geometry tests offer that separation without claiming real vehicle behavior. A stable paired-grid ranking in one condition is also a useful bounded result rather than an assertion of universally accurate flood velocities.

This final focused round therefore supports an auditable diagnostic/mechanism study, not an automatically submission-ready predictive method. Further algorithm tuning on exposed cases would not supply the missing physical information. If reliable deployed observation use is retained as the scientific claim, corresponding bias and uncertainty calibration evidence is required. Otherwise the manuscript must explicitly limit itself to conditional observation value and information-loss mechanisms, with its CEUS novelty assessed on that narrower contribution.

## Data, code and disclosure

This is a research-evidence bundle, not a new dataset version. Published sources retain their DOI versions and licenses. Source visual velocities are B references; geographic hydraulic and rendered controls are C references. Independent depth/discharge observations do not become dense instantaneous velocity truth. Actual predictions, observation support and evaluation targets are included for isolated numerical readback. Full raw regeneration requires registered source inputs and the existing software environments. No data DOI or owner-approved blanket release license is fabricated.

AI assistance was used for code and manuscript preparation. The experiments were executed and their stored arrays checked separately; responsibility for scientific interpretation, authorship, source rights and final submission remains with the research authors. No new human trajectory annotation or unperformed field experiment is claimed. References are provided in references.bib; figure captions and source tables accompany all seven figures.

# When is mobile visual sensing informative for urban flood reconstruction? Evidence from observation uncertainty, spatial coverage and asynchronous sampling

Research manuscript for Computers, Environment and Urban Systems. Computational evidence is complete within the stated local scope; author, affiliation, final licensing and archive details require author completion. No real mobile flood-event accuracy or universal method superiority is claimed.

## Abstract

Mobile imagery could extend urban flood monitoring beyond fixed sensors, yet additional observations do not necessarily improve a hydraulic estimate. We connect three experiments: spatial and temporal holdout of published laboratory visual velocities, staged reconstruction of actual rendered mobile-image measurements, and matched-budget observation designs in geographically constrained unsteady simulations. Eight urban laboratory layouts and three storage configurations provide physical-experiment contexts, with visual rather than dense instrument velocity references. Under unit surface/depth mapping, barrier-aware residual fusion improves spatial-block estimates in seven fusion-held-out layouts by 5.0–23.3%, but its mean gain (12.0%) does not exceed ordinary reliability-weighted updating (12.5%). Actual image substitutions reveal coupled matching, pose and surface-projection errors; conservative observation weighting and video-level latent biases explain weak state increments. Two new hydraulic histories, generated after method freeze, reverse the ranking of fixed and mobile ideal observations at equal120-vector budgets. Development-only error-model revision yields actual image gains of 0.058% and 0.010%, whose small magnitudes are not established as mesh-independent physical improvements. These results support a conditional observation-value framework: measurement reliability, spatial support, background error and revisit timing must be considered jointly. They do not establish operational mobile flood accuracy or a universal gain threshold.

Keywords: urban flooding; mobile visual sensing; observation value; spatial support; correlated error; asynchronous reconstruction.

## 1. Introduction

Flood monitoring is spatially selective. Fixed cameras repeatedly observe the same corridor, while a moving camera can sample additional streets but returns to each location less frequently. Buildings divide short Euclidean distances into longer hydraulic paths, and rapidly changing flood waves can make two nearby observations temporally incompatible. Consequently, the number of extracted velocity vectors is an incomplete measure of useful information. A mobile observation can be accurate yet unrepresentative, geographically novel yet too old, or apparently dense but dominated by camera-motion error.

Published laboratory datasets provide a way to investigate these distinctions without presenting a numerical simulation as a real event measurement. Li et al.(2022; DOI10.1038/s41597-022-01282-w) released mean surface velocities, depths and discharges for multiple urban layouts. Mejía-Morales et al.(2023; DOI10.1029/2022WR032984) investigated unsteady flows and block storage. These datasets support complementary spatial and temporal tests, but their velocity references remain image-based and have specific averaging supports. Surface velocities also differ from depth-average hydraulic states, particularly in complex configurations (Li et al.,2024; DOI10.1029/2023WR035149).

Observation uncertainty and representation are established concerns in flood assimilation (Waller et al.,2018; DOI10.5194/hess-22-3983-2018). Observation location and timing affect flood-extent assimilation (Dasgupta et al.,2021; DOI10.1029/2020WR028238), while barrier-aware spatial statistics avoid smoothing directly through solid regions (Bakka et al.,2019; DOI10.1016/j.spasta.2019.01.002). Preferential sampling can also distort inference when the sampling process depends on the state (Diggle et al.,2010; DOI10.1111/j.1467-9876.2009.00701.x). We do not claim these individual principles as new. The question addressed here is how they interact along an auditable urban visual observation chain.

We test three hypotheses without requiring positive gain. First, source experimental velocities can improve an unchanged hydraulic background at genuinely held-out supports. Second, the difference between ideal and image-derived observations can be traced to coupled measurement and update mechanisms. Third, urban geometry, quality and revisit jointly condition the value of mobile versus fixed sampling. A prior image-fusion pipeline produced slightly negative gains; those results motivate the analysis and remain preserved. An explicit distinction between exposed diagnostic cases and new frozen-test histories prevents retrospective tuning from being called blind validation.

## 2. Evidence and experimental design

### 2.1 Laboratory spatial references

We read all eight source Liège HDF5 layouts, source grid documentation and existing hydraulic arrays. The first and second HDF axes follow the paper x/y directions, checked against documented inlet directions rather than selected to minimize velocity error. Coordinates use a1cm source grid, with0.1m origins except the documented0.2m CE origin. The CE text extent conflicts with its260×188 array; the inconsistency is retained as a coordinate limitation. Source zero-valued placeholders are ambiguous and are excluded from the velocity reference. They are not interpreted as observed zero flow or as a verified water mask.

Source visual fields are steady averages of separate views. The model background uses50–60s mean statistics of the existing selected n=0.008 simulations. We do not stitch asynchronous viewpoints into a dense instantaneous field. Source flow-rate units and model discharge units are explicitly converted. Depth and discharge checks from the frozen background remain separate from velocity reconstruction; velocity corrections are not asserted to improve those quantities.

The source-reference grid is sampled every5cm inside the reconstructed static fluid domain. Background interpolation uses at most eight nearby model cells within0.18m, rejecting straight connections through solid geometry. A0.04m observation–target gap exceeds the approximate source2cm PIV support. Continuous blocks, streets, downstream areas, junctions, path-related targets and an auxiliary random split are saved separately. CO supplies fusion development; seven other layouts are fusion holdouts with prior hydraulic exposure. They are not new blind hydraulic datasets.

### 2.2 Unsteady local velocity references

The BFHGO3 audit identifies actual HLSS PRS/PLS scalar velocity tables. Other hydrographs without velocity observations are not promoted to velocity references. We rerun only the necessary Phi0, Phi50 and Phi100 HLSS hydraulic cases to retain local depth-average momentum-derived velocities. Published source velocity averages use2s/50images. The0.04s tabulation therefore contains heavily overlapping supports, not25 independent samples per second.

We select actual source rows at2s spacing and compare only inside finite model/source support. The main observation window is centred at each source timestamp; ±1s anchor sensitivity is reported because exact anchoring remains uncertain. Causal availability is conservatively t+2s. Entire90–130,150–190 and210–250s blocks are held out, with overlapping source windows excluded from input. Some late blocks are truncated by available model forcing: their retained counts and actual times are stored, never extrapolated as observations.

Phi0 supplies temporal development; Phi50 and Phi100 provide storage-configuration fusion checks. Both-location and PRS-only inputs are tested at2,10 and30s revisit. These references support local scalar-speed inference, not dense2D velocity accuracy. Causal residual estimation uses only observations whose availability precedes the target; offline estimates may use later observations. Neither procedure is a full state-advancing flood forecast.

### 2.3 Geographic numerical and image controls

Two previously exposed Rive-de-Gier histories supply existing images and numerical states for diagnosis. Material displacement is advected under the numerical flow, and the rendered surface velocity equals the model depth-average velocity by construction. These controls therefore contain no measured vertical velocity structure. The city geometry and simplified building representation are inherited from the frozen geographic model, not independently surveyed curb geometry or a calibrated historical event.

After freezing the method and response model, we generate a platform/recession history and an asymmetric two-pulse history. Their backgrounds contain different roughness or delayed/amplitude-biased forcing. Only four necessary clips are rendered, using two path instances per history, nine frames at4Hz. The image estimator uses actual decoded imagery and estimated poses. Its initial metric map and water segmentation are supplied, so the appropriate label is MAP_ASSISTED; it is not an unassisted real vehicle system.

## 3. Reconstruction and observation-value methods

### 3.1 Comparable variables and metrics

The main laboratory comparison is in surface-speed space, with a conditional mapping from model depth-average velocity. We report alpha=1, an external straight-profile median1.1057347, and its empirical5th/95th percentile alternatives. No held-out velocity calibrates alpha. Straight-profile evidence cannot establish the vertical structure of every intersection or recirculation. Published percentage differences must also retain their normalization; a percentage normalized by a characteristic0.2m/s is not a universal percentage of local velocity.

Vector error is EPE=mean(norm(prediction−reference)); component MAE/RMSE, directional error, coverage and bias are also retained. For scalar BFH speeds, EPE reduces to absolute error. Gain is G=1−EPE_analysis/EPE_background, accompanied by the absolute difference. Negative values are never clipped. Laboratory cells have equal reference-grid supports. City primary metrics weight selected wet centroids by native cell area at equal-cadence snapshots; a separate endpoint-corrected time-quadrature sensitivity prevents those snapshot weights from being confused with a continuous exact time integral.

### 3.2 Background-aware and spatial baselines

The spatial comparison includes unchanged background, IDW, local RBF, an exponential GP, background residual update, ordinary reliability-weighted update, the v2.0 spatial analogue and barrier-aware residual fusion. All receive the same observation values and target mask. The GP/interpolators estimate absolute velocity; background-aware methods propagate observation-minus-background residuals, so their difference tests the usefulness of the unchanged background as well as interpolation.

The barrier covariance is the diagonal-normalized inverse of I+ell²L, where L is the distance-weighted Laplacian of a nearest-neighbour graph whose edges remain in the fluid polygon. It is positive definite and does not require assuming that an arbitrary shortest-distance kernel is a valid covariance. It is a simple graph construction, not an exact implementation of the published SPDE Barrier model. Development on CO selects ell=0.2m and a working observation/background variance ratio0.1 from a finite candidate set. These are working statistical choices, not instrument precision.

For BFH, exponential time covariance and a two-location working corridor correlation support residual updates. A temporal length of30s is selected using Phi0 only. The corridor proxy is deliberately modest and not presented as calibrated hydraulic causality. Time-linear interpolation and a GP without background residuals provide distinct baselines. All final arrays include actual predictions, reference targets, observation indices and test masks.

### 3.3 Image loss and update diagnostics

For each existing image pair, O0 uses generated material motion; O1 substitutes actual image displacement with reference pose/surface; O2 introduces estimated pose; O3 uses background water geometry; O4 compares interval support, point approximation and forced synchronization; O5 retains the map-assisted operational proxy. Additional crossed substitutions separate pose and geometry interactions. Counterfactual reference inputs are diagnostic only. They are never passed off as operational inputs. Coverage is reported both natively and on fixed common query sets before comparing errors.

The residual update solves a Gaussian working objective with background precision, a solid-aware space/time penalty and a video-shared latent bias. We retain innovation, working R/B, state increment, projected increment, shared latent magnitude, objective terms and normal-equation residuals. This local influence diagnostic is not a universal Kalman gain. Removing the shared term and regularization provides direct tests of overconservative updates. Revised error statistics are learned only from H04 and frozen before the new histories.

For scalar linear updating, M_analysis=(1−w)²M_background+w²M_observation+2w(1−w)C. We verify this identity numerically with actual residuals. It explains why error magnitude alone is insufficient when background and observation errors correlate, but it supplies no universal2D nonlinear threshold. Bias, component covariance, correlation bins, adjacent-image time dependence and neighbouring residual correlation are reported descriptively, without treating correlated samples as independent replicates.

### 3.4 Spatial value, coverage and response

Matched spatial budgets compare uniform, fixed-FOV, path and junction-priority designs. Hydraulic graph properties, a working solid-area-deficit proxy, geodesic-to-Euclidean separation and background heterogeneity characterize the layouts. The frozen feature named building_fraction is a fluid-area deficit relative to the BD outer road-network polygon, not a surveyed facility-wide building coverage ratio. Bounding-area, internal-hole and fixed-cross-section geometry audits are saved separately without changing the frozen test model. Graph statistics must not be called measured vehicle accessibility or intersection density. Some proxies, such as the fraction of high-degree sampled graph nodes, are nearly constant and cannot support separate causal morphology effects.

Pi_e compares observation and background RMSE at matching support. In controlled added-error tests on real source visual fields it excludes unknown native PIV error, and in all cases it is a reference-based diagnostic rather than an operational predictor. Pi_t is revisit divided by a background state-change timescale; steady layouts have no fabricated time ratio. Pi_c deduplicates explicit conditional measurement footprints. The real-layout denominator is static fluid area; the city denominator is a numerical cell/time-support proxy, not an independently measured optical visibility area.

City experiments hold120 effective vectors fixed across fixed, moving and multipath designs, with8/24/48s revisit and ideal, independent-noise or development-video-block errors. These capacity tests do not replace the actual-image chain. Background wetness and map geometry drive candidate selection; reference wetness is used only for scoring. High-speed blind spots use the background upper speed quartile and do not imply a validated pedestrian or vehicle hazard classification.

We fit a fixed-penalty, layout-balanced ridge response with explicit error×coverage interaction, leaving out one layout at a time. A separate city response is frozen on the two exposed histories and evaluated on the new histories. Parameter designs and pixels do not increase the number of independent physical layouts or events. With limited independent units, we report grouped errors and scenario responses without universal significance claims or a forced transition line.

## 4. Reproducibility and independence

Every comparison saves prediction arrays, reference arrays, masks and observations. Independent code reads these files, recomputes metrics and checks support separation. A future-reference perturbation changes all unavailable observations by100m/s and verifies that earlier causal estimates remain unchanged. Geometry checks verify that graph edges do not cross solid polygons, and covariance eigenvalues are positive. Frozen source/configuration hashes distinguish method changes from post-freeze diagnostic fixes.

The single post-freeze diagnostic correction takes O5 positions from the same operational array as its velocities; it changes neither the solver nor independent-test parameters. Both the original freeze hash and correction record remain available. All1,406 historical input files are rehashed; none changes. Independent numeric readback recomputes 2800 metrics with 0 discrepancies. This is a computational consistency result, not a physical-accuracy certificate. An extracted release is also read back without hidden local arrays.

## 5. Results

### 5.1 Experimental velocities contain recoverable information

On the unit-mapping spatial-block task, barrier-aware fusion improves all seven fusion-held-out layouts, with mean gain 11.995% and range 5.007–23.338%. Ordinary reliability updating achieves a mean 12.510%, so the revised topology method is not the average leader. Some layouts favour obstacle-aware propagation while others favour Euclidean residuals. Absolute interpolation baselines frequently fail to improve the existing background, showing why useful residual information differs from absolute interpolation quality.

Surface conversion matters. Using the external straight-profile median produces mean gain 11.462% but a minimum -0.466%. A unit-mapping positive result is therefore not evidence of uniformly calibrated physical velocity. The full alpha and holdout grid is published so that a favourable scenario cannot replace the uncertainty analysis.

For BFH Phi50 at90–130s with both locations,10s revisit and unit conversion, topology gain is1.026% causally and9.315% offline. Phi100 gives8.641% and10.978%. Other blocks and per-location peak errors are retained, including truncated late support. Offline improvements are evidence for retrospective filling rather than operational forecasting. The source-anchor sensitivity is reported without selecting the anchor that minimizes test error.

### 5.2 Image and camera errors degrade the information before fusion

On fixed common support, the O5 observation/background RMSE ratios are approximately2.166 and3.334 in the exposed histories. Actual image motion already introduces error even when pose and surface are known; estimated pose and projection can amplify it. However, stage differences are not monotonic, and crossed substitutions show that apparent cancellation can improve one stage while worsening another. Forced synchronization can also produce accidental gains, so a smaller final EPE does not prove that the observation operator is physically correct.

These results separate measurement loss from coverage loss. Native usable queries differ substantially between tiers; common-support comparisons hold that difference fixed, whereas native results quantify availability. Neither common-reference diagnostic support nor generated material tracks are available to the operational proxy. Their purpose is controlled diagnosis, not deployment validation.

### 5.3 Conservative weights and shared error explain small increments

Working R/B ratios at O5 are approximately5.6–28.5 across components. State-increment RMS is about0.0024–0.0037m/s, whereas video-shared latent RMS ranges approximately0.076–0.383m/s. Thus much of the innovation is attributed to uncertainty or shared bias rather than a spatial state correction. Numerical normal-equation residuals support convergence, making solver failure an insufficient explanation for the near-zero gain.

Changing error weights or removing shared error does not uniformly improve results. A shared component can appropriately suppress correlated visual error but can also absorb useful low-frequency residual information. The scalar covariance identity is satisfied by the stored empirical residual moments. This establishes an algebraic diagnostic, while the real observation covariance and absolute PIV uncertainty remain uncalibrated.

### 5.4 Topology and sampling strategies have conditional value

At matched spatial budgets, observation location and barrier-aware propagation change held-out error without adding more data. Some long hydraulic paths make direct Euclidean propagation physically inappropriate, but graph-constrained propagation can also be too local to correct broad background bias. The evidence supports spatially heterogeneous value, not a rule that every barrier constraint increases mean accuracy.

Gain decreases or reverses under increased added visual error in several layouts. However, error, footprint coverage and sampling strategy are coupled, and the grouped response model has substantial extrapolation error. City capacity experiments likewise show that greater nominal coverage is insufficient when observations are noisy or stale. The response surfaces are descriptive maps within tested conditions, not operational gain oracles or city-independent phase boundaries.

### 5.5 New histories preserve strategy reversals and weak image gain

At equal120-vector ideal budgets, H08 fixed and mobile gains are 7.616% and 8.316%; H09 gives 8.119% and 6.600%. Their ordering reverses despite the same city and vector count. The frozen city-response model does not precisely predict these new gains. The independent evidence therefore supports conditional strategy sensitivity rather than a universally superior path.

For the actual new image clips, the original frozen error model yields slightly negative gains. The development-only revision gives 0.05818% and 0.01040%, corresponding to absolute differences of 0.0001216 and 0.0000194m/s. These are genuine computed differences, but their magnitude is too small to establish practically meaningful physical improvement.

An H08 refinement from1,033 to3,847 cells gives a same-fusion-support common-wet velocity difference of 0.119308m/s. This comparison is itself a nearest-centroid numerical sensitivity, not a calibrated reference uncertainty. It nonetheless exceeds the tiny image-fusion improvements by orders of magnitude. A negative-depth correction warning in the fine run is preserved. These observations prevent an apparent numerical gain from being upgraded to mesh-independent field precision.

## 6. Discussion

### 6.1 Information value is conditional on the background

The laboratory tests demonstrate that source velocity information can improve a model estimate at excluded locations or times. They do not imply that every image-derived vector is informative, or that the source visual field is instrument truth. Background-aware updates often outperform interpolation because a hydraulic model supplies structure beyond the sparse observations. Conversely, a high-quality background can make additional noisy data harmful. An observation-value assessment must therefore identify the target, unchanged background and physical support before interpreting improvement percentages.

### 6.2 Urban topology acts through representativeness, not vector count

Buildings alter the relationship between geometric proximity and flow connectivity. This makes the spatial placement of observations relevant even at equal budgets. A moving camera may reach distinct hydraulic regions but sacrifice revisit timing, while a fixed camera repeatedly constrains a narrow corridor. The new-history strategy reversal is consistent with that tradeoff. It does not establish real vehicle access, field-safe travel routes or an optimal response policy; those require data absent from this controlled study.

Our inferred urban effects remain partly confounded by layout changes, background errors, source-reference availability and sampling support. With eight layouts in one laboratory system and two new histories in one city geometry, we cannot isolate a universal causal coefficient for building coverage or intersection density. The most defensible result is a computable framework exposing these interactions and their failure regions, rather than an invariant city morphology law.

### 6.3 Measurement uncertainty and model utilization should be diagnosed jointly

The near-zero update has two distinct causes: the actual image chain supplies inaccurate observations relative to the background, and the working inference model attenuates much of their innovation. Improving the first does not guarantee that the second can use the information, as the small ideal-observation update under conservative weights shows. Conversely, increasing the update weight cannot recover information already lost through pose or projection. Explicit shared-error modelling is useful but must not be mistaken for independently calibrated measurement uncertainty.

A negative or tiny gain can be scientifically informative when its cause is auditable. It is not evidence that urban visual sensing is impossible. Here it limits the claims available from the current imagery, initial-map assumptions, numerical controls and covariance model. Detert(2021; DOI10.1029/2020WR027833) provides broader motivation for treating systematic timing and geometry biases explicitly; our tests address those issues under a constrained reproducible setting.

### 6.4 Scope of publication claims

The evidence supports an observation-value and failure-mechanism manuscript, not a claim of generally superior fusion. The study has no independently validated real moving-camera urban flood field, no dense instantaneous instrument velocity reference, and no complete conservative hydraulic assimilation. Source visual uncertainties, unknown BFH anchoring, conditional vertical conversion and simplified city geometry remain material. Future work needed for a field-accuracy claim is a corresponding synchronized physical reference and camera geometry, rather than more tuning on exposed simulations.

## 7. Conclusions

Published laboratory visual velocity information can improve selected spatial and temporal reconstructions, while ordinary reliability updating remains a strong comparator. Actual rendered-image substitutions expose coupled motion, pose and projection losses, and working covariance/shared-bias diagnostics explain weak increments. Equal-budget fixed/mobile rankings reverse in two new hydraulic histories, making mobile sensing value dependent on quality, support, timing and background error. The small actual image gains are not certified as mesh-independent physical improvements. These bounded findings connect real experimental information to computational urban sensing mechanisms without turning numerical consistency into unearned physical truth.

## Data, code and disclosure

Source DOIs, licenses, exact local input hashes, split definitions and actual predictions are included in the scientific-review candidate. Liège data retain CC-BY4.0 attribution; BFHGO3 and Fagour retain Etalab2.0 terms. Large upstream imagery and publisher PDFs are referenced rather than repackaged. No new archive DOI is minted. The repository owner must confirm an explicit code/release license and final archive access before submission. The candidate package independently recomputes included numeric results without historical local arrays; full raw-image and hydraulic regeneration requires the registered upstream sources and software environments.

Code and this draft were produced with AI assistance and executed computationally. Numerical consistency was checked by separate readback code, not an independent human investigator. Scientific responsibility, authorship, citation/content review and final submission remain with the research authors. No new human particle annotation was performed or fabricated.

## References

Verified bibliographic entries are provided in references.bib and metadata/primary_literature_registry.csv. The requested CEUS PII S0198971525000419 could not be identified reliably and is not assigned invented bibliographic information. Detailed figure captions and source tables accompany Figures1–7.

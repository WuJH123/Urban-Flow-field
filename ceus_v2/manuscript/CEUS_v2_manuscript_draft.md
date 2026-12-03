# When does mobile visual sensing improve urban flood flow reconstruction? A reliability-aware geospatial fusion framework

Research Article working draft for *Computers, Environment and Urban Systems*. Computational research draft; author affiliations, contributions and declarations require author completion. Current evidence does not support a claim of operational image-based superiority.

## Abstract

Mobile cameras can observe flood-surface motion at locations and times that are poorly covered by fixed sensors, but their value depends on measurement reliability and hydraulic support. We investigate this dependency using public river velocimetry references, controlled urban hydraulic experiments and geographic numerical/rendering scenarios. A residual Gaussian fusion formulation represents finite observation intervals, map-constrained spatial connections, heterogeneous measurement error and clip-shared bias. External validation is grouped by survey or layout rather than by correlated vectors. Five River Tweed surveys supply 302 author-paired visual estimates at 50 survey–width reference positions; timing and pairing limitations are retained. Reconstructed Liège experiments give a mean inlet-depth absolute error of 3.80 mm across seven held-out layouts. Three BFHGO3 histories/storage configurations provide complementary unsteady instrument comparisons. In two new geographic numerical histories, actual compressed-video observations do not improve the unchanged background. Operator-consistent, known-noise controls show potential gains of CEUS_H06: 3.38%; CEUS_H07: 3.07%, which are explicitly separated from achieved image-processing performance. These results identify an evidence gap between observing motion and obtaining useful hydraulic updates. The present framework supports reproducible analysis of that gap, but does not yet establish real mobile urban-flood reconstruction benefits.

Keywords: urban flooding; mobile sensing; geospatial fusion; observation support; image velocimetry; hydraulic topology.

## 1. Introduction

Urban flood observations are spatially restricted by buildings, visibility and safe access. A moving camera changes both the observed region and its observation time. A set of visual velocities consequently does not constitute a synchronous, spatially complete hydraulic state. Updating a numerical background requires an explicit account of where and when a measurement applies, which physical velocity it represents, and how errors are shared within an acquisition.

Public datasets address parts of this problem. Bodart et al. provide controlled synthetic videos for image-velocimetry evaluation [@source0], and their operator comparison demonstrates substantial processing variability [@source1]. Li et al. provide urban-layout instrument observations and time-averaged visual surface fields [@source2]. The BFHGO3 experiments examine storage and unsteadiness in a city block [@source5]. These resources support complementary tests, but do not collectively supply synchronous dense mobile-camera truth for a real urban flood.

Urban hydrological assimilation studies already investigate model updates from available measurements, including WRF-Hydro assimilation [@source3] and multivariate sewer/surface observations [@source4]. Our question concerns the additional observational complications created by visual surface velocities with moving footprints and asynchronous support. We ask: (RQ1) when are visual observations comparable to external references; (RQ2) what can an interval- and topology-aware fusion operator recover; and (RQ3) under which quality, coverage, revisit and background-error conditions does it add information? We preserve negative outcomes rather than defining success through observation coverage or interpolation smoothness.

## 2. Related work and scope

Image-velocimetry evaluations distinguish particle tracking, correlation-based velocimetry and space–time methods. Their outputs depend on image treatment, interrogation support, geometric correction and the represented flow features. External visual agreement is useful but does not become independent instrument validation merely because a different algorithm produced the reference. VGC2020 and the IVyTools reanalysis use the same eight videos and are treated as a shared source family.

Urban hydraulic validation requires a separate distinction between surface velocity, depth-averaged velocity, depth and discharge. The Fagour steady profiles [@source6] allow conditional examination of vertical integration, but cannot establish a universal conversion for other facilities or natural rivers. We therefore validate experimental models primarily with their actual depth and discharge instruments and retain surface PIV as a separate quantity.

The proposed contribution is an auditable connection between measurement support, a geographic residual update, and information-gain tests. It is not the first use of short-window velocimetry, flood assimilation or sparse interpolation. Whether it constitutes a sufficiently strong CEUS methodological advance depends on the independent gains reported below.

## 3. Study data and evidence hierarchy

River Tweed contains five surveys from July 2024 to June 2025 (dataset DOI10.5285/c5563ca5-60b9-475b-a4a4-c2d6209674ea). The current meter was positioned within 5 cm of the free surface. The source describes videos recorded within 10 minutes of one another and assumes cross-section-width correspondence for visual/meter pairing. We use the author-paired tables for external statistical comparisons, retain unfiltered distributions separately, and do not interpret the source pairs as synchronized dense surface truth. Duplicate Survey IV files are identified by identical SHA-256 hashes.

VGC2020 (DOI10.57745/KVNIHX) provides eight videos, processing configurations and discharge references. The IVyTools release (DOI10.5066/P13RF37Q) contributes external STIV estimates and discharge/uncertainty summaries for those same videos. Scale-only Videos2 and4 support limited raw-image estimates at published scales. Their first decoded segments are compared with whole-video STIV means, so these differences remain support-limited diagnostics. Discharge uncertainty is never assigned as a pixel-velocity uncertainty.

Liège supplies eight urban forms, three measured inflows, three outlet levels, inlet-depth observations and outflow measurements. The primary table defines discharge in cubic metres per hour; conversion to SI uses division by3600. The BFHGO3 source provides ensemble-averaged hydrographs and gauge depths, with surface PIV retained separately. Its source geometry and gauges are recovered from the accepted manuscript in HAL04052550. The gate centres remain figure-based assumptions, not surveyed coordinates.

Rive-de-Gier geographic inputs and the historical observation products are inherited from the frozen v1.1 project. Two new prescribed hydraulic histories, CEUS_H06 and CEUS_H07, are numerical tests on that geography. They are not reconstructions of an observed flood event. Four camera paths at four phases generate32 compressed-video clips. The image estimator consumes a supplied initial metric map and estimates subsequent pose; the rendered initial segmentation makes this a map-assisted synthetic proxy, not a certified field-operational system. Figure1 summarizes these evidence classes.

The actual inherited city table contains111324 records:31405 author-inherited conditional V1 records and79919 unqualified new-geometry Q candidates. The latter are retained as quality/failure data and excluded from qualified physical assimilation. Twenty-one published author tracks remain visual reference context, not new human review. The source-local coordinate systems and numerical geographic state are not silently treated as independently matched observations of one event.

## 4. Methods

### 4.1 Observation model

An observation y_i represents a spatial footprint and a time interval [a_i,b_i]. We approximate its spatial footprint with inverse-distance weights over up to four coarse state nodes, subject to building barriers. This is an explicit approximation to an interrogation-area integral, not an exact reconstruction of the source PIV kernel. Temporal weights integrate the piecewise-linear state exactly across the recorded interval, including intermediate state knots. Missing quantitative times in author statistics remain null rather than being assigned artificial frame times.

The standardized interface stores source/event/frame identifiers, interval endpoints, coordinates, components or scalar speed, variable type, support, scale provenance, quality, uncertainty status, reference relation and rejection reasons. A scalar speed does not become two invented components. Source-specific coordinate systems remain explicit.

### 4.2 Reliability and shared errors

The development history C_H04 supplies an image-error bias, correlation-bin component variances and a background residual scale. A clip-level latent offset represents shared acquisition error. These quantities are frozen before evaluation of the two new primary histories. They are empirical working error models, not calibrated probability coverage. Unknown physical uncertainties remain unknown.

### 4.3 Residual geospatial fusion

Let delta denote the correction to background U_b. The objective is

J(delta,c) = delta^T P delta + (y-HU_b-Hdelta-Zc)^T R_d^(-1)(y-HU_b-Hdelta-Zc) + c^T C_c^(-1)c.

P combines background precision, a static-map spatial graph and a temporal difference prior. Z links observations sharing a clip. Solving the augmented sparse normal equations accounts for shared offsets without treating every vector as independent. Buildings remove graph edges and observation-to-state links that cross solid obstacles. For map-assisted/proxy inference, target wet masks are excluded; reference wetness is used only to define evaluation support.

A separate sensitivity adds a divergence penalty on h_b delta U with frozen background depth. It is an increment constraint rather than complete mass-conserving assimilation, because depth and boundary fluxes are not jointly updated. All predetermined penalty strengths are reported; no test-optimal value is selected.

### 4.4 Hydraulic models and variable compatibility

ANUGA reproduces the documented experimental street geometry, measured inflows and outlet conditions. Liège roughness selection uses only the CO development layout; seven other layouts remain grouped tests. BFH uses documented slope and geometry with a fixed smooth-bed Manning approximation. The finite measured inflow interval is modeled, with a conditional initial thin layer; unrecorded low-flow tails are not filled with zeros. Mesh, output-step and internal-CFL sensitivities are computed separately. Depths and discharges are compared in their own SI units.

For Fagour, vertical integration uses no-slip bed closure and constant/linear top continuation. The resulting profile-specific surface/depth-average ratio is conditional. These ratios are not automatically used to transform river or city observations.

## 5. Experimental design

The primary fusion test contains two new numerical hydraulic histories and their independently perturbed backgrounds. C_H05 is an exposed historical regression, not a new blind test. Survey-level leave-one-out correction uses only other Tweed surveys. Liège layout holdouts and BFH changes in hydrograph/storage provide different forms of external physical evidence, but are not interchangeable with independent real-city mobile acquisition.

Baselines include the unchanged background, nearest neighbor, IDW, spatiotemporal IDW, local RBF, a fixed exponential-kernel GP, and a residual update. Ablations remove heterogeneous reliability, finite temporal support or map topology. Conditional divergence sensitivity is reported separately. Predictions, targets, inputs, H matrices and masks are saved for independent readback.

After the primary outcomes, fixed mechanistic diagnostics vary synthetic observation noise, footprint density, camera path, revisit pattern and background error magnitude. These use H applied to the numerical state plus seeded known noise and shared offsets. They are labeled exploratory oracle/operator-capacity tests; their purpose is to isolate possible information gain, not to replace failed image estimates or establish a new blind success.

Survey bootstrap uses independent survey groups, of which some software/condition combinations have only four available groups. Pixel or vector bootstrap is not used as evidence of independent replication. With two new numerical histories, effects are descriptive and no population-level superiority claim is made.

## 6. Results

### 6.1 External observation quality

The Tweed tables yield302 visual–meter comparisons. Group differences depend strongly on survey, software and viewing/GCP condition (Figure2; Table2). Leave-one-survey-out scalar correction does not consistently improve held-out errors; grouped uncertainty frequently spans no reduction. Width-pairing and acquisition-time limitations remain part of the interpretation rather than errors to be hidden by calibration.

Bodart common-support array readback preserves the substantial distinction between accuracy and coverage (Figure3). These are historical numerical regressions under the retained field-index hypothesis. In the new limited VGC diagnostics, NCC magnitude MAE against external STIV is approximately0.729 and0.307m/s for Videos2 and4; Farnebäck is approximately1.057 and0.527m/s. These are not support-matched instrument accuracy estimates, and therefore cannot rank the methods universally or certify instantaneous river speed.

### 6.2 Physical model comparisons

Across the seven held-out Liège layouts, the mean inlet-depth absolute error is0.003800m and the mean outlet-discharge absolute error is0.00063742m³/s. These layout averages must be interpreted with their source-specific water levels, flow magnitudes, inlet-operator approximation and mesh sensitivity. BFH case-mean depth MAE ranges from0.003886 to0.004455m (Figure4). Very small numerical mass residuals do not make these physical errors disappear.

The65 Fagour profiles give a conditional alpha median of1.1079, with empirical P05–P950.7775–2.0216. This wide distribution, coupled with bed/top closure assumptions, provides no justification for a universal real surface/depth-average conversion. It is a diagnostic of variable compatibility, not a calibrated uncertainty interval.

### 6.3 Actual mobile image observations

The new camera experiments retain uncorrected, oracle-pose and estimated-pose outputs on common image support (Figure5). Compensation outcomes vary with camera path and local geometry. The supplied map and nominal water surface remain consequential assumptions; image availability alone does not establish physical velocity reliability.

Primary fusion outcomes are: CEUS_H06: background 0.169356 m/s, fusion 0.169460 m/s (-0.0612% gain); CEUS_H07: background 0.130763 m/s, fusion 0.130802 m/s (-0.0299% gain). Thus neither new primary history supports an improvement over the unchanged background (Figure6). Interpolation-only baselines perform substantially worse in several conditions. A conservative residual update avoids much of that deterioration, but avoiding a large error is not equivalent to establishing positive information gain over a useful background.

### 6.4 Capacity and ablation results

Under operator-consistent known-noise observations, baseline capacity gains areCEUS_H06: 3.38%; CEUS_H07: 3.07% (Figure7). Results vary with noise, spatial retention, path/revisits and background discrepancy. This is evidence that observation support and reliability can matter in the controlled model; it is not evidence that the current camera estimator supplies observations of that quality.

Actual image-input topology/time/reliability ablations produce only small changes relative to the unchanged background. The conditional divergence term also does not establish a material independent improvement. Consequently, the present results cannot justify a strong claim that each proposed module delivers a practically important benefit. The complete ablation tables retain these weak or negative effects.

Additional post-primary diagnostics remove all input-operator support touching a fixed spatial block or a70–100s temporal block, and save the excluded targets and actual predictions. These are held-out fitting supports but exposed reference cases, not newly blind hydraulic records. A rendered-image chromaticity segmentation proxy removes the supplied initial water mask, while retaining the supplied metric map correspondences; it remains a synthetic operational proxy. Oracle timing controls distinguish actual interval integration from time snapping and from collapsing asynchronous measurements to one epoch (Figure7; mode_comparison.csv and asynchronous_support_ablation.csv). None of these secondary diagnostics replaces the negative primary image result.

## 7. Discussion

The main distinction is between a camera seeing movement, an algorithm estimating a metric velocity, and that estimate improving a hydraulic reconstruction. These are three separate evidential steps. The present external river and laboratory resources help evaluate the first two, while the new numerical mobile experiments expose a gap at the third. An information-gain analysis that omits the unchanged background would overstate progress here.

Representing interval support and building barriers is necessary to make a geographic reconstruction claim interpretable. It is not sufficient to make a noisy visual observation useful. Similarly, a shared-error model can reduce the influence of correlated poor measurements without creating information that the images did not contain. Controlled oracle gains identify potential value, while the actual image failures identify the current bottleneck.

For urban sensing design, low-quality additional coverage can be less useful than a smaller set of reliable measurements. Revisit schedules also interact with nonstationarity and the existing background. This study provides a reproducible way to test these relationships, but the current two-history synthetic experiment does not establish a transferable optimal path or operational sensor-placement rule.

## 8. Limitations and submission readiness

No synchronized dense real mobile urban-flood reference is available in this execution. Real city observations, fixed-river reference statistics and synthetic mobile footage support different claims and are kept separate. Other limitations include uncertain Tweed spatial pairing, partial USGS file access, limited-time STIV comparisons, uncertain raw-video scale mapping, approximated gate positions/initial fields, coarse-state observation footprints and profile-specific surface/depth conversion. Numerical sensitivity is reported as sensitivity, not as a95% uncertainty statement.

The scientific acceptance gate for achieved image-based improvement over a strong background remains BLOCKED. This draft therefore should not be submitted as proof of operational superiority. A defensible next decision is either to obtain one genuinely comparable independent acquisition with achieved image-input gain, or to reposition the study around failure mechanisms and limits of mobile observation value. Repeating more masks on the same unreliable observations would not resolve that gap.

## 9. Conclusions

We implemented and ran a source-traceable chain connecting visual measurements, finite spatiotemporal support, experimental h/Q references, geographic numerical scenarios and sparse residual fusion. The chain supports quantitative external diagnostics and controlled observation-value analysis. It also gives a negative primary result: the current compressed-video observations do not improve the unchanged backgrounds in the two new hydraulic histories. Potential gains with known-noise oracle observations do not alter that conclusion. Reliable scientific use requires retaining both outcomes and their different evidence classes.

## 10. Data and code availability

Source identifiers, versions, licenses, raw-file hashes and access outcomes are recorded in data_registry. Source data retain their original licenses. Large original videos are cached locally and are not pushed to Git. Newly computed observations, model/reference pairs, predictions, masks, protocols and independently recomputed metrics are retained in the local reproducibility package. Code is prepared on the ceus-v2 branch of https://github.com/WuJH123/Urban-Flow-field; the actual commit/push record is provided with the execution report. No new repository DOI or journal submission is claimed. Author review must complete affiliations, funding, CRediT roles, competing interests and any final editorial requirements.

Figures1–7 and Tables1–8 accompany this working draft. Bibliographic metadata are verified against primary DOI registries in citation_verification.csv; dataset references use their official repository metadata.

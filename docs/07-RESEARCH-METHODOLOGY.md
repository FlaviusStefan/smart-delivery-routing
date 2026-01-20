# Research Methodology

## Overview

This document defines the research questions, hypotheses, experimental design, and evaluation methodology for the Smart Delivery Routing System dissertation.

**Research Domain**: Mobile Applications and Internet Technologies in E-Business

---

## 1. Research Questions

### 1.1 Primary Research Question

**RQ1**: *To what extent can machine learning-driven demand prediction improve delivery routing efficiency compared to reactive routing approaches?*

### 1.2 Secondary Research Questions

**RQ2**: *How accurately can spatiotemporal features predict delivery demand at zone-level granularity?*

**RQ3**: *What is the trade-off between optimization algorithm complexity and solution quality in real-world delivery routing scenarios?*

**RQ4**: *How does proactive courier allocation based on demand forecasting impact key performance indicators (average delivery time, late deliveries, courier utilization)?*

**RQ5**: *To what degree can a mobile application enable effective what-if scenario analysis for logistics decision-making?*

---

## 2. Hypotheses

### H1: Demand Prediction Accuracy

**Null Hypothesis (H1₀)**: Machine learning models cannot predict hourly delivery demand with MAE < 3 orders per zone.

**Alternative Hypothesis (H1₁)**: LightGBM models with engineered temporal and spatial features achieve MAE < 3 orders per zone.

**Justification**: Literature shows MAE of 2-4 orders typical for food delivery forecasting (source: related work analysis).

---

### H2: Routing Optimization Improvement

**Null Hypothesis (H2₀)**: OR-Tools optimized routes provide no significant improvement (< 5%) in total distance over greedy nearest-neighbor baseline.

**Alternative Hypothesis (H2₁)**: OR-Tools optimization reduces total route distance by ≥ 15% compared to greedy baseline.

**Justification**: VRP solvers typically achieve 15-30% improvements over naive heuristics.

---

### H3: End-to-End System Impact

**Null Hypothesis (H3₀)**: Combining demand prediction with optimized routing does not reduce average delivery time by more than 10%.

**Alternative Hypothesis (H3₁)**: The integrated system (prediction + optimization + proactive allocation) reduces average delivery time by ≥ 20%.

**Justification**: Proactive positioning should amplify routing gains.

---

### H4: Model Comparison

**Null Hypothesis (H4₀)**: Prophet and LightGBM achieve statistically equivalent forecasting performance (p > 0.05).

**Alternative Hypothesis (H4₁)**: LightGBM significantly outperforms Prophet on MAPE (p ≤ 0.05).

**Justification**: Tree-based models typically excel on tabular data with engineered features.

---

## 3. Experimental Design

### 3.1 Overall Approach

**Methodology**: Quantitative + Simulation-based evaluation

**Workflow**:
1. **Data Collection/Generation**: Synthetic order data (30 days historical + 7 days test)
2. **ML Training**: Train multiple forecasting models
3. **Offline Evaluation**: Validate prediction accuracy on held-out test set
4. **Simulation**: Replay historical days with different strategies
5. **Statistical Analysis**: Compare KPIs between baseline and optimized approaches

---

### 3.2 Data Preparation

#### Synthetic Data Generation

**Why Synthetic**: Real delivery data often proprietary; synthetic allows reproducibility and control.

**Generation Strategy**:
- **Temporal patterns**: Peak hours (lunch 12-13, dinner 18-20), day-of-week effects
- **Spatial patterns**: City center vs suburbs demand gradient
- **Stochasticity**: Poisson-distributed order counts with zone-specific rates
- **Volume**: ~100-150 orders/hour citywide across 10 zones

**Validation**:
- Ensure patterns match real-world characteristics (literature review)
- Visual inspection of demand heatmaps
- Statistical tests for temporal autocorrelation

#### Train/Test Split

- **Training**: First 80% of data (chronological)
- **Validation**: Next 10% (hyperparameter tuning)
- **Test**: Last 10% (final evaluation)

**Critical**: No data leakage; test set represents future time periods.

---

### 3.3 ML Experiments

#### Experiment 1: Feature Engineering Impact

**Objective**: Determine which features contribute most to prediction accuracy.

**Variables**:
- **Control**: Baseline model with only hour, day-of-week
- **Treatment**: Full feature set (lag, rolling, spatial)

**Metric**: Change in MAE

**Analysis**: Feature importance ranking, ablation study

---

#### Experiment 2: Model Comparison

**Objective**: Compare forecasting models.

**Models**:
1. **LightGBM** (primary)
2. **Prophet** (comparison)
3. **LSTM** (optional, if time permits)

**Evaluation**:
- MAE, RMSE, MAPE on test set
- Per-zone performance breakdown
- Inference time

**Statistical Test**: Paired t-test on per-hour errors

---

#### Experiment 3: Prediction Horizon

**Objective**: Evaluate accuracy at different forecast horizons.

**Horizons**: 1h, 2h, 4h, 24h ahead

**Expected Result**: Accuracy degrades with longer horizons; quantify degradation.

---

### 3.4 Routing Experiments

#### Experiment 4: Optimization Algorithm Comparison

**Objective**: Compare routing algorithms.

**Algorithms**:
1. **Greedy Nearest Neighbor** (baseline)
2. **Google OR-Tools** (optimized)
3. **Genetic Algorithm** (optional)

**Scenarios**: 
- Small (10-20 orders)
- Medium (20-50 orders)
- Large (50-100 orders)

**Metrics**:
- Total distance (km)
- Total time (minutes)
- Computation time (seconds)

**Analysis**: % improvement, scalability curves

---

### 3.5 End-to-End Simulation

#### Experiment 5: System Comparison

**Objective**: Evaluate full system against baseline.

**Conditions**:

| Condition | Demand Prediction | Courier Allocation | Routing |
|-----------|-------------------|-------------------|---------|
| **Baseline** | None (reactive) | Manual/proximity | Greedy |
| **Optimized** | LightGBM | Demand-based | OR-Tools |

**Simulation Setup**:
- Replay 7 days of test data
- 50 couriers, 10 zones
- Orders arrive according to historical/synthetic patterns
- Simulate delivery execution (travel times from OSRM)

**Metrics** (Primary):
1. **Average Delivery Time**: From order placement to delivery (minutes)
2. **95th Percentile Delivery Time**: Worst-case performance
3. **Late Deliveries**: % of orders > 45 minutes
4. **Courier Utilization**: % of time couriers are actively delivering

**Metrics** (Secondary):
5. Total distance traveled
6. Orders per courier
7. Idle time per courier

**Replication**: Run simulation 10 times with different random seeds; report mean ± std dev.

---

#### Experiment 6: What-If Scenarios

**Objective**: Demonstrate decision-support capabilities.

**Scenarios**:
1. **Demand Spike**: +30% orders during peak hours
2. **More Couriers**: +10 couriers (baseline 50 → 60)
3. **Reduced Capacity**: -20% courier capacity (simulate traffic)

**Analysis**: Impact on KPIs for each scenario.

---

## 4. Evaluation Metrics

### 4.1 ML Metrics

| Metric | Formula | Target | Interpretation |
|--------|---------|--------|----------------|
| **MAE** | $\frac{1}{n}\sum\|y_i - \hat{y}_i\|$ | < 3 orders | Average error |
| **RMSE** | $\sqrt{\frac{1}{n}\sum(y_i - \hat{y}_i)^2}$ | < 4 orders | Penalizes large errors |
| **MAPE** | $\frac{100}{n}\sum\|\frac{y_i - \hat{y}_i}{y_i}\|$ | < 20% | Relative error |
| **Coverage** | % predictions within ±20% of actual | > 75% | Reliability |

### 4.2 Routing Metrics

| Metric | Unit | Better | Description |
|--------|------|--------|-------------|
| **Total Distance** | km | Lower | Fuel cost proxy |
| **Total Time** | minutes | Lower | Driver hours |
| **Computation Time** | seconds | Lower | Real-time feasibility |
| **Solution Quality** | % vs optimal | Higher | Gap to known optimal (small instances) |

### 4.3 System Metrics

| Metric | Unit | Target (Optimized) | Baseline (Typical) |
|--------|------|-------------------|-------------------|
| **Avg Delivery Time** | minutes | < 30 | 35-40 |
| **P95 Delivery Time** | minutes | < 50 | 60-70 |
| **Late Deliveries** | % | < 10% | 15-20% |
| **Courier Utilization** | % | 70-80% | 60-70% |

---

## 5. Statistical Analysis

### 5.1 Hypothesis Testing

**Test**: Paired t-test (or Wilcoxon signed-rank if non-normal)

**Example (H3)**:
- Null: $\mu_{\text{baseline}} - \mu_{\text{optimized}} \leq 0$
- Alternative: $\mu_{\text{baseline}} - \mu_{\text{optimized}} > 0$
- Significance level: $\alpha = 0.05$

**Procedure**:
1. Run 10 simulations for each condition
2. Calculate delivery time for each simulation
3. Compute paired differences
4. Check normality (Shapiro-Wilk test)
5. Apply t-test or Wilcoxon test
6. Report p-value and effect size (Cohen's d)

### 5.2 Effect Size

**Cohen's d**:

$$
d = \frac{\bar{x}_1 - \bar{x}_2}{s_{\text{pooled}}}
$$

| d | Interpretation |
|---|----------------|
| 0.2 | Small |
| 0.5 | Medium |
| 0.8 | Large |

**Target**: Achieve large effect size (d > 0.8) for primary metrics.

---

## 6. Validation & Reliability

### 6.1 Internal Validity

**Threats**:
- **Data leakage**: Mitigated by strict chronological split
- **Overfitting**: Cross-validation during training
- **Implementation bugs**: Unit tests, integration tests

### 6.2 External Validity

**Generalizability**:
- Synthetic data limits real-world applicability
- Patterns designed to match literature (food delivery domain)
- System architecture applicable to real deployments

**Threats**:
- Simplified traffic model (OSRM doesn't model real-time traffic)
- No order cancellations, no driver rejections
- Single-depot assumption

### 6.3 Reliability

**Reproducibility**:
- Fixed random seeds
- Docker-based environment
- Version-controlled code
- Documented parameters

**Replicability**:
- Multiple simulation runs
- Report confidence intervals
- Sensitivity analysis

---

## 7. Ethical Considerations

### 7.1 Data Privacy

- No real customer data used
- Synthetic data generation documented
- Location data anonymized (zone-level aggregation)

### 7.2 Courier Fairness

- Allocation algorithms don't discriminate
- Workload balancing considered
- Simulation assumes cooperative couriers (no gaming)

### 7.3 Environmental Impact

- Distance reduction → carbon footprint reduction (positive externality)
- Electric vehicle assumptions possible

---

## 8. Research Timeline

### Phase 1: Literature Review (2 weeks)
- Survey ML forecasting methods
- Review VRP algorithms
- Analyze existing delivery systems

### Phase 2: System Design (2 weeks)
- Architecture design
- API specification
- Data model design

### Phase 3: Implementation (6 weeks)
- Backend development (3 weeks)
- Mobile app development (2 weeks)
- Integration testing (1 week)

### Phase 4: Experimentation (3 weeks)
- Data generation
- ML training & evaluation
- Simulation runs

### Phase 5: Analysis & Writing (3 weeks)
- Statistical analysis
- Visualization of results
- Dissertation writing

**Total**: ~16 weeks

---

## 9. Expected Contributions

### 9.1 Academic Contributions

1. **Novel Integration**: Combining demand forecasting with proactive courier allocation (most work focuses on one or the other)
2. **Comprehensive Evaluation**: End-to-end system metrics, not just algorithm-level
3. **Reproducible Research**: Open-source code, documented methodology
4. **Mobile Interface**: Decision support tool for logistics managers

### 9.2 Practical Contributions

1. **Production Architecture**: Scalable, modular design applicable to real systems
2. **What-If Analysis**: Simulation framework for capacity planning
3. **Clear Metrics**: Business-relevant KPIs (not just technical metrics)

---

## 10. Dissertation Structure (Proposed)

### Chapter 1: Introduction
- Problem statement
- Motivation
- Research questions
- Contributions

### Chapter 2: Literature Review
- Demand forecasting techniques
- Vehicle routing problem
- Existing delivery platforms

### Chapter 3: System Design
- Architecture
- Data models
- ML pipeline
- Routing optimization

### Chapter 4: Implementation
- Technology stack
- Key modules
- Integration

### Chapter 5: Experimental Setup
- Data generation
- Evaluation metrics
- Baseline definition

### Chapter 6: Results
- ML performance
- Routing optimization
- End-to-end system evaluation
- What-if scenarios

### Chapter 7: Discussion
- Hypothesis validation
- Limitations
- Future work

### Chapter 8: Conclusion
- Summary
- Contributions
- Implications

**Appendices**:
- API documentation
- Code snippets
- Additional charts

---

## 11. Success Criteria

### Minimum Viable (Pass)
- ✅ System implemented and functional
- ✅ ML model achieves MAE < 5 orders
- ✅ Routing optimization shows improvement
- ✅ Mobile app demonstrates key features

### Target (Good Grade)
- ✅ All success criteria from minimum
- ✅ ML model achieves MAE < 3 orders
- ✅ System reduces delivery time by > 15%
- ✅ Statistical significance demonstrated
- ✅ Comprehensive evaluation with multiple scenarios

### Excellent (Top Grade)
- ✅ All success criteria from target
- ✅ Delivery time reduction > 20%
- ✅ Multiple ML models compared
- ✅ Thorough sensitivity analysis
- ✅ Production-ready code quality
- ✅ Publishable results

---

## 12. Contingency Plans

### If Real Data Becomes Available
- Validate synthetic data patterns against real data
- Retrain models on real data
- Compare real vs synthetic performance

### If Time Constraints
- **Priority 1**: Core system + LightGBM + OR-Tools + simulation
- **Priority 2**: Prophet comparison
- **Priority 3**: LSTM, genetic algorithm, advanced features

### If Performance Issues
- Reduce zone count (10 → 5)
- Simplify feature engineering
- Use greedy algorithm as fallback
- Reduce simulation duration

---

*This research methodology provides a rigorous, academically defensible approach to evaluating the Smart Delivery Routing System.*

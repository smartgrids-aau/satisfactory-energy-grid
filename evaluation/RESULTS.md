# Results on the test data

Data: 19,641 samples at about 1 Hz, split in time order into 11,685 (training), 3,928 (validation) and 3,929 (test). A building counts as active above 0.5 MW. Every method sees only the total power up to the predicted second.

| Method | Exact count per type | All seven types exact | Mean absolute error (buildings) |
|---|---:|---:|---:|
| Constant baseline | 40.3 % | 0.0 % | 0.88 |
| Factorial HMM | 57.0 % | 4.0 % | 0.79 |
| XGBoost | 51.8 % | 0.4 % | 0.61 |
| XGBoost with correction factors | 53.9 % | 0.5 % | 0.57 |
| Seq2Point (mean of 3 seeds) | 52.8 % | 0.3 % | 0.50 |

## Exact count by building type

| Method | Assembler | Blender | Constructor | Converter | Manufacturer | Particle Accelerator | Smelter |
|---|---:|---:|---:|---:|---:|---:|---:|
| Constant baseline | 26 % | 16 % | 21 % | 100 % | 43 % | 46 % | 31 % |
| Factorial HMM | 29 % | 81 % | 23 % | 100 % | 47 % | 84 % | 35 % |
| XGBoost | 29 % | 20 % | 24 % | 100 % | 29 % | 99 % | 61 % |
| XGBoost with correction factors | 27 % | 20 % | 31 % | 100 % | 33 % | 99 % | 68 % |
| Seq2Point (mean of 3 seeds) | 27 % | 17 % | 38 % | 100 % | 20 % | 91 % | 78 % |

## Reading the results

- No method wins on every measure.
- The Converter is always on, so it raises every per-type average.
- The Assembler, the Blender and the Manufacturers were more active in the training part than in the test part.
- The results come from one session, one factory and one split, with limited tuning.

## Methods

- **Constant baseline:** always predicts the most frequent training count of each type.
- **Factorial HMM:** one chain per type, additive emission, exact causal filtering; extra variance chosen on validation likelihood.
- **XGBoost:** one regressor per type on lags, differences and rolling statistics of the total power. Correction factors are fitted on validation.
- **Seq2Point:** after Zhang et al. (2018), but predicting the last second of a 100 s window, with one network for all types. Early stopping on validation.

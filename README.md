# Do Dictators Inflate GDP? A replication of Martinez (2022) with night lights to 2024

Satellites see a country's night lights whatever its government says. Martinez (2022, *Journal of Political Economy*) used this to test whether autocracies overstate GDP growth. Reported GDP rises more per unit of light growth in less free countries, and his preferred estimate is that autocracies overstate yearly growth by about 35%: a true 2% is reported as 2.7%.

This project rebuilds his main table from public data, then re-runs it on data he did not have: night lights from the VIIRS sensor through 2024, GDP as revised up to 2026, and Freedom House ratings through 2024. It also produces an inflation factor and a map for every country.

**Short answer.**

1. **The pattern replicates.** On his 1992 to 2013 window, the autocracy gradient in the light elasticity of GDP is 0.027 (his 0.022) and clearly significant. The implied overstatement is 0.63, higher than his 0.35, because our light data differ from his. With the same light source (Li et al., through 2018), his own appendix reports 0.65.
2. **Later GDP revisions did not remove it.** On the same country-years, today's GDP gives 0.62.
3. **It persists through 2024.** Pooling 1992 to 2024 gives 0.51 (p = 0.015). The VIIRS years alone, 2014 to 2024, are inconclusive. Year-to-year changes in VIIRS lights carry almost no GDP signal, so the annual test has no power. On decade-long changes the gradient is positive with both VIIRS products (significant with true radiance), but the implied overstatement is too imprecise to pin down.
4. **It is less robust than the paper suggests.** Martinez lets the elasticity vary with one country trait at a time. Letting it vary with initial income, the agriculture share and the industry share together cuts the overstatement from 0.63 to 0.17 (p = 0.10). And when every country gets its own elasticity, so that only regime changes *within* a country count, the gradient falls to a tenth of its pooled size. Most of the evidence is a fixed difference between countries, which economic structure can also produce.
5. **Country by country, most autocracies look like democracies, but the extreme tail leans autocratic.** The median Not Free country reports 1.16 times the growth its lights support, against 1.08 for Free countries. After adjusting for economic structure, 12 of 43 mostly Not Free countries (28%) stand above 9 in 10 consistently Free countries, against 11% of Free countries. The largest gaps include Qatar, Azerbaijan, Myanmar, China (reported 9.1% a year from 1992 to 2024, against 4.3% supported by its lights), Uzbekistan and Tajikistan, but also Nigeria, Cabo Verde and Malta.

![Inflation factor map](figures/fig1_map.png)

## Data

> The raw inputs are not in this repository. [DATA.md](DATA.md) records exactly which files were used, with sizes and fingerprints, and how to re-fetch them.

| What | Source |
|---|---|
| Night lights 1992 to 2024 | Li, Zhou, Zhao and Zhao (2020), harmonized DMSP and VIIRS, figshare 9828827 version 10. Intercalibrated DMSP for 1992 to 2013, VIIRS converted to DMSP-like digital numbers (0 to 63) for 2014 to 2024, 30 arc-second grid |
| Night lights, VIIRS radiance 2013 to 2024 | Chen et al. NPP-VIIRS-like annual data, Version 2, Harvard Dataverse doi:10.7910/DVN/YGIVCD. Radiance in nW/cm2/sr, about 500 m, no top-coding |
| GDP | World Bank WDI, GDP in constant local currency. The November 2014 release (the one Martinez used, from the WDI archive) and the current October 2026 release |
| Regime | Freedom House, Freedom in the World ratings 1972 to 2024 (two official files, which agree on all 2,340 overlapping country-years). V-Dem liberal democracy index (via Our World in Data) for a check |
| Controls | WDI: GDP per capita, agriculture and industry shares, urban share, resource rents; World Bank statistical capacity index (2004 to 2020, last carried in the December 2020 WDI) |
| Borders | Natural Earth 1:10m admin-0 |

Everything is public and downloaded by `fetch.py`. About 2.5 GB in total.

## Method

**Martinez's model.** For country *i* in year *t*:

ln GDP = country effect + year effect + b0 ln NTL + b1 FiW + b2 FiW² + b3 (ln NTL x FiW)

NTL is the area-weighted average light level of the country, and FiW is the Freedom in the World index rescaled to 0 (most free) to 6 (least free). Errors are clustered by country. If b3 > 0, a given amount of light growth comes with more reported GDP growth in less free countries. The overstatement, eta, is b3 / b0 times the interquartile range of FiW. Under his model this is the share by which autocracies' reported growth exceeds true growth.

**Lights.** Pixels are weighted by their true area on the sphere. Pixels north of the Arctic circle are dropped, and Singapore, Bahrain and Equatorial Guinea are excluded, all as in his Appendix B. Martinez averaged the raw DMSP satellites himself. Those raw composites now sit behind a login, so this rebuild uses the Li et al. intercalibrated version. That is the main reason our eta differs from his. His own robustness table shows eta ranging from 0.18 to 0.68 across light datasets, with 0.65 for Li et al.

**The sensor switch.** In 2013, the one year both versions of the Li et al. data exist, the VIIRS-based lights differ from the DMSP lights by country. The jump has a standard deviation of 0.57 log points and correlates with FiW at 0.42: autocracies look brighter after the switch. A single country effect across 1992 to 2024 would treat that jump as light growth. The pooled sample therefore gets one fixed effect per country and sensor era, and long differences are taken inside each era.

**Samples.**

| | Years | Lights | GDP |
|---|---|---|---|
| A | 1992-2013 | DMSP | Nov 2014 release (Martinez's) |
| B | 1992-2013 | DMSP | 2026 release |
| C | 1992-2024 | DMSP, then VIIRS-based digital numbers | 2026 release |
| D | 2014-2024 | VIIRS-based digital numbers only | 2026 release |
| E | 2013-2024 | VIIRS radiance only | 2026 release |

## Results

### 1. Martinez's Table 1, rebuilt (sample A)

| Table 1 row | Martinez (2022) | This rebuild |
|---|---|---|
| (1) ln NTL only: elasticity | 0.296 | 0.230 (0.047) |
| (3) + FiW interaction: elasticity at FiW = 0 | 0.215 | 0.153 (0.040) |
| (3) gradient (ln NTL x FiW) | 0.021 | 0.0260 (0.0055) |
| (3) eta | 0.342 (0.135) | 0.594 (0.245) |
| (4) + FiW squared: elasticity | 0.214 | 0.151 (0.040) |
| (4) gradient | 0.022 | 0.0271 (0.0057) |
| (4) eta (preferred) | 0.354 (0.142) | 0.627 (0.264) |
| (5) Not Free x ln NTL | 0.067 | 0.094 (0.024) |
| (5) eta, Not Free vs Free | 0.269 (0.111) | 0.525 (0.218) |
| (7) long difference eta | 0.388 (0.183) | 0.339 (0.143) |
| Observations / countries | 3,895 / 184 | 3,970 / 188 |

The gradient replicates closely. Our elasticity at FiW = 0 is lower (0.15 against 0.21), so the ratio eta comes out higher. The long-difference column, which compares 1992/93 with 2012/13 and is the one Martinez uses to adjust long-run growth, is close to his (0.34 against 0.39). Column 6 needs Freedom House's electoral-democracy list, which is not in the public rating files, so it is skipped.

![Growth binned by light growth](figures/fig2_growth_binned.png)

Martinez's Figure 1, redrawn with raw annual growth rates. In the DMSP years, Not Free country-years report more GDP growth than Free ones at almost every level of light growth, and the gap widens as light growth rises. In the VIIRS years the bins of the two groups overlap, and only the fitted line is steeper for Not Free.

### 2. Newer data

![Eta by sample](figures/fig3_eta_by_sample.png)

| Sample | N / countries | Gradient, annual | eta, annual (col. 4) | Gradient, long diff. | eta, long diff. (col. 7) |
|---|---|---|---|---|---|
| A. 1992-2013, DMSP, GDP of Nov 2014 | 3,970 / 188 | 0.0271 (0.0057) | 0.63 (0.26) | 0.0301 (0.0078) | 0.34 (0.14) |
| B. 1992-2013, DMSP, GDP of 2026 | 4,078 / 190 | 0.0220 (0.0055) | 0.49 (0.23) | 0.0212 (0.0092) | 0.26 (0.15) |
| C. 1992-2024, harmonized | 6,073 / 190 | 0.0172 (0.0041) | 0.51 (0.21) | 0.0194 (0.0065) | 0.40 (0.20) |
| D. 2014-2024, VIIRS-based numbers | 2,034 / 188 | 0.0149 (0.0064) | 0.78 (0.62) | 0.0143 (0.0094) | 0.42 (0.41) |
| E. 2013-2024, VIIRS radiance | 2,197 / 186 | -0.0047 (0.0023) | not defined | 0.0254 (0.0100) | 1.22 (1.07) |

Standard errors in brackets. The gradient is the coefficient on ln NTL x FiW. Full table, with the Not Free dummies and the within-country estimates: [tables/eta_summary.md](tables/eta_summary.md).

- **Revisions (B).** The full 2026 release gives 0.49, but that sample adds 108 country-years. On the same country-years as A, eta is 0.62, unchanged. Later revisions did not undo the pattern.
- **Through 2024 (C).** 0.51, p = 0.015. Not Free against Free: 0.46.
- **VIIRS years only (D, E).** Here the year-to-year test breaks down. With true VIIRS radiance (E), the light elasticity without the FiW terms is 0.001 (SE 0.001): annual changes in a country's lights say nothing about its annual GDP once common year effects are removed. The two VIIRS products also disagree about those annual changes (correlation 0.07 after removing country and year effects), while they agree well on growth over the whole decade (0.72 across countries). So the annual eta for E is a ratio of noise and is not reported, and the VIIRS-only samples are judged on long differences. There, the gradient is positive with both products, 0.014 (SE 0.009) with the VIIRS-based numbers and 0.025 (SE 0.010) with radiance, close to the DMSP-era values. But the decade-long elasticity in free countries is small (0.08 with radiance), so eta itself is very imprecise: 0.42 (0.41) and 1.22 (1.07). The newer data neither confirm nor reject a 35% overstatement.

![Eta by year](figures/fig4_eta_by_year.png)

Year by year, eta rises from about 0.3 to 0.5 in the 1990s to 1.3 in 2013, as Martinez also found (his appendix figure C4). In the VIIRS years it sits between 0.6 and 1.0, and no single year is significant.

### 3. What absorbs the gradient

![Robustness](figures/fig5_robustness.png)

Full table: [tables/robustness.md](tables/robustness.md).

- **One control at a time, the gradient survives**, as in the paper (his Tables D2 to D5 add one trait per column): region-by-year effects, resource rents, urbanization, saturation, dropping China, a balanced panel.
- **Initial income halves it** (0.63 to 0.31 in A, still significant; 0.51 to 0.24 in C, p = 0.11). Dropping high-income countries does about the same.
- **Initial income plus agriculture and industry shares together leave 0.17** (p = 0.10) in A and 0.09 (p = 0.40) in C. With urbanization and rents added it is 0.13 in A. Martinez's own log initial income column also shrinks the gradient (0.022 to 0.015), but he never combines the traits. Statistical capacity matters little once its shorter sample is accounted for (0.42 on its sample, 0.38 with the control).
- **Within-country variation alone gives almost nothing.** Give every country its own elasticity, so that b3 is identified only by changes in FiW inside a country (123 countries move at least one point). The gradient is 0.0025 (SE 0.004) against the pooled 0.027, and its confidence interval excludes the pooled value. With the Not Free dummy, the 50 countries that switch status show a gap of 0.004 (SE 0.014), against 0.094 pooled. A simulated check in `tests/` confirms the estimator recovers a within-country effect when one exists, and ignores a fixed one.
- **In annual growth rates** the elasticity itself is about zero (annual DMSP changes are mostly noise), so eta is undefined. The gradient there is still positive (0.025, SE 0.007).
- **The VIIRS samples on long differences** follow the same pattern: income, agriculture and industry take eta from 0.42 to 0.04 (D) and from 1.22 to 0.18 (E).
- **V-Dem instead of Freedom House** gives a larger but imprecise eta (1.44, SE 1.24 in A; 0.71, SE 0.48 in C).

These checks are not decisive against Martinez. Income and economic structure are correlated with regime (FiW and initial income correlate at -0.54 across countries), so controlling for them also removes some real variation in regime. But they show the evidence rests on cross-country comparisons that structure can mimic, not on countries changing their reporting when their regime changes.

### 4. An inflation factor for every country

For each country, take its trend growth of reported GDP and of night lights over the window. Among the 60 countries rated Free in every year from 1992 to 2024, GDP growth = 1.69 + 0.31 x light growth (percent a year; residual SD 1.3 points). A country's **lights-supported growth** is what that line gives for its own light growth, and

**inflation factor = reported GDP growth / lights-supported growth.**

This is the per-country version of Martinez's long-run adjustment (his section 7), with the benchmark taken from free countries rather than from the FiW score. A factor of 1.5 means a country reports 50% more growth than free countries with the same light growth report. The **structure-adjusted** factor adds initial income, the agriculture share and the industry share to the free-country benchmark. A factor is not computed when lights support under 0.5% a year.

Free countries differ a lot among themselves, so a country is flagged only when its excess growth (reported minus supported) is above the 90th percentile of the always-Free countries: 1.4 points a year raw, 1.3 points structure-adjusted.

![Structure-adjusted map](figures/fig6_map_structure.png)

![Factor against FiW](figures/fig7_factor_vs_fiw.png)

| 1992-2024 | Free | Partly free | Not free |
|---|---|---|---|
| Countries | 83 | 60 | 43 |
| Median factor | 1.08 | 1.16 | 1.16 |
| Median factor, structure-adjusted | 1.00 | 0.99 | 1.03 |
| Flagged, structure-adjusted | 9 (11%) | 9 (15%) | 12 (28%) |

The 20 largest gaps, 1992 to 2024 (growth in % a year):

| Country | Regime (most years) | FiW | Reported GDP growth | Light growth | Lights-supported growth | Factor [90% interval] | Structure-adjusted | Flag |
|---|---|---|---|---|---|---|---|---|
| Qatar | Not free | 4.8 | 9.5 | 4.6 | 3.1 | 3.02 [2.58, 3.47] | 2.07 | raw + adj. |
| Azerbaijan | Not free | 4.9 | 8.4 | 2.9 | 2.6 | 3.22 [2.33, 4.11] | 1.79 | raw + adj. |
| Myanmar | Not free | 5.5 | 9.0 | 7.2 | 3.9 | 2.29 [1.93, 2.64] | 1.96 | raw + adj. |
| China | Not free | 5.6 | 9.1 | 8.5 | 4.3 | 2.10 [1.90, 2.30] | 1.64 | raw + adj. |
| Honduras | Partly free | 2.5 | 7.3 | 6.7 | 3.8 | 1.94 [1.39, 2.50] | 1.56 | raw + adj. |
| Nigeria | Partly free | 3.6 | 5.1 | -0.0 | 1.7 | 3.06 [2.50, 3.62] | 1.89 | raw + adj. |
| Uzbekistan | Not free | 5.7 | 5.3 | 0.8 | 1.9 | 2.73 [2.20, 3.27] | 1.86 | raw + adj. |
| Cabo Verde | Free | 0.2 | 7.1 | 7.2 | 3.9 | 1.80 [1.45, 2.16] | 1.64 | raw + adj. |
| Tajikistan | Not free | 5.2 | 4.8 | -0.3 | 1.6 | 2.98 [1.48, 4.49] | 1.43 | raw + adj. |
| Uganda | Partly free | 4.0 | 6.6 | 6.0 | 3.6 | 1.84 [1.65, 2.04] | 1.65 | raw + adj. |
| Rwanda | Not free | 5.0 | 6.8 | 7.3 | 4.0 | 1.71 [1.29, 2.12] | 1.72 | raw + adj. |
| Ethiopia | Not free | 4.4 | 7.0 | 8.2 | 4.2 | 1.65 [1.42, 1.88] | 1.90 | raw + adj. |
| Iraq | Not free | 5.1 | 6.1 | 5.6 | 3.4 | 1.79 [1.37, 2.21] | 1.02 | raw |
| Mozambique | Partly free | 2.8 | 7.2 | 9.2 | 4.6 | 1.59 [1.37, 1.80] | 1.52 | raw + adj. |
| Kazakhstan | Not free | 4.6 | 5.2 | 2.8 | 2.6 | 2.02 [1.46, 2.57] | 1.39 | raw + adj. |
| Panama | Free | 0.9 | 5.8 | 5.1 | 3.3 | 1.77 [1.56, 1.98] | 1.70 | raw + adj. |
| Maldives | Partly free | 4.0 | 5.3 | 3.5 | 2.8 | 1.90 [1.68, 2.13] | 2.01 | raw + adj. |
| Malta | Free | 0.1 | 4.3 | 0.5 | 1.9 | 2.32 [2.01, 2.63] | 1.75 | raw + adj. |
| Turkmenistan | Not free | 6.0 | 5.8 | 5.3 | 3.3 | 1.73 [1.23, 2.23] | 1.23 | raw |
| Bangladesh | Partly free | 2.9 | 5.3 | 4.2 | 3.0 | 1.78 [1.58, 1.99] | 1.26 | raw |

Full tables: [1992-2024](tables/country_factors_full.md), [1992-2013, DMSP](tables/country_factors_dmsp.md), [2013-2024, VIIRS radiance](tables/country_factors_viirs.md) (see the note below).

**The VIIRS years are not mapped.** For 2013 to 2024 the free-country benchmark is almost flat: GDP growth = 2.04 + 0.07 x light growth, with a residual SD of 2.3 points. Light growth then barely changes a country's lights-supported growth, so a VIIRS-era factor mostly restates the country's GDP growth. Those numbers are in the table but should not be read as evidence.

**Reading individual countries.** A high factor says reported GDP grew faster than lights alone would suggest. Manipulation is one reason. Others are visible in the list, democracies included:

- output that makes little light: oil and gas, much of it offshore (Azerbaijan, Qatar, recently Guyana), finance and multinational accounting (Ireland, Luxembourg, Malta);
- lights held down for other reasons: Nigeria's cut in gas flaring, winter power rationing in Tajikistan and Uzbekistan, the move to LED street lights in rich countries, which the VIIRS sensor sees poorly;
- saturated city cores in the DMSP years (South Korea, Israel).

Fast electrification pushes the other way. Vietnam, Cambodia and Laos had light growth of 12 to 14% a year, so their raw factors sit near 1. They rise once income is accounted for, and Cambodia and Laos then cross the flag line.

For China the raw factor is 2.10 [1.90, 2.30] and the structure-adjusted factor 1.64. For comparison, a forensic study of China's national accounts (Chen, Chen, Hsieh and Song, 2019) put the overstatement at about 1.7 points a year for 2008 to 2016, smaller than the gap here. Lights are a coarse yardstick for one country.

## Caveats

- **Light data drive the size of eta.** Across Martinez's own light datasets eta runs from 0.18 to 0.68, and our rebuild lands at the top of that range. The sign and significance of the gradient are what replicate.
- **The VIIRS-based digital numbers drift.** Their median growth from 2014 to 2024 is 0.73 log points, about a doubling, and it is fastest in dim, poor countries (correlation with initial income -0.63). Year effects remove only the common part. True VIIRS radiance grew a median 0.40 log points over the same years. The two VIIRS products agree on decade-long growth across countries (0.72) but hardly on year-to-year changes (0.07). Chen et al.'s radiance matches the real VIIRS composites (their Version 1) almost exactly in 2015 (correlation 0.999).
- **Country factors are coarse.** The spread among free countries (residual SD 1.3 points a year) is as large as most of the gaps the factor is meant to detect. Treat a single country's number as a prompt to look closer, not as a measurement of manipulation.
- **Borders are fixed** at today's Natural Earth lines for all years. Sudan and South Sudan, and Serbia and Montenegro before 2006, follow WDI's back-cast series.
- **Income groups and regions** are the World Bank's 2026 classification.

## Differences from the original

| | Martinez (2022) | This rebuild |
|---|---|---|
| DMSP lights | raw annual composites, averaged across satellites | Li et al. (2020) intercalibrated series (raw composites now need a login) |
| Sample A size | 3,895 obs, 184 countries | 3,970 obs, 188 countries |
| Column 6 (FH electoral democracy) | included | skipped (not in public files) |
| Country estimates | binned scatter of country elasticities; long-run deflator from the FiW score | trend-growth inflation factor with a free-country benchmark |
| VIIRS years | Li et al. to 2018 in an appendix | Li et al. to 2024 and VIIRS radiance to 2024, judged on long differences |

## Reproduce

```bash
pip install -r requirements.txt
python run.py
```

`run.py` runs, in order: `fetch` (downloads), `zonal` (country light totals; the VIIRS radiance step unpacks 14 rasters of about 10 GB each, one at a time, into a temp folder set by `DICTATOR_LIGHTS_TMP`, and takes about an hour), `panel`, `replicate`, `robustness`, `countries`, `figures`, `report`. Steps can be run one at a time, for example `python run.py replicate countries`. Tests: `python -m pytest`.

| File | Does |
|---|---|
| `config.py` | paths, sources, Martinez's published numbers |
| `fetch.py` | downloads with resume and checksums |
| `zonal.py` | area-weighted country-year light totals |
| `panel.py` | merges lights, GDP vintages, Freedom House, V-Dem, controls |
| `models.py` | fixed-effects OLS with clustered errors, delta-method eta, country trends |
| `replicate.py` | Table 1 on samples A to E, within-country estimate, eta by year, sensor diagnostics |
| `robustness.py` | alternative explanations |
| `countries.py` | country inflation factors |
| `figures.py`, `report.py` | figures and Markdown tables |

## References

- Martinez, L. R. (2022). How Much Should We Trust the Dictator's GDP Growth Estimates? *Journal of Political Economy* 130(10), 2731-2769.
- Li, X., Zhou, Y., Zhao, M. and Zhao, X. (2020). A harmonized global nighttime light dataset 1992-2018. *Scientific Data* 7, 168.
- Chen, Z., Yu, B., et al. (2021). An extended time series (2000-2018) of global NPP-VIIRS-like nighttime light data from a cross-sensor calibration. *Earth System Science Data* 13, 889-906. Version 2: Chen, Z., Liao, L., Wang, C., Shi, K. and Yu, B. (2026), *Journal of Remote Sensing* 6, 0874.
- Henderson, J. V., Storeygard, A. and Weil, D. N. (2012). Measuring Economic Growth from Outer Space. *American Economic Review* 102(2), 994-1028.
- Chen, W., Chen, X., Hsieh, C.-T. and Song, Z. (2019). A Forensic Examination of China's National Accounts. *Brookings Papers on Economic Activity*, Spring 2019.
- Freedom House, Freedom in the World. V-Dem Institute, Varieties of Democracy, via Our World in Data.

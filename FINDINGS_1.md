# HEDIS Quality Measure Analysis — Findings

**Data Source:** 2025 CMS Medicare Advantage Star Ratings (Measure Data Table, published December 2024)
**Tools Used:** Python (Pandas), SQL, Tableau
**Scope:** 551 Medicare Advantage contracts (health plans) evaluated across 16 core HEDIS clinical measures (C01–C16)

---

## Project Overview

For this project, I analyzed Medicare Advantage Star Ratings data from CMS to identify underperforming health plans and uncover which HEDIS quality measures are most challenging across the industry.

The original CMS file contained 788 contracts and 47 columns, but it required significant cleaning before analysis. The dataset included title rows, non-standard file encoding, percentage values stored as text, and placeholders such as *"No data available"* and *"Plan too small to be measured"* mixed in with numeric values.

To prepare the data, I:

* Loaded and cleaned the CMS Measure Data file using Python.
* Converted percentage fields into numeric values.
* Treated non-reporting placeholders as missing values rather than zeros to avoid skewing results.
* Reshaped the dataset into a tidy format with one row per plan per measure.
* Calculated an average HEDIS score for each plan using only reported measures.
* Limited the analysis to plans reporting at least five measures to ensure fair comparisons.
* Identified underperforming plans as those falling within the bottom 25% of average HEDIS scores.
* Created Tableau visualizations to explore plan performance and measure-level trends.

---

## Key Findings

### Underperforming Plans

* The bottom-quartile cutoff was an average HEDIS score of **63%**.
* **138 health plans** were classified as underperforming.
* Many of the lowest-scoring plans were smaller or specialized contracts, including SNP-focused plans, which often report fewer measures and serve more targeted populations.

### Lowest-Performing HEDIS Measures Nationwide

| Measure                                         | Average Score |
| ----------------------------------------------- | ------------- |
| Osteoporosis Management in Women After Fracture | 42.8%         |
| Improving Bladder Control                       | 45.3%         |
| Monitoring Physical Activity                    | 49.7%         |
| Reducing the Risk of Falling                    | 56.9%         |
| Plan All-Cause Readmissions                     | 11.3%*        |

* **Important Note:** Plan All-Cause Readmissions is a rate-based measure where lower values indicate better performance. Unlike the other measures, it is not a quality percentage where higher is better. In a production environment, I would separate rate-based measures from percentage-based measures rather than combining them into a single average. For this analysis, I kept the measure visible and documented the limitation.

### Overall Takeaway

The analysis suggests that osteoporosis management, bladder control, fall prevention, and physical activity monitoring are the areas where Medicare Advantage plans consistently struggle the most. These measures would be strong candidates for quality improvement initiatives aimed at increasing Star Ratings performance.

---

## How I Would Describe This Project

"I analyzed public CMS Medicare Advantage Star Ratings data covering more than 550 health plans. Using Python and SQL, I cleaned and transformed the data, calculated plan-level HEDIS performance scores, identified the lowest-performing plans, and built a Tableau dashboard to visualize the results. One of the biggest challenges was handling CMS reporting inconsistencies, such as text placeholders mixed into numeric fields and measures where lower values indicate better performance."

---

## Limitations

* Averaging HEDIS measures is a simplification; CMS uses weighted methodologies when calculating Star Ratings.
* Plans reporting fewer than five measures were excluded to improve comparability.
* The analysis used publicly available contract-level data only and did not involve member-level or PHI data.

# User Guide: ACI Concrete Mix Design Calculator

**Design Standard:** ACI PRC-211.1-22  
**Standard Title:** Selecting Proportions for Normal-Density and High-Density Concrete

## 1. Introduction

The ACI Concrete Mix Design Calculator is a Python-based tool for calculating concrete mix proportions according to ACI PRC-211.1-22.

It calculates the required quantities of cement, water, fine aggregate, coarse aggregate, and admixtures for a given concrete volume.

The program helps users:
- Calculate the required average compressive strength.
- Determine water content and w/cm ratio.
- Calculate material quantities.
- Correct aggregate moisture.
- Adjust the mix using trial-batch results.
- Generate a PDF calculation report.

**Note:** The calculated mix is an initial trial mix. Laboratory testing and engineering approval are required before construction use.

## 2. Basic Terms

| Term | Meaning |
|---|---|
| f'c | Specified compressive strength |
| f'cr | Required average compressive strength |
| w/cm | Water-to-cementitious-material ratio |
| SCM | Supplementary Cementitious Material |
| Slump | Measure of fresh concrete workability |
| NMAS | Nominal Maximum Aggregate Size |
| SSD | Saturated Surface-Dry condition |
| FM | Fineness Modulus of sand |
| SG | Specific Gravity |
| Absorption | Water absorbed by aggregate |
| Moisture Content | Total water present in aggregate |
| Yield | Actual volume of concrete produced |

## 3. Required Input Data

Collect the following information before starting.

**Concrete Requirements**
- Specified compressive strength (f'c).
- Required slump.
- Nominal maximum aggregate size.
- Exposure conditions.
- Air-entrainment requirement.
- Total concrete volume.

**Material Properties**
- Cement specific gravity.
- SCM type, percentage, and specific gravity.
- Fine and coarse aggregate specific gravity.
- Aggregate absorption and moisture content.
- Sand fineness modulus.
- Coarse aggregate dry-rodded unit weight.
- Admixture properties, if used.

Use laboratory test reports and supplier data instead of estimated values.

## 4. Installation and Execution

Install the required packages:

```bash
pip install -r requirements.txt
```

Run the program:

```bash
python main.py
```

### Main Menu

```text
1. Start New Mix Design
2. Show Calculation Details
3. Trial Batch Adjustment
4. Exit
```

**Unit Systems:**
- SI: MPa, mm, kg/m³.
- Inch-Pound: psi, in., lb/yd³.

**Navigation:**
- B = Back to the previous section.
- R = Restart the current section.
- Enter = Accept the default value, when available.

## 5. Input Parameters

### 5.1 Compressive Strength

Enter the specified strength (f'c).

The program determines the required average strength (f'cr) using one of three methods:

1. Directly enter f'cr.
2. Use standard deviation from previous test results.
3. Use the ACI table when test data are unavailable.

### 5.2 Slump

Select the required slump based on the type of construction.

Typical slump ranges:
- Slipformed concrete: 25–100 mm.
- Mass concrete: 50–100 mm.
- Slabs and footings: 50–125 mm.
- Beams and columns: 75–125 mm.

### 5.3 Aggregate Size

Select an aggregate size available in the ACI tables.

For commonly available 20 mm aggregate, select 19 mm (3/4 in.) if appropriate.

### 5.4 Air Content

Choose whether the concrete is air-entrained or non-air-entrained.

Air entrainment is important for concrete exposed to freezing and thawing conditions.

### 5.5 Exposure Conditions

Select the applicable exposure classes:

- F: Freeze-thaw exposure.
- S: Sulfate exposure.
- W: Water exposure.
- C: Corrosion protection.

The program checks the applicable maximum w/cm and minimum strength requirements.

### 5.6 Cement and SCMs

Select the cement type and enter its specific gravity.

If SCMs are used, enter:
- Fly ash, slag, or silica fume percentage.
- Specific gravity.
- Fly ash classification, where applicable.

### 5.7 Aggregate Properties

Enter the SSD specific gravity, absorption, moisture content, and other required properties.

For fine aggregate, enter the fineness modulus.

For coarse aggregate, enter the dry-rodded unit weight.

### 5.8 Admixtures

If an admixture is used, enter its name, specific gravity, dosage, water content, and water-reduction value.

Use manufacturer data or verified laboratory results.

### 5.9 Laboratory Strength Curve

You can enter at least three laboratory trial results to establish a relationship between strength and w/cm.

The program uses this data when the required strength is outside the supported ACI table range or when laboratory-based proportioning is preferred.

## 6. Understanding the Results

The calculator provides four main result sections.

**1. Design Summary**
- f'c and f'cr.
- Slump and NMAS.
- Air content.
- Final w/cm.
- Paste volume.

**2. Material Quantities**

Shows the required quantities of cement, water, sand, stone, and SCMs per unit volume.

**3. Moisture Correction**

Shows wet aggregate weights and the actual water required at the mixer.

**4. Final Mix Proportion**

Shows the mix ratio and total material quantities for the required concrete volume.

**Important:** Use wet aggregate quantities and the corrected water-to-add value for actual batching.

## 7. Calculation Procedure

The program follows these main steps:

1. Calculate the required average strength (f'cr).
2. Determine air content.
3. Calculate mixing water.
4. Determine the governing w/cm ratio.
5. Calculate cementitious material content.
6. Determine coarse aggregate quantity.
7. Calculate absolute volumes.
8. Determine fine aggregate quantity.
9. Apply aggregate moisture corrections.
10. Calculate the final water-to-add quantity.

### Important Equations

**Cementitious Material:**

\[
cm=\frac{Water}{w/cm}
\]

**Absolute Volume:**

\[
V=\frac{Mass}{SG\times1000}
\]

**Wet Aggregate Weight:**

\[
W_{wet}=W_{SSD}
\left(\frac{1+MC/100}{1+A/100}\right)
\]

**Water to Add:**

\[
W_{add}=W_{design}-W_{free}
\]

## 8. Trial Batch Adjustment

A trial batch is necessary to verify the calculated mix.

Prepare a small batch and measure:
- Slump.
- Air content.
- Fresh density.
- Actual yield.
- Total mixing water.
- 28-day compressive strength, when available.

Select:

```text
3. Trial Batch Adjustment
```

Enter the measured results.

The program estimates mix adjustments based on the trial-batch results.

Repeat the process until the concrete meets the required performance.

## 9. PDF Report

The program generates a PDF report in the `output/` folder.

The report includes:
- Project information.
- Design inputs.
- Material quantities.
- Calculation details.
- Moisture corrections.
- Final mix proportions.
- Warnings and notes.
- Engineering approval section.

## 10. Troubleshooting

| Problem | Recommended Action |
|---|---|
| Strength below exposure requirement | Check f'c and exposure class. |
| Air entrainment required | Select air-entrained concrete. |
| SCM limit exceeded | Reduce SCM percentages. |
| Strength outside ACI table range | Enter laboratory strength data. |
| No room for fine aggregate | Check aggregate properties and absolute volumes. |
| Incorrect moisture correction | Verify moisture and absorption values. |
| PDF not generated | Install ReportLab. |

## 11. Limitations

- Based on ACI PRC-211.1-22 methodology.
- Does not support BS mix design methods.
- Uses the implemented ACI table ranges and equations.
- Lightweight and recycled aggregates are outside the intended scope.
- Some durability requirements require separate verification.
- Trial-batch testing is necessary.
- Cost and CO₂ calculations are not included.

Always check the applicable project specifications and ACI requirements.

## 12. Recommended Workflow

1. Collect material test data.
2. Define concrete design requirements.
3. Run `python main.py`.
4. Enter the required input values.
5. Review the calculation results.
6. Check warnings and notes.
7. Generate the PDF report.
8. Prepare a laboratory trial batch.
9. Adjust the mix based on test results.
10. Obtain engineering approval before production.

---

**Final Note**

This calculator helps users perform ACI-based concrete mix design quickly and systematically.

Always verify the calculated proportions through laboratory testing before using the mix in actual construction.

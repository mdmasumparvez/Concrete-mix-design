# ACI Concrete Mix Design Calculator

A Python-based terminal application for designing concrete mixes according to **ACI PRC-211.1-22 – Selecting Proportions for Normal-Density and High-Density Concrete**.

The program calculates concrete mix proportions, displays step-by-step calculations with ACI references, and generates professional PDF reports. It also includes a trial-batch adjustment feature.

> **New to concrete mix design?**
> Read the [User Guide](guide.md) for basic concepts, required data, input explanations, a worked example, and troubleshooting.

---

## Features

### Concrete Mix Design

- Required average compressive strength ((f'\_{cr})):
  - Without standard deviation data
  - With standard deviation and k-factor
  - User-defined value
- Exposure classes F, S, W, and C:
  - Maximum water-cementitious materials ratio (w/cm)
  - Minimum compressive strength
  - Air-content requirements
  - F3 supplementary cementitious material (SCM) limits
  - Sulfate-resistant cement checks
- Mixing water and air content (Tables 5.3.3 and 5.3.3.1).
- Water-cementitious materials ratio (Table 5.3.4).
- Cementitious material calculations, including fly ash, GGBS/slag, and silica fume.
- Coarse aggregate proportioning (Table 5.3.6).
- Fine aggregate calculation using the absolute-volume method.

### Additional Calculations

- Aggregate moisture correction and water to be added.
- Water contributed by liquid admixtures.
- Optional concrete temperature correction.
- Pavement adjustment (+10% coarse aggregate).
- High-density concrete oven-dry density check.
- Trial-batch adjustment (Section 5.3.10).

### User Interface and Reporting

- SI and inch-pound unit systems.
- Step-by-step calculations with equations, substituted values, and ACI references.
- Input validation and error handling.
- Back and restart navigation.
- Professional A4 PDF reports with project information, charts, warnings, calculation details, and an approval section.

**Supported units:**

| SI Units | Inch-Pound Units |
| -------- | ---------------- |
| MPa      | psi              |
| mm       | in.              |
| kg       | lb               |
| m³       | ft³ / yd³        |
| kg/m³    | lb/ft³           |

---

## Requirements

- Python 3.8 or newer
- pip

### Installation

Clone the repository:

```bash
git clone https://github.com/sakibzyx/ACI-Concrete-Mix-Design.git
cd ACI-Concrete-Mix-Design
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### Dependencies

| Package     | Purpose                           |
| ----------- | --------------------------------- |
| `reportlab` | Generates PDF reports             |
| `pillow`    | Supports ReportLab image handling |

**Note:** PDF generation is optional. If ReportLab is not installed, the calculations can still run, but PDF reports will not be generated.

### Optional Installation

Install the project as a Python package:

```bash
pip install .
```

This installs the `aci-mixdesign` command, if configured in `pyproject.toml`.

To build a standalone Windows executable:

```bash
pip install pyinstaller
pyinstaller --onefile main.py
```

---

## Run the Program

### Web visual calculator

Start the browser interface:

```bash
python web_app.py
```

Then open `http://127.0.0.1:8000`.

All inputs sit on one page and the mix updates as you type: key figures, volume bar, design and weigh-out
quantities, warnings, calculation steps, and trial-batch adjustment. Inputs are remembered in the browser,
Enter moves to the next field, and the result can be printed or copied to Excel.

Start the calculator:

```bash
python main.py
```

### Main Menu

```text
========================================
       ACI CONCRETE MIX DESIGN
========================================

1. Start New Mix Design
2. Show Calculation Details
3. Trial Batch Adjustment
4. Exit

Select an option:
```

### Navigation

The program supports simple navigation during data entry:

| Key     | Action                                   |
| ------- | ---------------------------------------- |
| `B`     | Return to the previous design section    |
| `R`     | Restart the current section              |
| `Enter` | Accept the default value, when available |

The navigation instructions appear once at the beginning of a new design.

---

## Output Files

All generated files are saved automatically in the `output/` directory.

| File                                      | Description                         |
| ----------------------------------------- | ----------------------------------- |
| `ACI_Mix_Design_Report_<date>_<time>.pdf` | Complete concrete mix design report |
| `ACI_Trial_Batch_Adjustment_*.pdf`        | Trial-batch adjustment report       |

### PDF Report Contents

The mix design report includes:

- Project information and design inputs
- Design summary
- Material quantities
- Aggregate moisture correction
- Final mix proportions
- Batch quantities
- Charts and warnings
- Step-by-step calculations with ACI references
- Approval section

---

## Project Structure

```text
ACI-Concrete-Mix-Design/
│
├── main.py
├── cli.py
├── report.py
├── report_pdf.py
├── models.py
├── validation.py
│
├── calculations/
│   ├── required_strength.py
│   ├── water_cement_ratio.py
│   ├── mixing_water.py
│   ├── air_content.py
│   ├── cementitious.py
│   ├── coarse_aggregate.py
│   ├── fine_aggregate.py
│   ├── absolute_volume.py
│   ├── moisture_correction.py
│   ├── exposure.py
│   ├── final_mix.py
│   ├── adjustments.py
│   └── units.py
│
├── data/
│   └── aci_tables.py
│
│
├── output/
│
├── requirements.txt
├── pyproject.toml
├── guide.md
└── README.md
```

---

## Calculation Methodology

The calculator follows the relevant procedures and tables of ACI PRC-211.1-22.

| Calculation                            | ACI Reference                                     |
| -------------------------------------- | ------------------------------------------------- |
| Required average strength ((f'\_{cr})) | Tables 4.7.4.1, 4.7.4.3, 4.7.4.4 (p. 10)          |
| Exposure requirements and SCM limits   | Tables 4.7.3a–d, 4.7.3.1, 4.7.3.2 (pp. 8–9)       |
| Mixing water and air content           | Tables 5.3.3, 5.3.3.1 (p. 15)                     |
| Water-cementitious materials ratio     | Table 5.3.4 (p. 16), Section 4.7.4.5              |
| Cementitious materials and SCMs        | Sections 5.3.5, 7.4                               |
| Coarse aggregate                       | Table 5.3.6 (p. 16)                               |
| Fine aggregate by absolute volume      | Sections 4.7.7, 5.3.7                             |
| Moisture correction                    | Equation 5.3.9.1 (p. 17), Sections 4.7.8, 5.3.3.1 |
| Trial-batch adjustment and yield       | Sections 4.7.9, 5.3.10 (pp. 13, 17)               |
| Paste volume and high-density concrete | Section 9.5 (p. 27), Appendix B.3 (p. 33)         |

*Page numbers refer to the printed pages of the source document.&#x20;*

---

## Assumptions and Limitations

The following limitations should be considered when using the calculator:

1. The source guide uses inch-pound units. SI values are converted from those values rather than taken from a separate SI-edition table.
2. Table 5.3.4 covers:
   - 2,000–7,000 psi for non-air-entrained concrete.
   - 2,000–6,000 psi for air-entrained concrete.

   A laboratory strength curve is required outside these ranges.
3. The w/cm ratio is truncated to 0.01.
4. The laboratory strength curve uses a semi-logarithmic least-squares fit because the guide does not provide a specific fitting equation.
5. The supported slump range is 1–7 in. Values between table bands (2–3 in. and 4–5 in.) are interpolated with a warning.
6. Aggregate size must match an available ACI table size: 9.5, 12.5, 19, 25, 37.5, 50, or 75 mm.
7. Fineness modulus is interpolated between 2.40 and 3.00. Extrapolation is limited to 0.20 beyond this range.
8. No numerical water adjustment is applied for silica fume because the guide does not provide one.
9. The slag-related water reduction in Table 5.3.3.1 conflicts with Section 7.3.2; the program displays a warning.
10. Additional ACI 301-20 requirements for F3, W1, and W2, alkali-aggregate reaction, lightweight aggregate, and recycled aggregate are not covered.

**Important:** The calculated proportions represent a first trial mix. Final proportions must be confirmed through laboratory trial batches following ASTM C192 and reviewed by a qualified engineer before use in construction.

---

## Disclaimer

This software is developed based on ACI PRC-211.1-22. It is intended as an engineering calculation and educational tool, not as a replacement for professional engineering judgment.

Users are responsible for verifying input data, calculation results, project specifications, and compliance with applicable codes and standards before using the mix proportions in practice.

---

## Author

**Md Sakibul Hasan**
B.Sc. in Civil Engineering
Dhaka University of Engineering & Technology (DUET)

**Email:** [2301094@student.duet.ac.bd](mailto:2301094@student.duet.ac.bd)

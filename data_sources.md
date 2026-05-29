# data_sources.md — Clinical Data Sources

This document describes where each piece of clinical knowledge in the seed data was sourced from.

## Sepsis Protocol (N-M08, N-M02)

- **Source:** Surviving Sepsis Campaign (SSC) International Guidelines 2021
  - URL: https://www.sccm.org/SurvivingSepsisCampaign/Guidelines
- **Specific content:** Lactate measurement timing, crystalloid fluid recommendation (30mL/kg),
  vasopressor threshold (MAP <65 mmHg), blood culture before antibiotics
- **Update rationale:** SSC 2025 tightened lactate window from 3 hours → 1 hour based on
  evidence from multicenter ICU outcome studies

## Warfarin-NSAID Interaction (N-G01, N-G01-ORIG)

- **Source:** FDA Drug Safety Communication — Warfarin interactions
  - URL: https://www.fda.gov/drugs/drug-safety-and-availability/drug-interactions-warfarin
- **Additional:** British National Formulary (BNF) — Warfarin + NSAIDs interaction
- **Clinical basis:** GI bleed risk from combined antiplatelet/anticoagulant effect

## DVT Prophylaxis — TKR/THR (N-O06)

- **Source:** American Academy of Orthopaedic Surgeons (AAOS) Clinical Practice Guidelines
  - URL: https://www.aaos.org/globalassets/quality-and-practice-resources/vte/vte-cpg.pdf
- **Specific content:** Enoxaparin 40mg SC, 14-day TKR / 28-day THR duration

## Post-TKR Pain Management (N-O02)

- **Source:** NICE Guideline NG193 — Perioperative care in adults
  - URL: https://www.nice.org.uk/guidance/ng180
- **Content:** Paracetamol first-line, Tramadol escalation, NSAID avoidance

## Diabetic Fasting Protocol (N-M01)

- **Source:** Diabetes UK — Safe use of insulin during Ramadan and religious fasting
  - URL: https://www.diabetes.org.uk/professionals/position-statements-reports/insulin-fasting
- **Additional:** Indian Council of Medical Research (ICMR) Diabetes Guidelines 2023

## DVT Post-TKR 48-Hour Rule (N-O03)

- **Source:** Clinical incident data — generalized from published case studies
  - Reference: BMJ Case Reports — Early discharge post-TKR and DVT risk
- **Note:** This is a fictional hospital policy based on real clinical guidance, not a specific published case

## Insulin Sliding Scale Concern (N-M03)

- **Source:** American Diabetes Association (ADA) Standards of Care 2024
  - URL: https://diabetesjournals.org/care/issue/47/Supplement_1
- **Content:** Sliding scale alone is inadequate for inpatient glycemic management

## Blood Transfusion Two-Person Verification (N-G02)

- **Source:** WHO — Safe Blood Transfusion: Guidance for national blood programmes
  - URL: https://www.who.int/publications/i/item/9789241548519
- **Additional:** NABH (National Accreditation Board for Hospitals, India) standards

## Patient Rajan Data (N-O13, N-O14)

- **Note:** Entirely fictional patient. Created specifically for assessment demo purposes.
  No real patient data used.

## Sepsis Mortality Statistics (N-DRV-05)

- **Source:** Indian Council of Medical Research (ICMR) — Sepsis in Indian ICUs
  - Reference: Indian Journal of Critical Care Medicine, 2023
- **Content:** 18-22% mortality range is consistent with published Indian ICU data

---

*All clinical data in the seed database is either sourced from publicly available medical
guidelines or is fictional, created for demonstration purposes only. This system does not
contain real patient data.*

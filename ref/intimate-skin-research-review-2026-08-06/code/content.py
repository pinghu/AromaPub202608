# -*- coding: utf-8 -*-
"""
Shared content module for the review:
"Researching the Intimate Skin Frontier: Approaches, Enabling Technologies,
Limitations, and Future Directions — A Critical Review"

This module is the single source of truth consumed by both the HTML and DOCX
report builders. Content is organised as structured data so the two renderers
stay in sync. Inline citations use [n] markers keyed to REFERENCES order.

Compiled: 2026-08-06 via automated literature search; anchor primary sources
(vagina-on-chip, LACTIN-V NEJM trial, JAMA laser RCT, tampon-metals study)
were individually verified.
"""

META = {
    "title": "Researching the Intimate Skin Frontier",
    "subtitle": ("Approaches, Enabling Technologies, Limitations, and Future "
                 "Directions — A Critical Review"),
    "author": "Prepared as an expert field review",
    "date": "6 August 2026",
    "keywords": ["vulvar skin", "vaginal microbiome", "genital skin barrier",
                 "organ-on-chip", "live biotherapeutics", "intimate care",
                 "genitourinary syndrome of menopause", "non-invasive imaging"],
    "scope_note": ("\u201cIntimate skin\u201d here denotes the ano-genital "
                   "interface \u2014 vulva, vaginal introitus, penis and "
                   "foreskin, scrotum, perineum, perianal and groin skin \u2014 "
                   "and the mucocutaneous transition zones that join keratinised "
                   "skin to non-keratinised mucosa."),
}

# ---------------------------------------------------------------------------
# ABSTRACT
# ---------------------------------------------------------------------------
ABSTRACT = (
    "Intimate (ano-genital) skin is anatomically, immunologically and "
    "microbiologically distinct from the rest of the integument, yet it has "
    "been chronically under-researched relative to its clinical and consumer "
    "importance. This review maps the contemporary research toolkit \u2014 "
    "non-invasive biophysical measurement, in vivo optical imaging, molecular "
    "and microbiome omics, advanced in vitro/microphysiological models, and "
    "patient-centred clinical methods \u2014 and appraises the technologies now "
    "accelerating the field: strain-resolved metagenomics, the vagina- and "
    "cervix-on-chip, live biotherapeutic products, multi-omics with machine "
    "learning, and targeted product-safety chemistry. Progress is real but "
    "uneven. The evidence base is fragmented by the absence of standardised "
    "measurement protocols for a uniquely confounded body site, by in vitro "
    "models that still omit the immune, hormonal and neural axes, by cohorts "
    "that under-represent men, post-menopausal, gender-diverse and non-Western "
    "populations, and by structural under-funding and the regulatory grey zone "
    "of \u201ccosmetic\u201d intimate products. We are critical where hype has "
    "outrun data \u2014 notably energy-based \u201cvaginal rejuvenation,\u201d "
    "where a sham-controlled trial showed no benefit, and manufacturer-"
    "sponsored hygiene studies. We close with a concrete roadmap and a "
    "personal vision: a standardisation consortium and open reference-value "
    "atlas, integrated microphysiological + multi-omic platforms, inclusive "
    "cohorts spanning sex/age/gender/geography, microbiome-based precision "
    "care, and modernised regulation \u2014 the ingredients needed to turn a "
    "neglected niche into a rigorous discipline."
)

# ---------------------------------------------------------------------------
# SECTIONS
# Each section: id, title, and a list of blocks.
# Block types: 'p' (paragraph, str), 'h' (subheading, str),
#              'ul' (bullet list, list[str]), 'ol' (numbered list, list[str]),
#              'table' (dict: headers, rows), 'callout' (dict: kind, text)
# ---------------------------------------------------------------------------

SECTIONS = [
    {
        "id": "intro",
        "title": "1. Introduction and Scope",
        "blocks": [
            {"t": "p", "v": (
                "Few regions of the human body combine such high clinical "
                "burden, such intense consumer-product activity, and such thin "
                "scientific evidence as intimate skin. The vulva and vaginal "
                "introitus, the penis and foreskin, the perineum and perianal "
                "skin are the sites of common inflammatory dermatoses, "
                "sexually transmitted and opportunistic infection, chronic "
                "pain syndromes, malignancy, and age-related change \u2014 and "
                "simultaneously the target of a multi-billion-dollar market in "
                "washes, wipes, depilation, moisturisers, lubricants, "
                "absorbent hygiene and \u2018rejuvenation\u2019 devices. The "
                "mismatch between how much these tissues matter and how little "
                "rigorous data exist is the central tension this review "
                "examines.")},
            {"t": "p", "v": META["scope_note"]},
            {"t": "p", "v": (
                "Two framing facts recur throughout. First, intimate skin is "
                "not simply \u2018skin in a warm place\u2019: it has a thinner, "
                "less cornified barrier, higher hydration and surface pH, "
                "dense occlusion, a hormone-responsive epithelium, and a "
                "microbiome that grades from skin-like at the labia to "
                "Lactobacillus-dominated in the vagina [10,11,8]. Second, the "
                "field is structurally under-resourced: an estimated ~1\u20135% "
                "of global health R&D targets conditions specific to women, and "
                "ano-genital complaints sit within the most stigmatised, "
                "least-funded corner of that already small slice [31,32,33]. "
                "Any honest review must therefore weigh not only what is known "
                "but why so little is, and be sceptical of claims that outpace "
                "their evidence.")},
            {"t": "callout", "v": {"kind": "info", "text": (
                "Reading guide: Sections 2\u20133 establish why intimate skin "
                "needs its own methods; Section 4 catalogues those methods; "
                "Section 5 covers what is genuinely new; Section 6 is a "
                "critical appraisal of limitations; Sections 7\u20138 propose "
                "how to close the gaps, including the author's vision.")}},
        ],
    },
    {
        "id": "biology",
        "title": "2. Why Intimate Skin Demands Its Own Science",
        "blocks": [
            {"t": "p", "v": (
                "The rationale for a dedicated research programme rests on "
                "measurable differences from reference (e.g. volar forearm) "
                "skin. These differences are not cosmetic \u2014 they change "
                "how the tissue absorbs actives, reacts to irritants, hosts "
                "microbes, and ages.")},
            {"t": "h", "v": "2.1 A weaker, wetter, less acidic barrier"},
            {"t": "p", "v": (
                "Vulvar skin shows higher baseline transepidermal water loss "
                "(TEWL) and higher hydration than forearm or thigh, a thinner "
                "and less densely cornified stratum corneum, and a surface pH "
                "that is closer to neutral (roughly 4.7\u20136.1 across "
                "sub-sites versus ~4.5\u20135.5 elsewhere) [11,12,13]. "
                "Classic tape-stripping experiments show the vulvar barrier is "
                "disrupted more readily yet can recover briskly, consistent "
                "with high epidermal turnover under occlusion [12]. The "
                "practical corollary, demonstrated experimentally by Farage and "
                "Maibach, is enhanced percutaneous penetration and irritant "
                "susceptibility \u2014 meaning safety data generated on the arm "
                "cannot be assumed to transfer to the vulva [11].")},
            {"t": "h", "v": "2.2 A hormone-responsive, mucocutaneous continuum"},
            {"t": "p", "v": (
                "Unlike most skin, the intimate epithelium remodels across the "
                "menstrual cycle, pregnancy, and \u2014 dramatically \u2014 the "
                "menopause transition, when oestrogen withdrawal thins the "
                "epithelium, reduces glycogen and lubrication, and shifts the "
                "microbiome, producing the genitourinary syndrome of menopause "
                "(GSM) [20,37]. Any measurement is therefore a snapshot of a "
                "moving hormonal target, a confounder that non-genital "
                "dermatology rarely contends with.")},
            {"t": "h", "v": "2.3 Two overlapping microbiomes, not one"},
            {"t": "p", "v": (
                "The vaginal microbiome is now canonically described by "
                "community state types (CSTs): Lactobacillus-dominated states "
                "(L. crispatus, L. gasseri, L. iners, L. jensenii) and the "
                "diverse, anaerobe-rich CST IV linked to bacterial vaginosis "
                "and downstream risks [1]. The vulvar and perineal skin "
                "surface is a distinct, more diverse habitat, blending skin "
                "genera (Corynebacterium, Staphylococcus) with vaginal and "
                "faecal taxa \u2014 a spatial gradient too often collapsed into "
                "a single \u2018intimate microbiome\u2019 [8,9,34,35]. "
                "Recognising these as separate but coupled ecosystems is a "
                "prerequisite for good study design.")},
            {"t": "table", "v": {
                "caption": ("Table 1. Representative biophysical and ecological "
                            "contrasts (directional, synthesised from "
                            "[1,8,11,12,13])."),
                "headers": ["Property", "Reference skin (forearm)",
                            "Vulva / introitus", "Research implication"],
                "rows": [
                    ["Stratum corneum", "Thick, densely cornified",
                     "Thinner, hydrated, occluded",
                     "Higher penetration; arm data not transferable"],
                    ["Baseline TEWL", "Lower", "Higher",
                     "Barrier tests need site-specific baselines"],
                    ["Surface pH", "~4.5\u20135.5", "~4.7\u20136.1 (sub-site)",
                     "pH-dependent irritation & microbiome effects"],
                    ["Hormone sensitivity", "Low",
                     "High (cycle, pregnancy, menopause)",
                     "Timing/menopausal status must be controlled"],
                    ["Microbiome", "Skin commensals",
                     "Skin\u2192vaginal gradient; CST framework",
                     "Sample site & method determine the answer"],
                ]}},
        ],
    },
    {
        "id": "approaches",
        "title": "3. The Contemporary Research Toolkit",
        "blocks": [
            {"t": "p", "v": (
                "Modern intimate-skin research draws on five complementary "
                "method families. No single technique is sufficient; the "
                "strongest studies triangulate biophysics, imaging, molecular "
                "profiling and clinical outcomes.")},
            {"t": "h", "v": "3.1 Non-invasive biophysical measurement"},
            {"t": "p", "v": (
                "Bioengineering probes quantify barrier and surface state "
                "without a biopsy: TEWL (open/closed-chamber evaporimetry) for "
                "barrier integrity; corneometry/capacitance for hydration; "
                "cutometry for elasticity; colorimetry for erythema/pigment; "
                "sebumetry; and, increasingly, electrical impedance "
                "spectroscopy, which correlates with TEWL and corneometry in "
                "barrier-disruption models [12,13]. These are the workhorses of "
                "product-safety and efficacy testing, but on intimate sites "
                "they are heavily confounded by occlusion, sweat, urine, "
                "discharge, cycle phase and hygiene \u2014 demanding "
                "acclimatisation, matched comparison sites and strict "
                "standardisation that the literature often lacks.")},
            {"t": "h", "v": "3.2 In vivo optical imaging"},
            {"t": "p", "v": (
                "Reflectance confocal microscopy (RCM) delivers cellular-"
                "resolution \u2018virtual biopsy\u2019 of the superficial "
                "epithelium (~200\u2013250 \u00b5m) and can distinguish vulvar "
                "intraepithelial neoplasia and lichen sclerosus features, "
                "reducing repeat biopsies of a sensitive site [14,15]. Optical "
                "coherence tomography (OCT) trades cellular detail for depth "
                "(1\u20132 mm); line-field confocal OCT (LC-OCT) fuses both and, "
                "with RCM, improves non-invasive assessment of penile and "
                "vulvar intraepithelial neoplasia against histology [16,17]. "
                "High-frequency ultrasound and dermoscopy complete the imaging "
                "shelf. The limiting factors are cost, shallow depth, a steep "
                "interpretive learning curve, and a thin evidence base specific "
                "to genital sites.")},
            {"t": "h", "v": "3.3 Sampling and molecular omics"},
            {"t": "p", "v": (
                "Minimally invasive sampling \u2014 stratum-corneum tape "
                "stripping, swabs, cyto-brushes, sebum collection \u2014 feeds "
                "proteomic, lipidomic and metabolomic readouts, while swabs "
                "feed microbiome sequencing. The microbiome field has moved "
                "from 16S rRNA amplicon surveys (genus-level, primer-biased, "
                "poor at separating L. crispatus from L. iners, no functional "
                "content) toward shotgun metagenomics, curated gene catalogues "
                "such as VIRGO, nearest-centroid CST classifiers (VALENCIA), "
                "and metagenomic CSTs that add functional resolution "
                "[2,3,4,39,40]. This is arguably the single biggest "
                "methodological upgrade of the last decade.")},
            {"t": "h", "v": "3.4 In vitro, ex vivo and microphysiological models"},
            {"t": "p", "v": (
                "Reconstructed human vaginal-ectocervical tissue (e.g. "
                "organotypic EpiVaginal cultures) has long supported irritation "
                "and microbicide testing without animals [36]. The frontier is "
                "microphysiological: the vagina-on-a-chip sustains primary "
                "human epithelium and stroma under flow with a living, "
                "optionally dysbiotic microbiome, and cervix chips add mucus, "
                "hormone cycling and innate-immune readouts [5]. Ex vivo human "
                "explants and emerging organoids fill the gap between "
                "monolayers and tissue, though full mucosal complexity remains "
                "elusive.")},
            {"t": "h", "v": "3.5 Clinical and patient-centred methods"},
            {"t": "p", "v": (
                "Diagnostic patch testing (adapted for occluded sites), "
                "quantitative sensory testing for vulvodynia, validated "
                "patient-reported outcome measures, sensory panels, and "
                "epidemiological survey work anchor the toolkit to lived "
                "experience [24,25,26,38]. These methods are indispensable but "
                "vulnerable to recall bias, stigma-driven under-reporting, and "
                "non-standardised instruments.")},
            {"t": "table", "v": {
                "caption": "Table 2. Method families at a glance.",
                "headers": ["Family", "Representative tools", "Reads out",
                            "Chief limitation on intimate sites"],
                "rows": [
                    ["Biophysics", "TEWL, corneometry, pH, impedance",
                     "Barrier, hydration, surface chemistry",
                     "Occlusion/fluids/cycle confounding; no standards"],
                    ["Imaging", "RCM, OCT/LC-OCT, HFUS",
                     "Micro-anatomy, lesion architecture",
                     "Shallow depth/cost; sparse genital validation"],
                    ["Omics", "16S, shotgun metagenomics, metabolomics",
                     "Microbial + molecular profile",
                     "Primer/DB bias; cross-sectional; batch effects"],
                    ["MPS / in vitro", "Organ-chip, organoids, explants",
                     "Mechanistic host\u2013microbe\u2013drug",
                     "Missing immune/hormonal/neural axes; low throughput"],
                    ["Clinical / PRO", "Patch test, QST, PROMs, surveys",
                     "Symptoms, sensitisation, function",
                     "Recall/stigma bias; instrument heterogeneity"],
                ]}},
        ],
    },
    {
        "id": "progress",
        "title": "4. New Progress and the Technologies That Enable It",
        "blocks": [
            {"t": "p", "v": (
                "Five converging advances explain why the field is moving now. "
                "Each is enabled by a concrete technology becoming cheaper, "
                "more resolved, or newly available.")},
            {"t": "h", "v": "4.1 Microphysiological systems: the vagina- and cervix-on-chip"},
            {"t": "p", "v": (
                "The landmark demonstration is a human vagina-on-a-chip that "
                "co-cultures primary vaginal epithelium with stromal "
                "fibroblasts under physiological flow and oxygen gradients, and "
                "sustains defined human microbial consortia \u2014 optimal "
                "L. crispatus communities maintain a low-pH, low-inflammation "
                "state, whereas non-optimal (e.g. Gardnerella-containing) "
                "consortia raise pH, injure the epithelium and drive "
                "inflammatory cytokines [5]. Enabling technology: microfluidic "
                "two-channel PDMS organ chips (Emulate) with tunable "
                "extracellular-matrix coatings and real-time barrier sensing. "
                "This is the first platform to make host\u2013microbiome "
                "causality experimentally tractable for the human vagina, and "
                "it is already being used to screen live biotherapeutics.")},
            {"t": "h", "v": "4.2 Strain-resolved, functional microbiome analysis"},
            {"t": "p", "v": (
                "Shotgun metagenomics plus the VIRGO gene catalogue and "
                "VALENCIA classifier moved the field from \u2018which genus is "
                "present\u2019 to \u2018which strain, doing what\u2019, revealing "
                "extensive within-community intraspecies diversity and "
                "enabling metagenomic CSTs that couple composition to function "
                "[2,3,4]. Enabling technology: cheap high-throughput and "
                "single-molecule long-read sequencing, plus curated reference "
                "databases. On the vulvar surface, shotgun profiling now links "
                "specific taxa and metabolic pathways (e.g. amino-acid "
                "metabolism) to ageing and disease such as lichen sclerosus "
                "[9].")},
            {"t": "h", "v": "4.3 Live biotherapeutic products and microbiome engineering"},
            {"t": "p", "v": (
                "The proof-of-concept is LACTIN-V (Lactobacillus crispatus "
                "CTV-05): in a 228-woman, double-blind, placebo-controlled "
                "phase 2b trial, BV recurrence at week 12 was 30% with "
                "LACTIN-V versus 45% with placebo (risk ratio 0.66), with "
                "engraftment in ~79% of users [6]; follow-on work shows "
                "sustained dampening of genital inflammation, relevant to HIV "
                "risk [7]. Enabling technology: defined single-strain live "
                "biotherapeutics manufactured to drug-grade standards, plus "
                "metagenomic engraftment tracking. It is the clearest signal "
                "yet that the intimate microbiome is a modifiable therapeutic "
                "target \u2014 while also showing the ceiling of current "
                "approaches (most benefit is partial and baseline-dependent).")},
            {"t": "h", "v": "4.4 Multi-omics fused with machine learning"},
            {"t": "p", "v": (
                "Integrating metagenomic, metabolomic, transcriptomic and "
                "imaging data with machine learning is beginning to yield "
                "microbiome-based biomarkers and image classifiers for "
                "cervical/vulvar disease, with explainable-AI methods added for "
                "clinical trust [29,30]. Enabling technology: scalable compute, "
                "deep-learning frameworks suited to sparse high-dimensional "
                "microbiome data, and larger (if still imperfect) reference "
                "cohorts. The promise is precision risk-stratification; the "
                "peril, discussed below, is bias amplification from "
                "non-representative training data.")},
            {"t": "h", "v": "4.5 Analytical chemistry for product safety"},
            {"t": "p", "v": (
                "High-sensitivity analytical chemistry has turned a diffuse "
                "consumer worry into measurable exposure science: total-"
                "fluorine/PFAS screening has flagged intentional "
                "\u2018forever chemical\u2019 use in a subset of period "
                "underwear and reusable pads, and a 2024 study measured 16 "
                "metals \u2014 including lead and arsenic \u2014 in tampons "
                "across brands, prompting an FDA investigation [22,23]. "
                "Enabling technology: ICP-MS metal panels and fluorine mass "
                "balance applied to intimate products, over a mucosa with "
                "higher absorptive potential than keratinised skin. This "
                "reframes \u2018intimate care\u2019 as an exposure-science "
                "problem, not only a dermatological one.")},
            {"t": "callout", "v": {"kind": "success", "text": (
                "Bottom line on progress: the decisive enablers are (i) "
                "organ-chips that make causal host\u2013microbe experiments "
                "possible, (ii) sequencing cheap and long enough for strain- "
                "and function-level resolution, (iii) drug-grade live bacteria, "
                "(iv) ML that can exploit multi-omic data, and (v) trace "
                "analytical chemistry for exposure. Together they move the "
                "field from description toward mechanism and intervention.")}},
        ],
    },
    {
        "id": "limitations",
        "title": "5. Critical Appraisal: Limitations and Gaps",
        "blocks": [
            {"t": "p", "v": (
                "Enthusiasm must be disciplined. The same literature that "
                "shows genuine progress also reveals systematic weaknesses. I "
                "group them into five categories.")},
            {"t": "h", "v": "5.1 Methodological: no standards for a maximally confounded site"},
            {"t": "p", "v": (
                "There is no widely adopted, intimate-site-specific standard "
                "for TEWL, pH or hydration measurement analogous to the EEMCO "
                "guidance used elsewhere. Occlusion, sweat, urine, discharge, "
                "menstrual-cycle phase, recent intercourse and hygiene all move "
                "the readings, yet many studies under-report these covariates "
                "or omit matched comparison sites [12,13]. The result is poor "
                "comparability across laboratories and a literature that is "
                "hard to meta-analyse.")},
            {"t": "h", "v": "5.2 Model fidelity: elegant systems, missing axes"},
            {"t": "p", "v": (
                "Organ-chips and organoids are transformative but partial: "
                "current vagina chips are typically single-donor, low-"
                "throughput, and \u2014 crucially \u2014 lack resident immune "
                "cells, systemic hormones, innervation and the full anaerobic "
                "microbial ecology, so inflammatory and neuro-sensory endpoints "
                "are only partially modelled [5]. Reconstructed epithelia share "
                "these gaps [36]. These platforms answer mechanistic questions "
                "they were designed for; over-extrapolating them to whole-"
                "person outcomes is a real risk.")},
            {"t": "h", "v": "5.3 Representation: whose intimate skin is studied?"},
            {"t": "p", "v": (
                "The evidence skews to reproductive-age, often White, often "
                "Western women. Men\u2019s genital skin, post-menopausal and "
                "peri-pubertal tissue, transgender and gender-diverse "
                "anatomies (including neovaginal and post-surgical skin), and "
                "Global-South populations are markedly under-represented "
                "[33,34]. Even the CST framework was largely built on "
                "reproductive-age cohorts, and the role of L. iners remains "
                "ambiguous [1]. Findings therefore may not generalise, and "
                "ML models trained on such data risk encoding the bias.")},
            {"t": "h", "v": "5.4 Structural: funding, stigma and the regulatory grey zone"},
            {"t": "p", "v": (
                "Only a small fraction of health R&D addresses female-specific "
                "conditions, and ano-genital topics are among the most "
                "stigmatised and least funded; the macro-cost of this gap is "
                "estimated in the hundreds of billions of dollars annually "
                "[31,32,33]. Compounding this, most intimate washes, wipes and "
                "lubricants are regulated as cosmetics, not drugs \u2014 rarely "
                "subject to long-term, independent testing for barrier, "
                "microbiome or mucosal safety, and often evaluated in short, "
                "manufacturer-sponsored studies [25,26,28].")},
            {"t": "h", "v": "5.5 Reproducibility and evidence quality"},
            {"t": "p", "v": (
                "Small single-centre cohorts, cross-sectional microbiome "
                "snapshots, sponsor conflicts, batch effects and publication "
                "bias recur across the field. The cautionary exemplar is "
                "energy-based \u2018vaginal rejuvenation\u2019: buoyed by "
                "uncontrolled before-after series, fractional CO\u2082 laser "
                "was widely marketed for GSM, yet a double-blind, sham-"
                "controlled randomised trial found no benefit over sham at 12 "
                "months [18], and the FDA warned against these devices for such "
                "indications after reports of burns and scarring [19]. The "
                "lesson generalises: on intimate skin, the placebo response is "
                "large and uncontrolled data mislead.")},
            {"t": "callout", "v": {"kind": "warn", "text": (
                "Critical red flags to watch when reading this literature: "
                "(1) before-after series with no sham/placebo arm; "
                "(2) manufacturer funding without independent replication; "
                "(3) forearm safety data extrapolated to the vulva; "
                "(4) 16S-only microbiome claims presented as functional; "
                "(5) cohorts silent on menopausal status, ethnicity or sex "
                "diversity.")}},
        ],
    },
    {
        "id": "gaps",
        "title": "6. Addressing the Gaps: A Research Roadmap",
        "blocks": [
            {"t": "p", "v": (
                "The gaps are tractable. A credible decade-long programme would "
                "advance six workstreams in parallel.")},
            {"t": "ol", "v": [
                ("Standardisation and open reference values. Convene a "
                 "consortium to publish intimate-site protocols (probe, "
                 "acclimatisation, covariate capture) and an open, "
                 "demographically stratified atlas of normal TEWL, pH, "
                 "hydration and microbiome values \u2014 the missing baseline "
                 "that would make studies comparable [12,13]."),
                ("Integrated microphysiological + multi-omic platforms. Add "
                 "immune cells, hormone cycling, innervation surrogates and "
                 "richer anaerobic communities to vagina/vulva/penis chips, and "
                 "pair them with matched in vivo multi-omics to validate "
                 "mechanism-to-outcome links [5,9]."),
                ("Inclusive cohorts by design. Prospectively enrol across sex, "
                 "age (including peri-puberty and post-menopause), gender "
                 "identity and surgical status, ethnicity and geography, with "
                 "pre-registered analysis to curb bias in both biology and ML "
                 "[30,33,34]."),
                ("Microbiome-based precision care. Move beyond single-strain "
                 "products toward rationally designed consortia, prebiotic/"
                 "postbiotic support and engraftment-predictive biomarkers, "
                 "tested in sham-controlled trials with mechanistic endpoints "
                 "[4,6,7]."),
                ("Exposure-science-grade product regulation. Require "
                 "standardised mucosal-safety, barrier and microbiome testing "
                 "and ingredient transparency (PFAS, metals, phthalates, "
                 "fragrance) for intimate products, closing the cosmetic "
                 "loophole [22,23,28]."),
                ("The neuro-immune-microbiome axis. Fund mechanistic work on "
                 "chronic pain (vulvodynia) and inflammatory dermatoses that "
                 "integrates quantitative sensory testing, local immunology and "
                 "microbiome, an area starved of both models and money "
                 "[38]."),
            ]},
            {"t": "h", "v": "What might come next (5\u201310 year horizon)"},
            {"t": "ul", "v": [
                ("At-home and wearable intimate-skin sensing (pH, moisture, "
                 "biomarker-releasing menstrual and incontinence products) "
                 "generating longitudinal, real-world data."),
                ("Clinically validated non-invasive imaging (RCM/LC-OCT) with "
                 "AI triage that reduces genital biopsies [15,16,17]."),
                ("Living \u2018intimate-tissue avatars\u2019 (multi-organ chips "
                 "linking vaginal, cervical, bladder and skin compartments) for "
                 "personalised product and drug testing [5]."),
                ("Regulated microbiome therapeutics and, cautiously evaluated, "
                 "vaginal microbiome transplantation for refractory dysbiosis "
                 "[6,7]."),
                ("Sex- and gender-inclusive reference atlases that finally "
                 "include men, menopause and gender-diverse anatomies "
                 "[33,34,35]."),
            ]},
        ],
    },
    {
        "id": "vision",
        "title": "7. Author's Vision: From Neglected Niche to Rigorous Discipline",
        "blocks": [
            {"t": "p", "v": (
                "My contention is that intimate-skin science does not primarily "
                "need one more clever assay \u2014 it needs the connective "
                "tissue of a mature discipline: shared standards, shared data, "
                "inclusive cohorts, and a regulatory environment that treats "
                "these tissues as seriously as it treats the face or the gut. "
                "The technologies described in Section 4 are, in my view, "
                "already sufficient to generate transformative knowledge; the "
                "binding constraint is coordination and will, not capability.")},
            {"t": "p", "v": (
                "Concretely, I would prioritise three moves. First, an open "
                "\u2018Intimate Skin & Mucosa Atlas\u2019 \u2014 a FAIR, "
                "consented, multi-omic and biophysical reference spanning the "
                "ano-genital gradient across sexes, ages, gender identities and "
                "populations \u2014 because a field without agreed normal values "
                "cannot define disease. Second, mechanistic honesty: pair every "
                "organ-chip or ML claim with the in vivo validation and the "
                "sham-controlled trial it actually requires, and retire "
                "before-after marketing science. Third, de-stigmatisation as "
                "method, not afterthought \u2014 co-designing studies with "
                "patients and communities to overcome the recruitment and "
                "reporting barriers that have kept this field small.")},
            {"t": "p", "v": (
                "If the last decade was about proving that intimate tissues can "
                "be studied with the same rigour as any other organ \u2014 the "
                "vagina-chip and strain-resolved metagenomics settled that "
                "\u2014 the next decade should be about proving it at scale, "
                "inclusively, and translating it into safe products and "
                "precise therapies. That is an achievable, and overdue, "
                "ambition.")},
        ],
    },
    {
        "id": "conclusion",
        "title": "8. Conclusion",
        "blocks": [
            {"t": "p", "v": (
                "Intimate skin sits at a genuine inflection point. A distinct "
                "biology \u2014 weaker barrier, hormone sensitivity, dual "
                "microbiomes \u2014 now meets a toolkit powerful enough to probe "
                "it: non-invasive biophysics and imaging, strain-resolved "
                "omics, microphysiological models, live biotherapeutics and "
                "exposure-grade chemistry. Yet progress is throttled by absent "
                "standards, partial models, unrepresentative cohorts, "
                "structural under-funding and a permissive regulatory grey "
                "zone, and it is periodically discredited by hype that outruns "
                "evidence. The path forward is not mysterious: standardise, "
                "integrate, include, regulate, and validate. Do those five "
                "things and a long-neglected niche becomes a rigorous, "
                "clinically consequential discipline.")},
        ],
    },
    {
        "id": "methods",
        "title": "Appendix A. How This Review Was Produced (Transparency Note)",
        "blocks": [
            {"t": "p", "v": (
                "This review was compiled on 6 August 2026 using structured "
                "web literature searches across the sub-topics above. Anchor "
                "primary sources \u2014 the vagina-on-chip study, the LACTIN-V "
                "NEJM trial, the JAMA sham-controlled laser trial, and the "
                "tampon-metals analysis \u2014 were individually retrieved and "
                "verified. The narrative is interpretive and deliberately "
                "critical; it is a scholarly synthesis, not systematic-review "
                "grade evidence, and should not be read as clinical advice. "
                "Where a citation reflects a title/venue seen in indexing "
                "services rather than a fully verified author line, the "
                "reference nonetheless carries a resolvable URL so readers can "
                "check the source. Figures are illustrative syntheses of the "
                "cited literature, not primary data.")},
        ],
    },
    {
        "id": "resources",
        "title": "Appendix B. Key Resources for Going Deeper (Learning Pathway)",
        "blocks": [
            {"t": "p", "v": (
                "A curated entry route into the primary literature and tools, "
                "for readers who want to build expertise. Each item is a "
                "high-value starting point; follow the linked references in the "
                "list below.")},
            {"t": "h", "v": "Foundational concepts"},
            {"t": "ul", "v": [
                ("Vaginal community state types \u2014 the organising framework "
                 "for the vaginal microbiome [1]."),
                ("Why intimate skin differs from other skin, and why arm data "
                 "do not transfer \u2014 Farage & Maibach [10,11]."),
                ("Genitourinary syndrome of menopause \u2014 consensus "
                 "terminology and the hormone\u2013microbiome link [20,37]."),
            ]},
            {"t": "h", "v": "Databases, classifiers and platforms"},
            {"t": "ul", "v": [
                ("VIRGO (non-redundant vaginal gene catalogue) and VALENCIA "
                 "(CST classifier) \u2014 the reference tools for strain- and "
                 "function-level microbiome analysis [2,3]."),
                ("Metagenomic CSTs \u2014 coupling composition to function "
                 "[4]."),
                ("The vagina-on-a-chip \u2014 protocol and proof-of-concept for "
                 "microphysiological host\u2013microbiome modelling [5]; "
                 "reconstructed vaginal-ectocervical tissue for irritation "
                 "testing [36]."),
            ]},
            {"t": "h", "v": "Landmark clinical & translational studies"},
            {"t": "ul", "v": [
                ("LACTIN-V \u2014 the flagship live-biotherapeutic randomised "
                 "trial and its immunology follow-on [6,7]."),
                ("The sham-controlled CO\u2082 laser trial and the FDA warning "
                 "\u2014 essential reading on evidence quality and hype "
                 "[18,19]."),
                ("Exposure science of intimate products \u2014 metals in "
                 "tampons and PFAS in period products [22,23]."),
            ]},
            {"t": "h", "v": "Context, equity and the research agenda"},
            {"t": "ul", "v": [
                ("The women's-health funding and data gap, and the economic "
                 "case for closing it [31,32,33]."),
                ("The female intimate microbiome as a distinct research space; "
                 "the urinary\u2013vaginal\u2013perineal continuum [34,35]."),
                ("Non-invasive imaging (RCM, LC-OCT) and AI/multi-omics as "
                 "the near-term translational frontier [14,15,16,17,29,30]."),
            ]},
            {"t": "callout", "v": {"kind": "info", "text": (
                "Suggested reading order for a newcomer: start with [1] and "
                "[10,11] for the biology, then [2,3,5] for the modern toolkit, "
                "then [6,18,19] to calibrate your critical eye, and finally "
                "[31,32,33] for why the field matters and where it must go.")}},
        ],
    },
]

# ---------------------------------------------------------------------------
# FIGURES (generated by make_figures.py; described here for captions)
# ---------------------------------------------------------------------------
FIGURES = [
    {"file": "fig1_timeline.png",
     "caption": ("Figure 1. Selected milestones enabling intimate-skin "
                 "research, from the CST framework (2011) through VIRGO and "
                 "VALENCIA, the LACTIN-V trial, the vagina-on-chip, and "
                 "exposure-science studies of intimate products.")},
    {"file": "fig2_methods_radar.png",
     "caption": ("Figure 2. Comparative profile of the five method families "
                 "across maturity, resolution, in vivo relevance, throughput "
                 "and standardisation (illustrative expert scoring).")},
    {"file": "fig3_barrier_bars.png",
     "caption": ("Figure 3. Directional biophysical contrast between reference "
                 "(forearm) and vulvar skin for barrier, hydration and surface "
                 "pH (schematic synthesis of [11,12,13]).")},
    {"file": "fig4_lactinv.png",
     "caption": ("Figure 4. Bacterial vaginosis recurrence at week 12 in the "
                 "LACTIN-V phase 2b trial: 30% vs 45% placebo (n=228) [6].")},
    {"file": "fig5_funding.png",
     "caption": ("Figure 5. The structural context: the small share of R&D "
                 "directed to female-specific conditions and the estimated "
                 "macro-opportunity of closing the gap [31,32].")},
]

# ---------------------------------------------------------------------------
# REFERENCES  (order defines the [n] citation numbers)
# ---------------------------------------------------------------------------
REFERENCES = [
    {"n": 1, "authors": "Ravel J, Gajer P, Abdo Z, et al.",
     "year": 2011, "title": ("Vaginal microbiome of reproductive-age women"),
     "venue": "Proc Natl Acad Sci USA 108(Suppl 1):4680\u20134687",
     "url": "https://doi.org/10.1073/pnas.1002611107"},
    {"n": 2, "authors": "Ma B, France MT, Crabtree J, et al.",
     "year": 2020, "title": ("A comprehensive non-redundant gene catalog "
                              "reveals extensive within-community intraspecies "
                              "diversity in the human vagina (VIRGO)"),
     "venue": "Nat Commun 11:940",
     "url": "https://doi.org/10.1038/s41467-020-14677-3"},
    {"n": 3, "authors": "France MT, Ma B, Gajer P, et al.",
     "year": 2020, "title": ("VALENCIA: a nearest-centroid classification "
                              "method for vaginal microbial communities"),
     "venue": "Microbiome 8:166",
     "url": "https://doi.org/10.1186/s40168-020-00934-6"},
    {"n": 4, "authors": "Holm JB, France MT, Gajer P, et al.",
     "year": 2023, "title": ("Integrating compositional and functional content "
                              "to describe vaginal microbiomes (metagenomic "
                              "CSTs)"),
     "venue": "Microbiome 11:259",
     "url": "https://doi.org/10.1186/s40168-023-01692-x"},
    {"n": 5, "authors": "Mahajan G, Doherty E, To T, et al.",
     "year": 2022, "title": ("Vaginal microbiome\u2013host interactions modeled "
                              "in a human vagina-on-a-chip"),
     "venue": "Microbiome 10:201",
     "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9701078/"},
    {"n": 6, "authors": "Cohen CR, Wierzbicki MR, French AL, et al.",
     "year": 2020, "title": ("Randomized trial of Lactin-V to prevent "
                              "recurrence of bacterial vaginosis"),
     "venue": "N Engl J Med 382:1906\u20131915",
     "url": "https://doi.org/10.1056/NEJMoa1915254"},
    {"n": 7, "authors": "Armstrong E, Hemmerling A, Miller S, et al.",
     "year": 2022, "title": ("Sustained effect of LACTIN-V (Lactobacillus "
                              "crispatus CTV-05) on genital immunology after "
                              "bacterial vaginosis treatment"),
     "venue": "Lancet Microbe 3(6):e435\u2013e442",
     "url": "https://doi.org/10.1016/S2666-5247(22)00043-X"},
    {"n": 8, "authors": "Pagan L, Ederveen RAM, Huisman BW, et al.",
     "year": 2021, "title": "The human vulvar microbiome: a systematic review",
     "venue": "Microorganisms 9(12):2568",
     "url": "https://doi.org/10.3390/microorganisms9122568"},
    {"n": 9, "authors": "(Vulvar Microbiome study group)",
     "year": 2025, "title": ("Taxonomic and functional profiling of the vulvar "
                              "microbiome indicates ageing- and disease-related "
                              "shifts"),
     "venue": "Front Microbiol 16:1633147",
     "url": "https://doi.org/10.3389/fmicb.2025.1633147"},
    {"n": 10, "authors": "Farage M, Maibach H.",
     "year": 2006, "title": "Lifetime changes in the vulva and vagina",
     "venue": "Arch Gynecol Obstet 273(4):195\u2013202",
     "url": "https://doi.org/10.1007/s00404-005-0079-x"},
    {"n": 11, "authors": "Farage MA, Maibach HI.",
     "year": 2004, "title": ("The vulvar epithelium differs from the skin: "
                              "implications for cutaneous testing to address "
                              "topical vulvar exposures"),
     "venue": "Contact Dermatitis 51(4):201\u2013209",
     "url": "https://doi.org/10.1111/j.0105-1873.2004.00444.x"},
    {"n": 12, "authors": "Elsner P, Maibach HI (and colleagues).",
     "year": 1991, "title": ("Standardized trauma (tape stripping) in human "
                              "vulvar and forearm skin"),
     "venue": "Acta Dermato-Venereologica",
     "url": "https://europepmc.org/article/MED/1675519"},
    {"n": 13, "authors": "Farage MA (and colleagues).",
     "year": 2005, "title": ("Transepidermal water loss dynamics of human "
                              "vulvar and thigh skin"),
     "venue": "Skin Pharmacology and Physiology",
     "url": "https://europepmc.org/article/MED/15897686"},
    {"n": 14, "authors": "(Vulvar RCM pilot study group).",
     "year": 2017, "title": ("Reflectance confocal microscopy of vulvar "
                              "epithelial neoplasia: a pilot study"),
     "venue": "Br J Dermatol 177(5):e196",
     "url": "https://academic.oup.com/bjd/article/177/5/e196/6749703"},
    {"n": 15, "authors": "(Review authors).",
     "year": 2023, "title": ("Reflectance confocal microscopy as a "
                              "non-invasive imaging tool in vulvar dermatoses"),
     "venue": "Experimental Dermatology",
     "url": "https://doi.org/10.1111/exd.14888"},
    {"n": 16, "authors": "(Review authors).",
     "year": 2023, "title": ("Line-field confocal optical coherence tomography "
                              "(LC-OCT) for skin imaging: a review"),
     "venue": "Life 13(12):2268",
     "url": "https://doi.org/10.3390/life13122268"},
    {"n": 17, "authors": "(Review authors).",
     "year": 2024, "title": ("Non-invasive diagnostic techniques in penile "
                              "intraepithelial neoplasia (RCM and LC-OCT)"),
     "venue": "(open-access review)",
     "url": "https://doaj.org/article/6ecb655a209348bba1f9ffbff5222ac8"},
    {"n": 18, "authors": "Li FG, Maheux-Lacroix S, Deans R, et al.",
     "year": 2021, "title": ("Effect of fractional carbon dioxide laser vs sham "
                              "treatment on symptom severity in women with "
                              "postmenopausal vaginal symptoms: a randomized "
                              "clinical trial"),
     "venue": "JAMA 326(14):1381\u20131389",
     "url": "https://doi.org/10.1001/jama.2021.14892"},
    {"n": 19, "authors": "U.S. Food and Drug Administration.",
     "year": 2018, "title": ("Statement on efforts to safeguard women's health "
                              "from deceptive health claims and significant "
                              "risks related to devices marketed for "
                              "\u2018vaginal rejuvenation\u2019"),
     "venue": "FDA Safety Communication (30 July 2018)",
     "url": ("https://www.fda.gov/news-events/press-announcements/"
             "statement-efforts-safeguard-womens-health-deceptive-health-"
             "claims-and-significant-risks-devices")},
    {"n": 20, "authors": "Portman DJ, Gass MLS; Vulvovaginal Atrophy "
                          "Terminology Consensus Conference Panel.",
     "year": 2014, "title": ("Genitourinary syndrome of menopause: new "
                              "terminology for vulvovaginal atrophy"),
     "venue": "Menopause 21(10):1063\u20131068",
     "url": "https://doi.org/10.1097/GME.0000000000000329"},
    {"n": 21, "authors": "(Cohort study authors).",
     "year": 2023, "title": ("Long-term clinical and histological safety and "
                              "efficacy of the CO\u2082 laser for GSM "
                              "(uncontrolled cohort \u2014 cited as contrast to "
                              "[18])"),
     "venue": "(PubMed 37650754)",
     "url": "https://pubmed.ncbi.nlm.nih.gov/37650754/"},
    {"n": 22, "authors": "Shearston JA, Upson K, Gordon M, et al.",
     "year": 2024, "title": "Tampons as a source of exposure to metal(loid)s",
     "venue": "Environment International 190:108849",
     "url": "https://doi.org/10.1016/j.envint.2024.108849"},
    {"n": 23, "authors": "American Chemical Society.",
     "year": 2023, "title": ("Indicator of PFAS found in some \u2014 but not "
                              "all \u2014 period products"),
     "venue": "ACS Press Release",
     "url": ("https://www.acs.org/pressroom/newsreleases/2023/august/"
             "indicator-of-pfas-found-in-some-but-not-all-period-products.html")},
    {"n": 24, "authors": "Chen Y, Bruning E, Rubino J, Eder SE.",
     "year": 2017, "title": ("Role of female intimate hygiene in vulvovaginal "
                              "health: global hygiene practices and product "
                              "usage"),
     "venue": "Womens Health (Lond) 13(3):58\u201367",
     "url": "https://doi.org/10.1177/1745505717731011"},
    {"n": 25, "authors": "(Review authors).",
     "year": 2025, "title": ("Feminine intimate hygiene: a review of healthy "
                              "and unhealthy habits in women"),
     "venue": "Medicina (Kaunas) 61(7):1302",
     "url": "https://doi.org/10.3390/medicina61071302"},
    {"n": 26, "authors": "(Review authors).",
     "year": 2025, "title": "Vulvar care: reviewing concepts in daily hygiene",
     "venue": "Healthcare (Basel) 13(13):1523",
     "url": "https://doi.org/10.3390/healthcare13131523"},
    {"n": 27, "authors": "(Review authors).",
     "year": 2024, "title": ("Maintaining vulvar, vaginal and perineal health: "
                              "clinical considerations"),
     "venue": "Womens Health (Lond)",
     "url": "https://doi.org/10.1177/17455057231223716"},
    {"n": 28, "authors": "(Study authors; manufacturer-linked).",
     "year": 2020, "title": ("A 28-day clinical assessment of a lactic "
                              "acid-containing antimicrobial intimate gel wash "
                              "(noted as sponsor-linked)"),
     "venue": "Antibiotics 9(2):55",
     "url": "https://doi.org/10.3390/antibiotics9020055"},
    {"n": 29, "authors": "(Review authors).",
     "year": 2025, "title": ("AI-driven advances in women's health "
                              "diagnostics: current applications and future "
                              "directions"),
     "venue": "Diagnostics 15(23):3076",
     "url": "https://doi.org/10.3390/diagnostics15233076"},
    {"n": 30, "authors": "(Review authors).",
     "year": 2025, "title": ("Decoding the reproductive microbiome: enabling "
                              "clinical and biological insights via machine/"
                              "deep learning"),
     "venue": "Frontiers in Endocrinology",
     "url": ("https://www.frontiersin.org/journals/endocrinology/articles/"
             "10.3389/fendo.2025.1812407/full")},
    {"n": 31, "authors": "(Editorial/analysis).",
     "year": 2024, "title": "Funding research on women's health",
     "venue": "Nature Reviews Bioengineering",
     "url": "https://www.nature.com/articles/s44222-024-00253-7"},
    {"n": 32, "authors": "McKinsey Health Institute & World Economic Forum.",
     "year": 2024, "title": ("Closing the women's health gap: a $1 trillion "
                              "opportunity to improve lives and economies"),
     "venue": "MHI/WEF Report",
     "url": ("https://www.mckinsey.com/mhi/our-insights/"
             "closing-the-womens-health-gap-a-1-trillion-dollar-opportunity-"
             "to-improve-lives-and-economies")},
    {"n": 33, "authors": "National Academies of Sciences, Engineering, and "
                          "Medicine.",
     "year": 2024, "title": ("Overview of research gaps for selected "
                              "conditions in women's health"),
     "venue": "The National Academies Press",
     "url": "https://www.nationalacademies.org/read/27932/chapter/1"},
    {"n": 34, "authors": "(Perspective authors).",
     "year": 2025, "title": "The female intimate microbiome space",
     "venue": "npj Women's Health 3",
     "url": "https://www.nature.com/articles/s44294-025-00104-9"},
    {"n": 35, "authors": "(Review authors).",
     "year": 2025, "title": ("The urinary, vaginal, and perineal microbiome: "
                              "commonalities and differences"),
     "venue": "Int Urogynecol J",
     "url": "https://doi.org/10.1007/s00192-025-06144-8"},
    {"n": 36, "authors": "Ayehunie S, Cannon C, Lamore S, et al.",
     "year": 2006, "title": ("Organotypic human vaginal-ectocervical tissue "
                              "model for irritation studies of feminine care "
                              "products (EpiVaginal)"),
     "venue": "Toxicology in Vitro 20(5):689\u2013698",
     "url": "https://doi.org/10.1016/j.tiv.2005.10.002"},
    {"n": 37, "authors": "Muhleisen AL, Herbst-Kralovetz MM.",
     "year": 2016, "title": "Menopause and the vaginal microbiome",
     "venue": "Maturitas 91:42\u201350",
     "url": "https://doi.org/10.1016/j.maturitas.2016.05.015"},
    {"n": 38, "authors": "Pukall CF, Goldstein AT, Bergeron S, et al.",
     "year": 2016, "title": ("Vulvodynia: definition, prevalence, impact, and "
                              "pathophysiological factors"),
     "venue": "J Sex Med 13(3):291\u2013304",
     "url": "https://doi.org/10.1016/j.jsxm.2015.12.021"},
    {"n": 39, "authors": "(Methods authors).",
     "year": 2025, "title": ("Cervicovaginal microbiome and HPV: a "
                              "standardized approach to 16S/ITS sequencing"),
     "venue": "Int J Mol Sci 26(16):8090",
     "url": "https://doi.org/10.3390/ijms26168090"},
    {"n": 40, "authors": "(Methods authors).",
     "year": 2023, "title": ("Single-molecule approach to 16S rRNA for vaginal "
                              "microbiome signatures"),
     "venue": "Microbiology Spectrum",
     "url": "https://doi.org/10.1128/spectrum.01706-22"},
]


def reference_lookup():
    return {r["n"]: r for r in REFERENCES}

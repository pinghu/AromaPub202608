"""
Structured research data for the report:
"The Microbiome of the Female Intimate Area (Vaginal, Vulvar & Cervicovaginal)"

This module is the single source of truth. It is consumed by:
  * build_report.py  -> generates figures (matplotlib) + Word document (python-docx)
  * export_json.py   -> serialises to data.json, which is embedded into index.html

All facts are supported by peer-reviewed literature listed in REFERENCES.
Reference IDs (e.g. [R1]) are used inline throughout the report.
"""

from datetime import date

META = {
    "title": "The Microbiome of the Female Intimate Area",
    "subtitle": "Vaginal, Vulvar & Cervicovaginal Microbiome — State of the Science, "
                "Limitations, Needs and Impact on Women's Care",
    "date": date(2026, 8, 6).isoformat(),
    "compiled": "Evidence synthesis compiled 2026-08-06",
    "scope": (
        "A structured synthesis of current (2011-2026) research on the microbial "
        "communities of the female lower reproductive/genital tract — the vagina, the "
        "vulvar skin, and the cervix — covering key learnings, clinical associations, "
        "populations studied, therapeutics, tools, limitations, research needs, and "
        "translational impact for women's health."
    ),
    "disclaimer": (
        "Educational research synthesis only. Not medical advice. Diagnosis and "
        "treatment of vaginal or vulvar conditions should be directed by a qualified "
        "clinician. Reference links point to primary literature and public resources."
    ),
}

# ---------------------------------------------------------------------------
# 1. ANATOMY / NICHES  -- the "intimate area" is not one microbiome but several
# ---------------------------------------------------------------------------
NICHES = [
    {
        "niche": "Vagina",
        "environment": "Warm, moist, low-oxygen, glycogen-rich (estrogen-driven) mucosa",
        "typical_dominants": "Lactobacillus crispatus, L. iners, L. gasseri, L. jensenii",
        "signature": "Low diversity & low pH (3.8-4.5) is the hallmark of health — "
                     "unusual among human body sites where diversity usually means health",
        "notes": "Best-characterised female genital niche; basis of the Community State Type (CST) framework."
    },
    {
        "niche": "Vulva (vulvar skin)",
        "environment": "Occluded, humid skin — intermediate between skin and vaginal mucosa",
        "typical_dominants": "Staphylococcus, Corynebacterium, Anaerococcus, Finegoldia + Lactobacillus",
        "signature": "Higher diversity than vagina; more skin-like; acts as a reservoir that "
                     "seeds/receives vaginal and perianal/gut microbes",
        "notes": "Markedly UNDER-studied compared with the vagina; important for lichen sclerosus, "
                 "vulvodynia, dermatoses and hygiene-product research."
    },
    {
        "niche": "Cervix / cervicovaginal",
        "environment": "Transition zone; mucus plug; interface with the upper tract",
        "typical_dominants": "Largely mirrors the vagina (Lactobacillus vs. anaerobe-diverse)",
        "signature": "Central to HPV natural history and cervical carcinogenesis",
        "notes": "Often sampled together with the vagina ('cervicovaginal'); gateway to the "
                 "previously assumed-sterile uterus/endometrium."
    },
    {
        "niche": "Endometrium / upper tract",
        "environment": "Very low biomass; historically assumed sterile",
        "typical_dominants": "Debated; Lactobacillus-dominant vs. mixed profiles reported",
        "signature": "Low-biomass site highly vulnerable to contamination artefacts",
        "notes": "Emerging area for fertility/IVF and endometrial receptivity; requires rigorous controls."
    },
]

# ---------------------------------------------------------------------------
# 2. COMMUNITY STATE TYPES (CSTs)  -- Ravel 2011 framework + VALENCIA sub-CSTs
# ---------------------------------------------------------------------------
CSTS = [
    {"cst": "CST I", "dominant": "Lactobacillus crispatus", "ph": "3.8-4.5",
     "diversity": "Low", "risk": "Lowest",
     "prevalence_pct": 26,
     "implication": "Most protective / most stable. Produces D- & L-lactic acid, H2O2, "
                    "bacteriocins; strongly acidic; lowest risk of BV, STI, HPV persistence & preterm birth."},
    {"cst": "CST II", "dominant": "Lactobacillus gasseri", "ph": "4.0-4.7",
     "diversity": "Low", "risk": "Low",
     "prevalence_pct": 6,
     "implication": "Protective and generally stable; less common."},
    {"cst": "CST III", "dominant": "Lactobacillus iners", "ph": "4.4-5.0",
     "diversity": "Low-moderate", "risk": "Intermediate / unstable",
     "prevalence_pct": 34,
     "implication": "Common but 'transitional'. L. iners has a reduced genome, makes only "
                    "L-lactic acid, and can 'toggle' toward dysbiosis; weaker protection than L. crispatus."},
    {"cst": "CST IV", "dominant": "Diverse anaerobes (Gardnerella, Prevotella, Atopobium/Fannyhessea, "
                                  "Sneathia, Megasphaera, Mobiluncus, BVAB)", "ph": "5.0-6.0+",
     "diversity": "High", "risk": "Highest",
     "prevalence_pct": 26,
     "implication": "Low-/non-Lactobacillus 'molecular BV'. Sub-types IV-A/B/C. Higher pH, "
                    "inflammation; linked to BV, STI/HIV acquisition, HPV persistence, "
                    "PID, preterm birth and poorer ART outcomes."},
    {"cst": "CST V", "dominant": "Lactobacillus jensenii", "ph": "4.0-4.7",
     "diversity": "Low", "risk": "Low",
     "prevalence_pct": 8,
     "implication": "Protective; relatively rare."},
]
CST_PREVALENCE_NOTE = ("Illustrative reproductive-age distribution (varies markedly by "
                       "ethnicity, geography, hormonal status and menstrual-cycle phase). "
                       "Based on Ravel 2011 and subsequent cohorts [R1][R2][R7].")

# ---------------------------------------------------------------------------
# 3. KEY LEARNINGS
# ---------------------------------------------------------------------------
KEY_LEARNINGS = [
    ("Low diversity = health (the paradox)",
     "Unlike the gut, a HEALTHY vaginal microbiome is LOW-diversity and dominated by a single "
     "Lactobacillus species that acidifies the niche (pH < 4.5) via lactic acid. High diversity "
     "generally signals dysbiosis. [R1][R2]"),
    ("Not all lactobacilli are equal",
     "L. crispatus (CST I) is the most protective; L. iners (CST III) is a weak, unstable guardian "
     "that frequently precedes or accompanies dysbiosis. Strain-level identity matters for "
     "diagnostics and therapeutics. [R1][R3][R7]"),
    ("The microbiome is dynamic, not static",
     "Composition shifts across the menstrual cycle, pregnancy, menopause, antibiotics, sex and "
     "hygiene practices. Longitudinal 'daily' sampling (e.g. VALODY dynamics) predicts risk better "
     "than a single snapshot. [R6][R21]"),
    ("Lactic acid & metabolites — not just pH — drive protection",
     "Lactobacillus protection is mechanistic: D-/L-lactic acid, hydrogen peroxide, bacteriocins, "
     "biofilm exclusion and dampening of mucosal inflammation (lower IL-1, IL-8). [R11][R14]"),
    ("Dysbiosis is a shared risk factor across many outcomes",
     "CST IV / BV-type communities recur across BV, STIs, HIV acquisition, HPV persistence & "
     "cervical neoplasia, PID, infertility/poor IVF outcomes, and spontaneous preterm birth. "
     "[R8][R10][R12][R13][R15][R16]"),
    ("Ethnicity/geography shape 'normal'",
     "L. crispatus dominance is more frequent in women of European/East-Asian descent; higher-"
     "diversity communities are common — and often asymptomatic — in women of African descent. "
     "'Normal' must be defined per population, not against a single reference. [R4][R7][R9]"),
    ("Race is a proxy, not a cause",
     "Microbiome differences track structural/social determinants (neighborhood deprivation, "
     "douching, stress) far more than biology; disparities in BV and preterm birth are driven by "
     "these upstream factors. [R9][R10][R23]"),
    ("Molecular tools redefined BV",
     "Culture-independent 16S rRNA & metagenomics revealed uncultured BV-associated bacteria "
     "(BVAB) and reframed BV as a polymicrobial biofilm disease led by Gardnerella spp. [R5][R17]"),
    ("Reference resources now enable standardisation",
     "Community frameworks (CSTs), the VALENCIA classifier, and the VIRGO/VIRGO2 gene catalog give "
     "the field shared taxonomy and reproducible classification. [R2][R17][R18]"),
    ("The vulva is a distinct, neglected niche",
     "Vulvar skin has its own (more diverse, skin-like) community and its own disorders "
     "(lichen sclerosus, vulvodynia, dermatoses) — yet is far less studied than the vagina. [R13][R14]"),
]

# ---------------------------------------------------------------------------
# 4. CLINICAL CONDITIONS & ASSOCIATIONS  (relative signal for charting)
# ---------------------------------------------------------------------------
CONDITIONS = [
    {"condition": "Bacterial vaginosis (BV)", "driver": "CST IV / Gardnerella-led biofilm",
     "signal": 5, "metric": "Most common cause of vaginal symptoms in reproductive age; ~50% recur within 6-12 mo",
     "refs": "[R5][R17][R19]"},
    {"condition": "Spontaneous preterm birth", "driver": "Low L. crispatus / high-diversity CST IV",
     "signal": 4, "metric": "Consistent association; strongest in some Black-women cohorts",
     "refs": "[R8][R10]"},
    {"condition": "HIV acquisition", "driver": "Dysbiosis + genital inflammation",
     "signal": 4, "metric": "~4x higher risk with high-diversity communities (young African women)",
     "refs": "[R15][R16]"},
    {"condition": "STIs (Chlamydia, Gonorrhoea, HSV, Trichomonas)", "driver": "Loss of Lactobacillus",
     "signal": 4, "metric": "Increased acquisition & transmission; bidirectional disruption",
     "refs": "[R16][R24]"},
    {"condition": "HPV persistence & cervical (pre)cancer", "driver": "CST IV; Sneathia/Gardnerella",
     "signal": 4, "metric": "Dysbiosis linked to slower HPV clearance & CIN progression",
     "refs": "[R12]"},
    {"condition": "Vulvovaginal candidiasis (VVC)", "driver": "Candida overgrowth (complex link)",
     "signal": 3, "metric": "Very common; microbiome interaction still being defined",
     "refs": "[R19]"},
    {"condition": "Infertility / poor IVF outcomes", "driver": "Non-Lactobacillus / low diversity loss",
     "signal": 3, "metric": "Lower implantation & pregnancy rates with dysbiotic profiles",
     "refs": "[R13]"},
    {"condition": "Pelvic inflammatory disease (PID)", "driver": "Ascending BV-associated anaerobes",
     "signal": 3, "metric": "BV organisms implicated in ascending infection",
     "refs": "[R16]"},
    {"condition": "Genitourinary syndrome of menopause (GSM)", "driver": "Estrogen loss -> diversity rise",
     "signal": 3, "metric": "Dryness, dyspareunia, dysuria, recurrent UTI",
     "refs": "[R20][R22]"},
    {"condition": "Recurrent UTI", "driver": "Loss of protective lactobacilli",
     "signal": 2, "metric": "Vaginal reservoir & estrogen depletion contribute",
     "refs": "[R20]"},
    {"condition": "Preterm / adverse pregnancy (PPROM, chorioamnionitis)", "driver": "Ascending dysbiosis",
     "signal": 3, "metric": "Inflammatory pathway to membrane rupture",
     "refs": "[R8]"},
]

# ---------------------------------------------------------------------------
# 5. POPULATIONS SPECIFICALLY DISCUSSED / STUDIED
# ---------------------------------------------------------------------------
POPULATIONS = [
    {"group": "Black / African-American women (USA)",
     "why": "Higher prevalence of high-diversity CST IV and BV, and higher preterm-birth rates.",
     "finding": "Differences track structural/social determinants (neighborhood deprivation, douching, "
                "stress), not race per se. Many high-diversity communities are asymptomatic — challenging "
                "a single 'healthy' reference. Under-represented in reference datasets.",
     "refs": "[R9][R10][R23]"},
    {"group": "Sub-Saharan African women & adolescent/young women",
     "why": "High BV burden, genital inflammation and HIV incidence.",
     "finding": "Lactobacillus-deficient, high-diversity communities predict genital inflammation and "
                "~4x HIV acquisition risk; anaerobes can degrade topical PrEP (tenofovir gel).",
     "refs": "[R15][R16]"},
    {"group": "Pregnant people",
     "why": "Vaginal dysbiosis is linked to spontaneous preterm birth, PPROM and chorioamnionitis.",
     "finding": "Pregnancy usually stabilises toward Lactobacillus dominance; low L. crispatus / "
                "high diversity is associated with prematurity. Basis of MOMS-PI & multi-omic cohorts.",
     "refs": "[R8][R10]"},
    {"group": "Peri- & post-menopausal women",
     "why": "Estrogen decline reduces glycogen -> loss of lactobacilli -> GSM.",
     "finding": "Higher diversity, higher pH; vaginal dryness, dyspareunia, dysuria, recurrent UTI. "
                "Local estrogen can partly restore lactobacilli. Vulvar niche especially understudied here.",
     "refs": "[R20][R22]"},
    {"group": "People undergoing IVF / assisted reproduction",
     "why": "Microbiome as a candidate predictor of implantation success.",
     "finding": "Lactobacillus dominance associates with higher implantation/pregnancy rates; probiotic/"
                "pre-transfer modulation is promising but evidence is mixed and not yet standard.",
     "refs": "[R13]"},
    {"group": "Women with recurrent BV",
     "why": "~50-60% recur after standard antibiotics.",
     "finding": "Biofilm persistence and re-infection (incl. from partners) drive recurrence; target "
                "population for live biotherapeutics (LACTIN-V) and vaginal microbiota transplant (VMT).",
     "refs": "[R17][R19][R25][R26]"},
    {"group": "Adolescents",
     "why": "Microbiome establishment around menarche; behaviour & hormone onset.",
     "finding": "Community composition and instability differ from adults; a window for prevention. "
                "Sparse longitudinal data.",
     "refs": "[R6][R21]"},
    {"group": "Sexual & gender-diverse people (WSW, transgender men on testosterone)",
     "why": "Largely excluded from cohorts; sexual practice & hormones alter communities.",
     "finding": "Testosterone/androgenic states and shared microbiota between partners are poorly "
                "characterised — a notable equity and knowledge gap.",
     "refs": "[R7][R24]"},
    {"group": "Citizen-science / general population (e.g. Isala, Belgium)",
     "why": "Self-sampling of >3,000 women to map real-world drivers.",
     "finding": "Large-scale lifestyle/behaviour correlates (diet, menstrual products, sexual activity) "
                "and an open reference catalogue; a model for inclusive, population-scale study.",
     "refs": "[R18]"},
]

# ---------------------------------------------------------------------------
# 6. THERAPEUTICS & INTERVENTIONS
# ---------------------------------------------------------------------------
THERAPEUTICS = [
    {"intervention": "Antibiotics (metronidazole, clindamycin, secnidazole)",
     "status": "Standard of care",
     "evidence": "Effective short-term for BV but high recurrence (~50%+); do not restore a stable "
                 "L. crispatus community; drive the search for microbiome-restorative add-ons.",
     "refs": "[R19]"},
    {"intervention": "Live biotherapeutic: LACTIN-V (L. crispatus CTV-05)",
     "status": "Phase 2b completed",
     "evidence": "After metronidazole, LACTIN-V reduced BV recurrence vs placebo (~30% vs ~45% at 12 wk) "
                 "and gave sustained reduction in genital inflammation; baseline community predicts response.",
     "refs": "[R25][R26]"},
    {"intervention": "Vaginal microbiota transplantation (VMT)",
     "status": "Proof-of-concept / early trials",
     "evidence": "Donor cervicovaginal secretions can induce remission & durable L. crispatus "
                 "engraftment in intractable BV (first series 4/5 responders); antibiotic-free case with "
                 "live birth; but a randomized antibiotic-free trial did not meet its primary endpoint — "
                 "protocols/donor screening need optimisation.",
     "refs": "[R27][R28][R29]"},
    {"intervention": "Over-the-counter probiotics (oral/vaginal Lactobacillus)",
     "status": "Widely used, evidence mixed",
     "evidence": "Some strains show modest, transient benefit; durable colonisation is uncommon; "
                 "product quality and strain specificity vary widely.",
     "refs": "[R13][R19]"},
    {"intervention": "Prebiotics / pH modulators (lactic acid & acidifying gels)",
     "status": "Adjunctive",
     "evidence": "May support recolonisation/lower pH; best as adjuncts; limited robust RCT data.",
     "refs": "[R11]"},
    {"intervention": "Local (vaginal) estrogen — post-menopause",
     "status": "Established for GSM",
     "evidence": "Restores glycogen, partially re-establishes lactobacilli, relieves GSM symptoms; "
                 "does not fully normalise the microbiome in all women.",
     "refs": "[R20][R22]"},
    {"intervention": "Partner treatment for recurrent BV",
     "status": "Emerging evidence",
     "evidence": "Treating male partners can reduce BV recurrence in some trials, reframing BV as "
                 "partly sexually transmitted/shared.",
     "refs": "[R19]"},
    {"intervention": "Engineered / defined consortia & next-gen LBPs",
     "status": "Pre-clinical / early",
     "evidence": "Defined, manufactured L. crispatus products aim to reproduce VMT benefits without "
                 "donor-screening risk; no phase III approvals yet.",
     "refs": "[R25][R29]"},
]

# ---------------------------------------------------------------------------
# 7. KEY RESEARCHERS & GROUPS
# ---------------------------------------------------------------------------
RESEARCHERS = [
    {"name": "Jacques Ravel", "affil": "University of Maryland School of Medicine (IGS), USA",
     "contrib": "Defined Community State Types (PNAS 2011); built VIRGO gene catalog & VALENCIA "
                "classifier; foundational metagenomics of the vaginal microbiome.",
     "refs": "[R1][R2][R17]"},
    {"name": "Larry J. Forney", "affil": "University of Idaho, USA",
     "contrib": "Microbial ecology & population structure of the vagina; co-author of the CST framework "
                "and diversity/ethnicity work.",
     "refs": "[R1][R7]"},
    {"name": "Gregor Reid", "affil": "Western University / Lawson, Canada",
     "contrib": "Pioneer of probiotics for urogenital health; lactobacilli as therapeutics.",
     "refs": "[R13]"},
    {"name": "David N. Fredricks", "affil": "Fred Hutchinson Cancer Center, USA",
     "contrib": "Molecular identification of BV-associated bacteria (NEJM 2005); reframed BV microbiology.",
     "refs": "[R5]"},
    {"name": "Rebecca M. Brotman", "affil": "University of Maryland, USA",
     "contrib": "Epidemiology & behaviour (douching, hygiene), CST dynamics and STI risk.",
     "refs": "[R2][R21]"},
    {"name": "Jack D. Sobel", "affil": "Wayne State University, USA",
     "contrib": "Clinical authority on BV and recurrent vulvovaginal candidiasis.",
     "refs": "[R19]"},
    {"name": "Jeanne M. Marrazzo", "affil": "NIAID / (formerly UAB), USA",
     "contrib": "BV pathogenesis, STIs, women's sexual health & clinical trials.",
     "refs": "[R16][R19]"},
    {"name": "Craig R. Cohen", "affil": "University of California, San Francisco, USA",
     "contrib": "Led LACTIN-V (L. crispatus CTV-05) randomized trials for recurrent BV.",
     "refs": "[R25][R26]"},
    {"name": "Caroline M. Mitchell", "affil": "Massachusetts General Hospital / Harvard, USA",
     "contrib": "Vaginal microbiota transplantation, menopause & GSM microbiome.",
     "refs": "[R20][R27]"},
    {"name": "Ahinoam Lev-Sagie", "affil": "Hadassah / Hebrew University, Israel",
     "contrib": "First-in-human vaginal microbiota transplantation for intractable BV (Nat Med 2019).",
     "refs": "[R27]"},
    {"name": "Sarah Lebeer", "affil": "University of Antwerp, Belgium",
     "contrib": "Leads the Isala citizen-science project; lactobacilli biology & applied probiotics.",
     "refs": "[R18]"},
    {"name": "Jennifer M. Fettweis & Gregory A. Buck", "affil": "Virginia Commonwealth University, USA",
     "contrib": "Vaginal Human Microbiome Project & MOMS-PI multi-omic pregnancy/preterm-birth study.",
     "refs": "[R8]"},
    {"name": "Catriona S. Bradshaw", "affil": "Monash University, Australia",
     "contrib": "BV recurrence, biofilm persistence and partner-treatment trials.",
     "refs": "[R19]"},
    {"name": "Christina A. Muzny", "affil": "University of Alabama at Birmingham, USA",
     "contrib": "BV pathogenesis, Gardnerella biofilm and disease models.",
     "refs": "[R17]"},
    {"name": "Douglas S. Kwon", "affil": "Ragon Institute / Harvard-MGH, USA",
     "contrib": "Mucosal immunology; dysbiosis, inflammation & HIV acquisition (FRESH cohort).",
     "refs": "[R15]"},
]

# ---------------------------------------------------------------------------
# 8. TOOLS & PUBLIC RESOURCES
# ---------------------------------------------------------------------------
RESOURCES = [
    {"name": "CST framework (Ravel 2011)", "what": "Community State Type classification (I-V) of vaginal communities.",
     "link": "https://doi.org/10.1073/pnas.1002611107"},
    {"name": "VALENCIA classifier", "what": "Nearest-centroid CST classifier for reproducible assignment.",
     "link": "https://github.com/ravel-lab/VALENCIA"},
    {"name": "VIRGO / VIRGO2 gene catalog", "what": "Non-redundant vaginal microbiome gene catalog for metagenomics/metatranscriptomics.",
     "link": "https://github.com/ravel-lab/VIRGO2"},
    {"name": "Isala project", "what": "Citizen-science catalogue of the vaginal microbiome (>3,000 women, Belgium).",
     "link": "https://isala.be/en/"},
    {"name": "Vaginal Human Microbiome Project / MOMS-PI (VCU)", "what": "Reference & pregnancy multi-omic datasets.",
     "link": "https://vmc.vcu.edu/momspi/"},
    {"name": "NIH Human Microbiome Project", "what": "Foundational multi-body-site reference including vaginal sites.",
     "link": "https://hmpdacc.org/"},
]

# ---------------------------------------------------------------------------
# 9. LIMITATIONS
# ---------------------------------------------------------------------------
LIMITATIONS = [
    ("Methodological non-standardisation",
     "Different 16S regions (V1-V3 vs V3-V4), primers, DNA-extraction, storage and bioinformatic "
     "pipelines/reference databases produce non-comparable results across studies. [R11][R30]"),
    ("Limited taxonomic & functional resolution",
     "Short-read 16S often cannot resolve species/strains (critical for Lactobacillus & Gardnerella); "
     "amplicon data reveal composition but not function — shotgun metagenomics/metatranscriptomics is "
     "costlier and less standardised. [R11][R30]"),
    ("Correlation, not causation",
     "Most human evidence is cross-sectional/associative; mechanistic and longitudinal causal data are "
     "scarce, and model systems (organoids, animals, in-vitro consortia) imperfectly mimic humans. [R12]"),
    ("Non-representative cohorts",
     "Over-representation of White, reproductive-age, high-income, cisgender participants; under-"
     "representation of Black, African, adolescent, post-menopausal, LGBTQ+ and low-resource populations "
     "biases the definition of 'normal'. [R7][R9]"),
    ("Ill-defined 'healthy' baseline",
     "High-diversity, asymptomatic communities complicate a universal health definition; BV diagnosis "
     "itself (Amsel/Nugent vs molecular) is inconsistent. [R9][R17]"),
    ("Low-biomass contamination",
     "Vulvar, cervical, endometrial and menopausal samples are low-biomass and highly vulnerable to "
     "reagent/environmental contamination; many lack proper negative controls. [R30]"),
    ("Vulva & upper tract neglected",
     "The vulvar skin microbiome and endometrial microbiome are comparatively unstudied and "
     "methodologically fraught. [R13]"),
    ("Weak clinical translation",
     "Few validated microbiome biomarkers or approved microbiome therapeutics; probiotic products are "
     "largely unregulated with variable quality. [R19][R25]"),
]

# ---------------------------------------------------------------------------
# 10. RESEARCH NEEDS / FUTURE DIRECTIONS
# ---------------------------------------------------------------------------
NEEDS = [
    "Standardised, validated protocols (sampling, extraction, primers, pipelines) and vaginal-specific "
    "reference databases to make studies comparable. [R11][R30]",
    "Broader adoption of full-length 16S, shotgun metagenomics & metatranscriptomics to reach "
    "species/strain and functional resolution. [R11][R30]",
    "Large, diverse, longitudinal & global cohorts (incl. Black, African, adolescent, post-menopausal, "
    "LGBTQ+ and low-resource populations) with rich metadata and citizen-science scale. [R7][R18]",
    "Mechanistic multi-omics (metabolomics, immunology, host genetics) to move from correlation to "
    "causation and to explain host-microbe-metabolite interactions. [R12][R31]",
    "Rigorous RCTs of live biotherapeutics, defined consortia and VMT, with donor-screening standards "
    "and regulatory pathways for the vaginal niche. [R25][R29]",
    "Dedicated study of the vulvar and endometrial niches with strict low-biomass controls. [R13]",
    "Point-of-care molecular diagnostics and validated, reproducible microbial biomarkers for BV, "
    "preterm-birth and cancer risk. [R11][R31]",
    "Equity-centred, community-engaged design that treats race as a social — not biological — variable "
    "and addresses structural determinants. [R9][R10]",
    "AI/machine-learning models on standardised data to predict outcomes (preterm birth, IVF success, "
    "HPV progression) and personalise care. [R13][R31]",
]

# ---------------------------------------------------------------------------
# 11. HOW THIS HELPS WOMEN'S CARE  (translational impact)
# ---------------------------------------------------------------------------
IMPACT = [
    ("Risk stratification in pregnancy",
     "CST/diversity profiling could flag people at higher risk of spontaneous preterm birth for closer "
     "monitoring and future preventive trials. [R8][R10]"),
    ("Better recurrent-BV care",
     "Moving beyond antibiotics to microbiome-restorative strategies (LACTIN-V, VMT, partner treatment) "
     "targets the ~50% who relapse. [R25][R27][R19]"),
    ("Cervical-cancer & HPV prevention",
     "Microbiome as a co-factor and possible modifiable target to speed HPV clearance and refine "
     "screening/triage. [R12]"),
    ("HIV/STI prevention",
     "Maintaining Lactobacillus dominance lowers inflammation & acquisition risk and protects topical "
     "PrEP efficacy — especially for young women in high-incidence settings. [R15][R16]"),
    ("Menopause & GSM",
     "Understanding estrogen-driven shifts guides local estrogen and future microbiome-supportive "
     "therapies for dryness, dyspareunia and recurrent UTI. [R20][R22]"),
    ("Fertility & IVF",
     "Pre-treatment profiling and modulation may improve implantation and reduce miscarriage — pending "
     "stronger trials. [R13]"),
    ("Personalised, at-home & preventive care",
     "Self-sampling + validated classifiers point toward accessible, individualised monitoring rather "
     "than one-size-fits-all reference ranges. [R18]"),
    ("Health equity",
     "Diverse cohorts and a social (not biological) reading of race can reduce disparities in BV and "
     "preterm birth and avoid pathologising normal variation. [R9][R10]"),
]

# ---------------------------------------------------------------------------
# 12. REFERENCES  (URLs verified from literature/search; DOIs where high-confidence)
# ---------------------------------------------------------------------------
REFERENCES = [
    ("R1", "Ravel J, Gajer P, Abdo Z, et al. Vaginal microbiome of reproductive-age women. "
           "PNAS. 2011;108(Suppl 1):4680-4687.", "https://doi.org/10.1073/pnas.1002611107"),
    ("R2", "France MT, Ma B, Gajer P, et al. VALENCIA: a nearest-centroid classification method for "
           "vaginal microbial communities. Microbiome. 2020;8:166.",
     "https://doi.org/10.1186/s40168-020-00934-6"),
    ("R3", "Petrova MI, Reid G, Vaneechoutte M, Lebeer S. Lactobacillus iners: friend or foe? "
           "Trends in Microbiology. 2017.", "https://doi.org/10.1016/j.tim.2016.11.007"),
    ("R4", "Diversity in women and their vaginal microbiota (review). Trends in Microbiology. 2024.",
     "https://www.sciencedirect.com/science/article/pii/S0966842X24003287"),
    ("R5", "Fredricks DN, Fiedler TL, Marrazzo JM. Molecular identification of bacteria associated "
           "with bacterial vaginosis. N Engl J Med. 2005;353:1899-1911.",
     "https://doi.org/10.1056/NEJMoa043802"),
    ("R6", "Defining vaginal community dynamics: daily microbiome (VALODY). Microbiome. 2024.",
     "https://link.springer.com/article/10.1186/s40168-024-01870-5"),
    ("R7", "Vaginal microbiomes show ethnic evolutionary dynamics. Cell Reports. 2024.",
     "https://www.sciencedirect.com/science/article/pii/S2211124724004066"),
    ("R8", "Fettweis JM, Serrano MG, Brooks JP, et al. The vaginal microbiome and preterm birth "
           "(MOMS-PI). Nat Med. 2019;25:1012-1021.", "https://doi.org/10.1038/s41591-019-0450-2"),
    ("R9", "Vaginal microbiome in U.S. Black women: a systematic review. J Womens Health. 2020.",
     "https://pubmed.ncbi.nlm.nih.gov/32109181/"),
    ("R10", "Race, the vaginal microbiome, and spontaneous preterm birth. mSystems. 2022.",
     "https://journals.asm.org/doi/10.1128/msystems.00017-22"),
    ("R11", "Optimising vaginal microbiome profiling for clinical translation (review). 2025.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC12844235/"),
    ("R12", "The vaginal microbiome in HPV persistence and cervical (pre)cancer. "
            "Front Cell Infect Microbiol. 2025.",
     "https://www.frontiersin.org/journals/cellular-and-infection-microbiology/articles/10.3389/fcimb.2025.1634251/full"),
    ("R13", "Implication of the vaginal microbiome in female infertility & assisted reproduction "
            "(review). Genomics Proteomics Bioinformatics. 2025.",
     "https://academic.oup.com/gpb/article/23/4/qzaf042/8125027"),
    ("R14", "Menopausal changes in the microbiome — a review focused on the genitourinary microbiome. "
            "Diagnostics (MDPI). 2023;13(6):1193.", "https://www.mdpi.com/2075-4418/13/6/1193"),
    ("R15", "Gosmann C, Anahtar MN, Handley SA, et al. Lactobacillus-deficient cervicovaginal bacterial "
            "communities are associated with increased HIV acquisition in young South African women "
            "(FRESH). Immunity. 2017;46:29-37.", "https://doi.org/10.1016/j.immuni.2016.12.013"),
    ("R16", "McClelland RS, Lingappa JR, Srinivasan S, et al. Vaginal bacteria & HIV acquisition risk "
            "in African women. Lancet Infect Dis. 2018.",
     "https://www.thelancet.com/journals/laninf/article/PIIS1473-3099(18)30061-6/fulltext"),
    ("R17", "Ma B, France M, Crabtree J, et al. VIRGO: a comprehensive non-redundant gene catalog of "
            "the human vagina. Nat Commun. 2020;11:940.",
     "https://doi.org/10.1038/s41467-020-14677-3"),
    ("R18", "Lebeer S, Ahannach S, Gehrmann T, et al. A citizen-science-enabled catalogue of the "
            "vaginal microbiome and associated factors (Isala). Nat Microbiol. 2023.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC10627828/"),
    ("R19", "Sobel JD; Bradshaw CS; et al. Bacterial vaginosis — diagnosis, treatment & recurrence "
            "(clinical reviews).", "https://pubmed.ncbi.nlm.nih.gov/?term=Sobel+bacterial+vaginosis+review"),
    ("R20", "The postmenopausal vaginal microbiome and genitourinary syndrome of menopause. 2024.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC10873068/"),
    ("R21", "Gajer P, Brotman RM, Bai G, et al. Temporal dynamics of the human vaginal microbiota. "
            "Sci Transl Med. 2012;4:132ra52.", "https://doi.org/10.1126/scitranslmed.3003605"),
    ("R22", "Relationships between the vaginal microbiota and genitourinary syndrome of menopause. 2023.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC10615695/"),
    ("R23", "The role of neighborhood deprivation in the cervicovaginal microbiota. 2024.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC10948309/"),
    ("R24", "Vaginal microbiome dysbiosis and sexually transmitted infections (review). "
            "Front Immunol. 2025.",
     "https://www.frontiersin.org/journals/immunology/articles/10.3389/fimmu.2025.1627807/full"),
    ("R25", "Cohen CR, Wierzbicki MR, French AL, et al. Randomized trial of Lactin-V "
            "(L. crispatus CTV-05) to prevent recurrence of BV. N Engl J Med. 2020;382:1906-1915.",
     "https://doi.org/10.1056/NEJMoa1915254"),
    ("R26", "Armstrong E, Hemmerling A, Miller S, et al. Sustained effect of LACTIN-V on the vaginal "
            "microbiome & inflammation. Lancet Microbe. 2022.",
     "https://www.thelancet.com/journals/lanmic/article/PIIS2666-5247(22)00043-X/fulltext"),
    ("R27", "Lev-Sagie A, Goldman-Wohl D, Cohen Y, et al. Vaginal microbiome transplantation in women "
            "with intractable BV. Nat Med. 2019;25:1500-1504.",
     "https://doi.org/10.1038/s41591-019-0600-6"),
    ("R28", "Antibiotic-free vaginal microbiota transplant with donor engraftment (case). "
            "eClinicalMedicine. 2023.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10388571/"),
    ("R29", "Vaginal microbiota transplantation for vaginal dysbiosis (trials & reviews). "
            "Lancet Microbe / medRxiv. 2024-2025.",
     "https://www.thelancet.com/journals/lanmic/article/PIIS2666-5247(25)00222-8/fulltext"),
    ("R30", "Species-level resolution for the vaginal microbiota with short-read 16S. mSystems. 2024.",
     "https://journals.asm.org/doi/10.1128/msystems.01039-23"),
    ("R31", "Genomic landscape of the human vaginal microbiome linked to host traits. Nat Genet. 2026.",
     "https://www.nature.com/articles/s41588-026-02639-2"),
]


def as_dict():
    """Return the whole dataset as a plain dict for JSON export."""
    return {
        "meta": META,
        "niches": NICHES,
        "csts": CSTS,
        "cst_prevalence_note": CST_PREVALENCE_NOTE,
        "key_learnings": [{"title": t, "text": x} for t, x in KEY_LEARNINGS],
        "conditions": CONDITIONS,
        "populations": POPULATIONS,
        "therapeutics": THERAPEUTICS,
        "researchers": RESEARCHERS,
        "resources": RESOURCES,
        "limitations": [{"title": t, "text": x} for t, x in LIMITATIONS],
        "needs": NEEDS,
        "impact": [{"title": t, "text": x} for t, x in IMPACT],
        "references": [{"id": i, "citation": c, "url": u} for i, c, u in REFERENCES],
    }

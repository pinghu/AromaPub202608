"""
================================================================================
data.py  --  SINGLE SOURCE OF TRUTH for the review:

    "The Menstrual Cycle: Physiology, Microbiome, and Menstrual Care
     -- A State-of-the-Science Review"

--------------------------------------------------------------------------------
WHY THIS FILE EXISTS
--------------------------------------------------------------------------------
Both report generators import this module so that the Word document and the
interactive HTML never drift apart:

    build_figures.py -> reads the numeric series below to draw matplotlib charts
    build_docx.py    -> reads the prose/tables/refs to assemble the .docx
    build_html.py    -> serialises everything to JSON and embeds it in index.html

RULES FOR THIS DATASET
    * Every quantitative claim is tied to a reference ID (e.g. [R1]) that resolves
      in REFERENCES at the bottom of the file.
    * Idealised hormone/temperature/stability curves are explicitly labelled
      "schematic (normalised)". They reproduce the well-established *shape* of the
      canonical 28-day cycle; they are NOT patient-specific absolute measurements.
    * Nothing here is medical advice (see META["disclaimer"]).

All content was synthesised from the peer-reviewed literature listed in
REFERENCES, including primary PDFs held locally in the parent directory
(Ravel 2011; Gajer 2012; Hugerth 2023/24; Lee & Ravel 2023; Magoutas/INTIMATE
2025; Shearston 2024 tampon-metals; van Eijk 2019 menstrual-cup review).
================================================================================
"""

from datetime import date

# ---------------------------------------------------------------------------
# 0. DOCUMENT METADATA
# ---------------------------------------------------------------------------
META = {
    "title": "The Menstrual Cycle: Physiology, Microbiome and Menstrual Care",
    "subtitle": ("A State-of-the-Science Review of Body & Health Changes, the "
                 "Vaginal and Gut Microbiome, Product Use, and Research Gaps"),
    "date": date(2026, 8, 6).isoformat(),
    "byline": "Evidence synthesis prepared as an expert narrative review",
    "scope": (
        "This review synthesises current (principally 2011-2026) evidence on the "
        "human menstrual cycle across four connected domains: (1) the neuro-endocrine "
        "physiology of the cycle and the systemic body/health changes it drives; "
        "(2) how the vaginal and gut microbiomes shift across the cycle and with "
        "menstruation; (3) menstrual care and product use, including safety, hygiene "
        "practices, equity and sustainability; and (4) the most consequential gaps "
        "and needs that should shape the next decade of menstrual-health research."
    ),
    "disclaimer": (
        "Educational research synthesis only -- not medical advice. Diagnosis and "
        "management of menstrual, gynaecological or infectious conditions should be "
        "directed by a qualified clinician. Reference links point to primary "
        "literature and reputable public-health sources."
    ),
    "how_to_read": (
        "Bracketed tags such as [R1] map to the numbered reference list. Figures are "
        "schematic where noted and reproduce canonical physiology rather than "
        "individual measurements."
    ),
}

# ---------------------------------------------------------------------------
# 1. CYCLE OVERVIEW & NORMAL PARAMETERS  (FIGO / ACOG "vital sign" framing)
# ---------------------------------------------------------------------------
# Contemporary clinical guidance treats the menstrual cycle as a vital sign:
# deviations from these normal ranges are a legitimate reason to investigate. [R33][R34]
CYCLE_PARAMETERS = [
    ("Frequency (cycle length)", "24-38 days", "Median ~28 d; <24 d = frequent, >38 d = infrequent"),
    ("Cycle-to-cycle variation", "<=7-9 days", "Larger swings are considered irregular"),
    ("Duration of flow", "<=8 days", ">8 d is prolonged menstrual bleeding"),
    ("Volume (self-reported)", "5-80 mL/cycle", "Heavy menstrual bleeding if it disrupts quality of life"),
    ("Menarche (first period)", "~12-13 years", "Normal range ~10-15 y"),
    ("Menopause (final period)", "~49-52 years", "Preceded by a variable perimenopausal transition"),
]
CYCLE_PARAMETERS_NOTE = (
    "Normal ranges follow FIGO menstrual-disorder definitions and the ACOG position "
    "that the cycle is a 'fifth vital sign' in adolescents and adults. Individual and "
    "population variation is wide and normal. [R33][R34]"
)

# ---------------------------------------------------------------------------
# 2. PHASES OF THE CYCLE  (drives the physiology narrative + phase cards)
# ---------------------------------------------------------------------------
# The ovarian cycle (follicular -> ovulation -> luteal) is coupled to the uterine
# cycle (menstrual -> proliferative -> secretory) by the hypothalamic-pituitary-
# ovarian (HPO) axis. Days assume an idealised 28-day cycle (day 1 = first day of
# bleeding). Sources: Reed & Carr, Endotext; TeachMePhysiology. [R32][R35]
PHASES = [
    {
        "name": "Menstrual phase",
        "days": "Days 1-5",
        "ovarian": "Early follicular",
        "uterine": "Menstruation (endometrial shedding)",
        "hormones": "Estradiol and progesterone at their lowest; FSH beginning to rise",
        "hallmarks": ("Withdrawal of estradiol and progesterone after corpus-luteum "
                      "demise triggers spiral-artery vasoconstriction, ischaemia and "
                      "shedding of the functional endometrium as menstrual effluent."),
        "body": ("Cramping (prostaglandin-driven myometrial contraction / dysmenorrhoea), "
                 "fatigue, lower basal body temperature; iron loss over repeated cycles."),
    },
    {
        "name": "Follicular / proliferative phase",
        "days": "Days ~1-13",
        "ovarian": "Follicular (cohort recruitment -> dominant follicle)",
        "uterine": "Proliferative (endometrial regrowth)",
        "hormones": "FSH recruits follicles; rising estradiol from the dominant follicle",
        "hallmarks": ("FSH drives folliculogenesis; granulosa-cell estradiol rises, "
                      "re-thickens the endometrium and exerts negative feedback that "
                      "trims FSH while priming the mid-cycle LH surge."),
        "body": ("Rising energy and mood for many; increasing, clearer cervical mucus; "
                 "estrogen-supported insulin sensitivity and, on average, better glucose "
                 "tolerance early in the cycle. [R31]"),
    },
    {
        "name": "Ovulation",
        "days": "~Day 14 (mid-cycle)",
        "ovarian": "Ovulation (follicle rupture, oocyte release)",
        "uterine": "Transition to secretory",
        "hormones": "Estradiol peak flips feedback to positive -> LH surge (+ smaller FSH peak)",
        "hallmarks": ("A sustained high estradiol level switches hypothalamic feedback "
                      "from negative to positive, producing a ~24-36 h LH surge that "
                      "ruptures the dominant follicle and releases the oocyte."),
        "body": ("Peak fertility; abundant slippery 'egg-white' cervical mucus; some "
                 "experience mid-cycle pain (mittelschmerz) and light spotting; libido "
                 "often rises."),
    },
    {
        "name": "Luteal / secretory phase",
        "days": "Days ~15-28",
        "ovarian": "Luteal (corpus luteum)",
        "uterine": "Secretory (implantation-ready endometrium)",
        "hormones": "Corpus-luteum progesterone (+ estradiol) dominate; FSH/LH suppressed",
        "hallmarks": ("The corpus luteum secretes progesterone that converts the "
                      "endometrium to a receptive secretory state and raises basal body "
                      "temperature ~0.3-0.5 degC. Without pregnancy the corpus luteum "
                      "regresses (~day 24-28), steroids fall and menstruation begins anew."),
        "body": ("Higher basal body temperature; thicker/scant mucus; premenstrual "
                 "symptoms (PMS) in many and PMDD in ~3-8%; changes in sleep, appetite, "
                 "fluid retention and mood tracking the progesterone/estradiol fall. [R36]"),
    },
]

# ---------------------------------------------------------------------------
# 3. SCHEMATIC HORMONE + PHYSIOLOGY CURVES  (fuel the interactive line charts)
# ---------------------------------------------------------------------------
# NORMALISED, SCHEMATIC series across a canonical 28-day cycle (day 1..28).
# Hormone values are on a 0-100 relative scale that reproduces the textbook SHAPE
# (not absolute concentrations). Basal body temperature (BBT) is given in real degC
# to show the post-ovulatory thermal shift. Sources for the shapes: [R32][R35].
CYCLE_DAYS = list(range(1, 29))

HORMONE_CURVES = {
    # Estradiol: nadir at menses, follicular climb, pre-ovulatory peak (~d12-13),
    # peri-ovulatory dip, secondary luteal rise (~d21), pre-menstrual fall.
    "Estradiol (E2)": [15, 15, 16, 18, 20, 24, 30, 40, 55, 72, 90, 100, 82, 48,
                       40, 45, 52, 58, 60, 58, 55, 50, 42, 34, 26, 20, 16, 14],
    # Progesterone: flat/low in follicular phase, sharp luteal rise, mid-luteal
    # peak (~d21), pre-menstrual fall.
    "Progesterone": [6, 5, 5, 5, 5, 5, 5, 6, 6, 7, 8, 9, 12, 20,
                     35, 55, 72, 85, 95, 100, 98, 88, 70, 50, 30, 16, 9, 6],
    # LH: low baseline with a sharp mid-cycle surge (~d13-14).
    "LH": [14, 13, 13, 13, 13, 14, 14, 15, 16, 18, 22, 40, 92, 100,
           45, 20, 16, 15, 15, 15, 15, 15, 15, 14, 14, 14, 14, 14],
    # FSH: modest early-follicular elevation, small ovulatory bump, luteal trough,
    # late-luteal inter-cycle rise that recruits the next follicle cohort.
    "FSH": [42, 44, 45, 43, 40, 36, 33, 30, 28, 27, 30, 42, 58, 55,
            30, 24, 22, 20, 20, 20, 20, 21, 22, 24, 28, 33, 38, 42],
}
HORMONE_CURVES_NOTE = ("Schematic, normalised (0-100) relative levels across an "
                       "idealised 28-day cycle; shapes follow canonical endocrinology "
                       "[R32][R35]. Not absolute concentrations.")

# Basal body temperature (real degC) -- the biphasic pattern used for fertility awareness.
BBT_CURVE_C = [36.45, 36.45, 36.5, 36.5, 36.5, 36.48, 36.46, 36.45, 36.45, 36.44,
               36.42, 36.4, 36.38, 36.5, 36.72, 36.8, 36.85, 36.88, 36.9, 36.9,
               36.9, 36.88, 36.86, 36.84, 36.8, 36.7, 36.55, 36.48]
BBT_NOTE = ("Basal body temperature rises ~0.3-0.5 degC after ovulation under "
            "progesterone and stays elevated through the luteal phase -- the basis of "
            "temperature-based fertility-awareness methods. [R32]")

# ---------------------------------------------------------------------------
# 4. SYSTEMIC / WHOLE-BODY CHANGES ACROSS THE CYCLE
#    (beyond the reproductive tract -- what many readers actually feel)
# ---------------------------------------------------------------------------
BODY_SYSTEMS = [
    ("Thermoregulation",
     "Post-ovulatory progesterone raises basal body temperature ~0.3-0.5 degC through "
     "the luteal phase; the biphasic shift underpins fertility-awareness tracking. [R32]"),
    ("Cervical mucus",
     "Estrogen makes mucus abundant, clear and stretchy ('spinnbarkeit') around "
     "ovulation to favour sperm transit; luteal progesterone makes it scant, thick and "
     "hostile -- a natural biomarker of the fertile window. [R32]"),
    ("Mood & brain",
     "Premenstrual mood, irritability and cognitive shifts track the late-luteal fall in "
     "estradiol/progesterone; ~20-30% report clinically relevant PMS and ~3-8% meet "
     "criteria for premenstrual dysphoric disorder (PMDD). [R36]"),
    ("Sleep & circadian",
     "Luteal progesterone and higher core temperature are associated with reduced sleep "
     "efficiency and altered sleep architecture in the days before menstruation. [R36]"),
    ("Metabolism & appetite",
     "Insulin sensitivity and glucose tolerance tend to be higher in the follicular "
     "phase and lower in the luteal phase, with a modest luteal rise in resting energy "
     "expenditure and appetite. [R31]"),
    ("Immune & inflammation",
     "Sex steroids modulate immunity across the cycle; menstruation itself is a "
     "controlled pro-inflammatory, tissue-remodelling event driven by prostaglandins "
     "and matrix metalloproteinases. [R31][R32]"),
    ("Pain & musculoskeletal",
     "Prostaglandin-driven uterine contractions cause primary dysmenorrhoea; cyclical "
     "changes in ligament laxity and pain sensitivity are also reported."),
    ("Haematology / iron",
     "Repeated menstrual blood loss is a leading cause of iron deficiency and iron-"
     "deficiency anaemia in reproductive-age women, especially with heavy bleeding. [R33]"),
]

# ---------------------------------------------------------------------------
# 5. VAGINAL MICROBIOME  --  COMMUNITY STATE TYPES (Ravel 2011 framework)
# ---------------------------------------------------------------------------
# Unlike the gut, a HEALTHY vaginal community is usually LOW-diversity and dominated
# by a single Lactobacillus sp. that acidifies the niche (lactic acid, pH<4.5). [R1]
CSTS = [
    {"cst": "CST I", "dominant": "Lactobacillus crispatus", "ph": "3.8-4.5",
     "diversity": "Low", "risk": "Lowest", "prevalence_pct": 26,
     "note": "Most protective and most stable; strong acidifier (D-/L-lactic acid)."},
    {"cst": "CST II", "dominant": "Lactobacillus gasseri", "ph": "4.0-4.7",
     "diversity": "Low", "risk": "Low", "prevalence_pct": 6,
     "note": "Protective and generally stable; less common."},
    {"cst": "CST III", "dominant": "Lactobacillus iners", "ph": "4.4-5.0",
     "diversity": "Low-moderate", "risk": "Intermediate / unstable", "prevalence_pct": 34,
     "note": "Common but 'transitional'; reduced-genome L. iners toggles toward dysbiosis. [R3]"},
    {"cst": "CST IV", "dominant": "Diverse anaerobes (Gardnerella, Prevotella, Fannyhessea, "
                                  "Sneathia, Megasphaera)", "ph": "5.0-6.0+",
     "diversity": "High", "risk": "Highest", "prevalence_pct": 26,
     "note": "Low-/non-Lactobacillus 'molecular BV'; higher pH, inflammation, STI/HPV risk. [R5]"},
    {"cst": "CST V", "dominant": "Lactobacillus jensenii", "ph": "4.0-4.7",
     "diversity": "Low", "risk": "Low", "prevalence_pct": 8,
     "note": "Protective; relatively rare."},
]
CST_NOTE = ("Illustrative reproductive-age distribution; proportions vary markedly by "
            "ethnicity, geography, hormonal status and cycle phase. [R1][R2][R7]")

# ---------------------------------------------------------------------------
# 6. HOW THE VAGINAL MICROBIOME CHANGES ACROSS THE CYCLE  (key finding cards)
# ---------------------------------------------------------------------------
MICROBIOME_CYCLE = [
    ("Menstruation is the strongest recurring disturbance",
     "Twice-weekly sampling of 32 women over 16 weeks showed the menstrual cycle governs "
     "community stability, with the LOWEST community constancy occurring during menses -- "
     "often a transient bloom of L. iners or anaerobes that may revert afterwards. "
     "[R21] (Gajer 2012)"),
    ("Daily dynamics: menses and sex are the primary drivers",
     "Dense daily sampling resolved distinct vaginal community-dynamics classes; "
     "menstruation and sexual activity were the primary drivers of transitions, and "
     "unstable/dysbiotic profiles carried higher bacteriophage loads and more L. iners. "
     "[R6] (Hugerth 2023/24)"),
    ("Estrogen sets the stage via glycogen",
     "Estrogen thickens the epithelium and deposits glycogen that (via host and microbial "
     "amylases) feeds lactobacilli. Low-estrogen states -- menses, pre-puberty, lactation, "
     "menopause -- weaken Lactobacillus dominance. [R14][R20]"),
    ("Resilience is quantifiable",
     "Dynamical-systems modelling predicted ~80% of communities are 'mono-stable' (return "
     "to one composition) while ~20% are multi-stable; anaerobe-Lactobacillus interactions "
     "govern whether a community recovers after menses or antibiotics. [R30] (Lee & Ravel 2023)"),
    ("Not all lactobacilli are equal",
     "L. crispatus (CST I) is the most protective; L. iners (CST III) is a weak, unstable "
     "guardian that frequently precedes or accompanies dysbiosis -- so strain identity, not "
     "just 'Lactobacillus', matters across the cycle. [R1][R3]"),
]

# Schematic vaginal-community STABILITY index across the normalised cycle (0-100).
# Low during menses (days 1-5), recovering through the follicular/luteal phases,
# reproducing the Gajer 2012 observation of lowest constancy at menses. [R21]
VMB_STABILITY_INDEX = [35, 32, 34, 45, 58, 70, 80, 86, 90, 92, 93, 92, 88, 85,
                       86, 88, 90, 91, 92, 92, 91, 90, 88, 85, 80, 70, 55, 42]
VMB_STABILITY_NOTE = ("Schematic 'community constancy' across the cycle: lowest during "
                      "menstruation, highest mid-cycle -- a qualitative rendering of the "
                      "temporal-dynamics literature. [R21][R6]")

# ---------------------------------------------------------------------------
# 7. GUT MICROBIOME & THE ESTROBOLOME  (systemic hormone-microbe loop)
# ---------------------------------------------------------------------------
GUT_ESTROBOLOME = [
    ("The estrobolome",
     "A subset of gut bacteria expresses beta-glucuronidase that DECONJUGATES estrogens "
     "in the gut, allowing their reabsorption (enterohepatic recirculation). This "
     "'estrobolome' helps set circulating estrogen levels. [R37]"),
    ("A two-way street",
     "Estrogen status in turn shapes gut microbial diversity and composition, creating a "
     "bidirectional host-microbe loop relevant to cycle-related symptoms and to estrogen-"
     "dependent conditions. [R38]"),
    ("Cyclical, but under-measured",
     "Sex-hormone fluctuations across the cycle can modulate gut microbiota and host "
     "metabolism (e.g. glucose tolerance), but high-quality longitudinal data through the "
     "natural cycle in healthy women remain limited. [R31]"),
    ("Links to menstrual disorders",
     "Mendelian-randomisation and association studies connect specific gut taxa to "
     "menstrual disorders and to estrogen-dependent disease (e.g. endometriosis), though "
     "most evidence is still associative. [R39]"),
]

# ---------------------------------------------------------------------------
# 8. MENSTRUAL PRODUCTS  --  types, use and trade-offs (comparison table)
# ---------------------------------------------------------------------------
# Columns kept short so they render cleanly in both the DOCX table and HTML cards.
PRODUCTS = [
    {"product": "Disposable pad", "reusable": "No", "internal": "No",
     "wear_h": "4-8", "lifespan": "Single use",
     "pros": "Easy, no insertion, negligible TSS risk",
     "cons": "Plastic/SAP waste; can chafe; odour if worn long"},
    {"product": "Tampon", "reusable": "No", "internal": "Yes",
     "wear_h": "4-8 (max 8)", "lifespan": "Single use",
     "pros": "Discreet, good for activity/swimming",
     "cons": "Menstrual TSS risk; may contain trace metals; use lowest needed absorbency [R40][R41]"},
    {"product": "Menstrual cup", "reusable": "Yes", "internal": "Yes",
     "wear_h": "Up to 12", "lifespan": "~5-10 years",
     "pros": "Leakage similar/lower vs pads/tampons; very low lifetime cost & waste [R42]",
     "cons": "Learning curve; needs clean water to rinse/sterilise"},
    {"product": "Menstrual disc", "reusable": "Both", "internal": "Yes",
     "wear_h": "Up to 12", "lifespan": "Single-use or reusable variants",
     "pros": "High capacity; sits in vaginal fornix",
     "cons": "Insertion/removal learning curve; less studied"},
    {"product": "Period underwear", "reusable": "Yes", "internal": "No",
     "wear_h": "6-12", "lifespan": "~2-5 years (materials vary)",
     "pros": "Comfortable, reusable, good backup",
     "cons": "Capacity varies; some brands scrutinised for PFAS -- check certifications"},
    {"product": "Reusable cloth pad", "reusable": "Yes", "internal": "No",
     "wear_h": "4-8", "lifespan": "~2-5 years",
     "pros": "Low waste; low cost over time",
     "cons": "Requires laundering with clean water and soap"},
]
PRODUCTS_NOTE = ("Adoption varies widely by country, income and culture; 52-86% of US "
                 "menstruators use tampons at least sometimes. [R40] 'Best' product is the "
                 "safe, affordable, acceptable option a person can use with dignity.")

# ---------------------------------------------------------------------------
# 9. PRODUCT & CARE SAFETY  (evidence-graded, with the caveats)
# ---------------------------------------------------------------------------
CARE_SAFETY = [
    ("Menstrual toxic shock syndrome (mTSS)",
     "Rare but serious: ~0.03-0.5 cases per 100,000, ~8% mortality, caused mainly by "
     "TSST-1-producing Staphylococcus aureus. Risk rises with higher-absorbency and "
     "prolonged tampon use; laboratory work shows both tampons and cups can support "
     "S. aureus/TSST-1 -- so absorbency choice, timely changing and hygiene matter for "
     "all internal products. Use the lowest absorbency that manages flow. [R40][R41]"),
    ("Metals in tampons",
     "A 2024 pilot measured 16 metal(loid)s in 30 tampons (14 brands): all 16 were "
     "detectable, including lead (geometric mean 120 ng/g -- no safe level), cadmium "
     "(6.74 ng/g) and arsenic (2.56 ng/g). Lead ran higher in non-organic and arsenic in "
     "organic products. Whether these metals actually leach and cross the vaginal "
     "epithelium into blood is NOT yet known -- an urgent research gap, not proven harm. [R43]"),
    ("Intimate hygiene practices",
     "In a 96-woman study, EXTERNAL (perineal) washing was associated with fewer reported "
     "infections, whereas INTERNAL washing/douching correlated with recurrent thrush; most "
     "routine hygiene practices had little effect on Lactobacillus dominance. Avoid "
     "douching and internal cleansers. [R44]"),
    ("Lubricants & intimate products",
     "Personal lubricants vary in osmolality and pH; poorly formulated products can "
     "irritate or perturb the epithelium/microbiome, while well-formulated water- and "
     "silicone-based lubricants were safe and effective in randomised trials for vaginal "
     "dryness. Match products to vaginal physiology (iso-osmolar, pH ~3.8-4.5). [R45][R46]"),
    ("Fragrances, wipes and 'feminine' washes",
     "Perfumed pads, wipes and washes are common but can cause vulvar contact dermatitis; "
     "the vulva/vagina are self-cleaning and generally need only water externally."),
]

# ---------------------------------------------------------------------------
# 10. EQUITY & SUSTAINABILITY  (menstrual health is a public-health issue)
# ---------------------------------------------------------------------------
EQUITY_SUSTAINABILITY = [
    ("Period poverty",
     "An estimated ~500 million people who menstruate lack adequate access to menstrual "
     "products and to safe, private water/sanitation facilities -- constraining education, "
     "work and dignity. [R42][R47]"),
    ("Cost & reuse",
     "Reusable cups and cloth reduce lifetime cost dramatically; a single cup can replace "
     "thousands of disposables over ~5-10 years, but reuse depends on reliable clean water "
     "and private washing space. [R42]"),
    ("Environmental footprint",
     "Single-use pads/tampons embed plastics and super-absorbent polymers and generate "
     "large waste streams; life-cycle assessments generally favour reusables when clean "
     "water is available. [R42]"),
    ("Stigma & data gaps",
     "Menstrual stigma suppresses help-seeking and research participation; standardised "
     "definitions and inclusive, well-powered studies are needed to close equity gaps. [R48]"),
]

# ---------------------------------------------------------------------------
# 11. PRACTICAL, EVIDENCE-INFORMED CARE POINTS  (clearly not prescriptive)
# ---------------------------------------------------------------------------
CARE_TIPS = [
    "Track cycle length, flow and symptoms -- the cycle is a vital sign; investigate "
    "cycles <24 or >38 days, flow >8 days, or bleeding that disrupts life. [R33][R34]",
    "For tampons, use the lowest absorbency that controls flow and change within 8 hours "
    "to reduce mTSS risk. [R40][R41]",
    "Clean the vulva externally with water; avoid douching and internal 'feminine washes'. [R44]",
    "Consider reusable options (cup, cloth, period underwear) where clean water and privacy "
    "allow -- comparable safety, lower cost and waste. [R42]",
    "Screen for iron deficiency if periods are heavy or you feel persistently fatigued. [R33]",
    "Persistent severe pain, very heavy bleeding or cyclical symptoms that impair life are "
    "not something to 'just live with' -- seek care (e.g. to evaluate for endometriosis). [R49]",
]

# ---------------------------------------------------------------------------
# 12. RESEARCH GAPS & NEEDS  (the "what is missing" the brief asks for)
# ---------------------------------------------------------------------------
GAPS = [
    ("Chronic under-funding & slow progress",
     "Menstrual and gynaecological health has been historically under-funded relative to "
     "burden; endometriosis alone affects ~190 million people yet still carries a typical "
     "diagnostic delay of ~5-12 years -- a stark marker of the women's-health research gap. "
     "[R48][R49]"),
    ("From association to causation",
     "Most microbiome-cycle and gut-hormone findings are cross-sectional/associative. Dense "
     "longitudinal, mechanistic and interventional designs are needed to establish causality "
     "and direction. [R6][R31]"),
    ("Do tampon metals reach the bloodstream?",
     "Metals are measurable in tampons, but leaching, vaginal absorption and systemic uptake "
     "are unquantified. Bioaccessibility and biomonitoring studies are an urgent priority. [R43]"),
    ("Diversity of who is studied",
     "Cohorts over-represent White, high-income, reproductive-age participants; adolescents, "
     "perimenopausal and diverse global populations are under-sampled, limiting generalisability "
     "of 'normal'. [R7][R44]"),
    ("Standardisation & low-biomass rigor",
     "Sampling, 16S region/primers, species-level resolution (e.g. L. crispatus vs L. iners) and "
     "contamination controls for low-biomass sites are inconsistent, hampering comparison and "
     "clinical translation. [R30]"),
    ("Better menstrual-health metrics & products",
     "Objective blood-loss measures, validated symptom instruments, and rigorously safety-tested, "
     "affordable, sustainable products (including for low-resource settings) are all needed. [R42]"),
    ("The gut-vagina-hormone axis",
     "How the estrobolome, the vaginal microbiome and cyclic hormones interact -- and whether "
     "diet/probiotic/live-biotherapeutic interventions can help -- is largely uncharted. [R37][R38]"),
]

# ---------------------------------------------------------------------------
# 13. KEY PUBLICATIONS  (curated "link to publications" landmarks + reviews)
# ---------------------------------------------------------------------------
# A short annotated map so a reader can jump straight to the primary literature.
KEY_PUBLICATIONS = [
    ("Foundational vaginal-microbiome framework",
     "Ravel et al. 2011 (PNAS) defined the five Community State Types in reproductive-age "
     "women -- the vocabulary the whole field still uses. [R1]"),
    ("Temporal dynamics across the cycle",
     "Gajer et al. 2012 (Sci Transl Med) tracked 32 women twice-weekly for 16 weeks and tied "
     "community (in)stability to the menstrual cycle. [R21]"),
    ("Daily dynamics, menstruation & phages",
     "Hugerth et al. 2023/24 resolved daily community-dynamics classes and the roles of "
     "menstruation, sexual activity and bacteriophages. [R6]"),
    ("Citizen-science scale",
     "Lebeer et al. 2023 (Nat Microbiol, Isala) catalogued the vaginal microbiome and its "
     "lifestyle correlates in >3,000 women. [R18]"),
    ("Product-safety signal",
     "Shearston et al. 2024 (Environ Int) first measured metals in tampons. [R43]"),
    ("Menstrual-cup evidence base",
     "van Eijk et al. 2019 (Lancet Public Health) -- 43 studies, 3,319 participants -- found "
     "cups safe with comparable/lower leakage. [R42]"),
    ("Physiology reference",
     "Reed & Carr, 'The Normal Menstrual Cycle and the Control of Ovulation' (Endotext) -- "
     "the canonical open-access physiology chapter. [R32]"),
]

# ---------------------------------------------------------------------------
# 14. REFERENCES  (DOIs/URLs verified from the literature and local PDFs)
# ---------------------------------------------------------------------------
REFERENCES = [
    ("R1", "Ravel J, Gajer P, Abdo Z, et al. Vaginal microbiome of reproductive-age women. "
           "PNAS. 2011;108(Suppl 1):4680-4687.", "https://doi.org/10.1073/pnas.1002611107"),
    ("R2", "France MT, Ma B, Gajer P, et al. VALENCIA: a nearest-centroid classification "
           "method for vaginal microbial communities. Microbiome. 2020;8:166.",
     "https://doi.org/10.1186/s40168-020-00934-6"),
    ("R3", "Petrova MI, Reid G, Vaneechoutte M, Lebeer S. Lactobacillus iners: friend or foe? "
           "Trends Microbiol. 2017;25(3):182-191.", "https://doi.org/10.1016/j.tim.2016.11.007"),
    ("R5", "Fredricks DN, Fiedler TL, Marrazzo JM. Molecular identification of bacteria "
           "associated with bacterial vaginosis. N Engl J Med. 2005;353:1899-1911.",
     "https://doi.org/10.1056/NEJMoa043802"),
    ("R6", "Hugerth LW, Krog MC, Vomstein K, et al. Defining vaginal community dynamics: "
           "daily microbiome transitions, the role of menstruation, bacteriophages and "
           "bacterial genes. Microbiome. 2024;12:153.",
     "https://doi.org/10.1186/s40168-024-01870-5"),
    ("R7", "Diversity in women and their vaginal microbiota (review). Trends Microbiol. 2024.",
     "https://www.sciencedirect.com/science/article/pii/S0966842X24003287"),
    ("R14", "Menopausal changes in the microbiome -- a review focused on the genitourinary "
            "microbiome. Diagnostics (MDPI). 2023;13(6):1193.",
     "https://www.mdpi.com/2075-4418/13/6/1193"),
    ("R18", "Lebeer S, Ahannach S, Gehrmann T, et al. A citizen-science-enabled catalogue of "
            "the vaginal microbiome and associated factors (Isala). Nat Microbiol. 2023.",
     "https://doi.org/10.1038/s41564-023-01500-0"),
    ("R20", "The postmenopausal vaginal microbiome and genitourinary syndrome of menopause "
            "(review). 2024.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10873068/"),
    ("R21", "Gajer P, Brotman RM, Bai G, et al. Temporal dynamics of the human vaginal "
            "microbiota. Sci Transl Med. 2012;4:132ra52.",
     "https://doi.org/10.1126/scitranslmed.3003605"),
    ("R30", "Lee CY, Diegel J, France MT, Ravel J, Arnold KB. Evaluation of vaginal microbiome "
            "equilibrium states identifies microbial parameters linked to resilience after "
            "menses and antibiotic therapy. PLoS Comput Biol. 2023;19(8):e1011295.",
     "https://doi.org/10.1371/journal.pcbi.1011295"),
    ("R31", "Impact of physiological fluctuations of sex hormones during the menstrual cycle "
            "on glucose metabolism and the gut microbiota. 2024.",
     "https://pubmed.ncbi.nlm.nih.gov/38382644/"),
    ("R32", "Reed BG, Carr BR. The normal menstrual cycle and the control of ovulation. "
            "Endotext (MDText). Updated 2018.", "https://www.ncbi.nlm.nih.gov/books/NBK279054/"),
    ("R33", "Munro MG, Critchley HOD, Fraser IS; FIGO Menstrual Disorders Committee. The FIGO "
            "systems for nomenclature and classification of abnormal uterine bleeding. "
            "Int J Gynaecol Obstet. 2018.", "https://doi.org/10.1002/ijgo.12666"),
    ("R34", "ACOG Committee Opinion No. 651: Menstruation in girls and adolescents -- using "
            "the menstrual cycle as a vital sign. Obstet Gynecol. 2015.",
     "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2015/12/"
     "menstruation-in-girls-and-adolescents-using-the-menstrual-cycle-as-a-vital-sign"),
    ("R35", "Menstrual cycle: HPG axis and stages. TeachMePhysiology.",
     "https://teachmephysiology.com/reproductive-system/development-maturation/menstrual-cycle/"),
    ("R36", "Premenstrual syndrome and premenstrual dysphoric disorder (clinical review).",
     "https://pubmed.ncbi.nlm.nih.gov/?term=premenstrual+dysphoric+disorder+review"),
    ("R37", "Gut microbial beta-glucuronidase: a vital regulator in female estrogen metabolism "
            "(review). 2023.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10416750/"),
    ("R38", "The impact of estrogen status on the gut microbiome: a systematic review. "
            "Front Endocrinol. 2026.",
     "https://www.frontiersin.org/journals/endocrinology/articles/10.3389/fendo.2026.1780806/full"),
    ("R39", "Association between gut microbiota and menstrual disorders: a two-sample Mendelian "
            "randomisation study. Front Microbiol. 2024.",
     "https://doi.org/10.3389/fmicb.2024.1321268"),
    ("R40", "Shearston JA, Upson K, Gordon M, et al. Tampons as a source of exposure to "
            "metal(loid)s. Environ Int. 2024;190:108849.",
     "https://doi.org/10.1016/j.envint.2024.108849"),
    ("R41", "Device-associated menstrual toxic shock syndrome (review). Clin Microbiol Rev. 2019.",
     "https://doi.org/10.1128/cmr.00032-19"),
    ("R42", "van Eijk AM, Zulaika G, Lenchner M, et al. Menstrual cup use, leakage, "
            "acceptability, safety, and availability: a systematic review and meta-analysis. "
            "Lancet Public Health. 2019;4(8):e376-e393.",
     "https://doi.org/10.1016/S2468-2667(19)30111-2"),
    ("R43", "Shearston JA, et al. Tampons as a source of exposure to metal(loid)s "
            "(all-16-metals pilot; Pb GM=120 ng/g). Environ Int. 2024;190:108849.",
     "https://doi.org/10.1016/j.envint.2024.108849"),
    ("R44", "Magoutas K, Holdcroft A, Walls M, et al. Investigating the link between intimate "
            "health, hygiene and sexual practices and the vaginal microbiome -- the INTIMATE "
            "study. Reprod Med Biol. 2025;24:e12685.", "https://doi.org/10.1002/rmb2.12685"),
    ("R45", "A randomized trial on the effectiveness and safety of 5 water-based personal "
            "lubricants. J Sex Med. 2023.", "https://doi.org/10.1093/jsxmed/qdad005"),
    ("R46", "A randomized trial on the safety and efficacy of sensate water- and silicone-based "
            "personal lubricants for vaginal-dryness discomfort. J Sex Med. 2024.",
     "https://doi.org/10.1093/jsxmed/qdaf058"),
    ("R47", "UNICEF. Fast facts: Menstrual health and hygiene.",
     "https://www.unicef.org/wash/menstrual-hygiene"),
    ("R48", "Funding research on women's health. Nat Rev Bioeng / Nature. 2024.",
     "https://www.nature.com/articles/s44222-024-00253-7"),
    ("R49", "Endometriosis: addressing the roots of slow progress (editorial). Lancet. 2024.",
     "https://www.thelancet.com/journals/lancet/article/PIIS0140-6736(24)02179-2/fulltext"),
]


# ---------------------------------------------------------------------------
# 15. SERIALISER  --  one dict consumed by the HTML/JSON exporter
# ---------------------------------------------------------------------------
def as_dict():
    """Return the entire dataset as plain JSON-serialisable Python objects."""
    return {
        "meta": META,
        "cycle_parameters": [
            {"parameter": p, "normal": n, "note": x} for p, n, x in CYCLE_PARAMETERS
        ],
        "cycle_parameters_note": CYCLE_PARAMETERS_NOTE,
        "phases": PHASES,
        "cycle_days": CYCLE_DAYS,
        "hormone_curves": HORMONE_CURVES,
        "hormone_curves_note": HORMONE_CURVES_NOTE,
        "bbt_curve_c": BBT_CURVE_C,
        "bbt_note": BBT_NOTE,
        "body_systems": [{"system": s, "text": t} for s, t in BODY_SYSTEMS],
        "csts": CSTS,
        "cst_note": CST_NOTE,
        "microbiome_cycle": [{"title": t, "text": x} for t, x in MICROBIOME_CYCLE],
        "vmb_stability_index": VMB_STABILITY_INDEX,
        "vmb_stability_note": VMB_STABILITY_NOTE,
        "gut_estrobolome": [{"title": t, "text": x} for t, x in GUT_ESTROBOLOME],
        "products": PRODUCTS,
        "products_note": PRODUCTS_NOTE,
        "care_safety": [{"title": t, "text": x} for t, x in CARE_SAFETY],
        "equity_sustainability": [{"title": t, "text": x} for t, x in EQUITY_SUSTAINABILITY],
        "care_tips": CARE_TIPS,
        "gaps": [{"title": t, "text": x} for t, x in GAPS],
        "key_publications": [{"title": t, "text": x} for t, x in KEY_PUBLICATIONS],
        "references": [{"id": i, "citation": c, "url": u} for i, c, u in REFERENCES],
    }


if __name__ == "__main__":
    # Quick self-check: confirm every inline [Rn] tag resolves to a reference.
    import re
    d = as_dict()
    defined = {r["id"] for r in d["references"]}
    blob = repr(d)
    used = set(re.findall(r"\[(R\d+)\]", blob))
    missing = sorted(used - defined, key=lambda s: int(s[1:]))
    print(f"references defined : {len(defined)}")
    print(f"reference tags used: {len(used)}")
    print(f"unresolved tags    : {missing if missing else 'none'}")

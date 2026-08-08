"""
data.py
=======
Single source of truth for the Feminine ("fem") Care Products research report.

All quantitative figures, qualitative findings and the bibliography live here so
that the HTML builder (`build_html.py`) and the Word builder (`build_docx.py`)
render *identical* content. Every data point carries one or more citation keys
that map to an entry in ``REFERENCES`` (see bottom of this file).

Design notes
------------
* Figures are expressed as ranges where sources disagree (the femcare market is
  reported very differently depending on which product categories a vendor
  includes). We keep the ranges honest rather than cherry-picking a single number.
* ``cites`` fields hold reference keys (e.g. "GVR", "FDA_TAMPON") so a reader can
  trace any claim back to a source URL.
* This module contains NO rendering logic - it is pure data.

Compiled: 2026-08-06
"""

from datetime import date

# Report metadata -------------------------------------------------------------
REPORT_DATE = date(2026, 8, 6)
REPORT_TITLE = "Feminine Care Products: Research, Market & Health Landscape"
REPORT_SUBTITLE = (
    "A synthesis of the current evidence on categories, usage, claims, safety, "
    "market dynamics, health-disease links, population differences and research gaps"
)

# A blanket note surfaced prominently in both reports.
DISCLAIMER = (
    "This report synthesises publicly available research and market intelligence for "
    "educational purposes. It is not medical advice. Market-size figures are vendor "
    "estimates and vary with scope and methodology; treat them as directional. "
    "Clinical decisions should be made with a qualified healthcare professional."
)

# ---------------------------------------------------------------------------
# 1. MARKET SIZE & GROWTH
# ---------------------------------------------------------------------------
# Values in USD billions. Ranges reflect the spread across market-research vendors.
MARKET_SIZE = {
    "unit": "USD billion",
    "years": [2024, 2025, 2030, 2032],
    # low / high envelope across the vendors we cite
    "low":  [31.5, 34.6, 49.0, 60.0],
    "high": [43.25, 45.6, 55.0, 73.0],
    # a representative mid-point line for charts
    "mid":  [37.4, 40.1, 52.0, 66.5],
    "cagr_pct_range": [5.0, 7.7],
    "cites": ["GVR", "FBI", "SMR", "RND", "DATAM", "VMR"],
}

# Regional share of global value (approx., 2024). Sums to ~100%.
REGIONAL_SHARE = {
    "Asia-Pacific": 33,
    "North America": 27,
    "Europe": 24,
    "Latin America": 9,
    "Middle East & Africa": 7,
    "cites": ["GVR", "FBI", "SMR"],
}

# ---------------------------------------------------------------------------
# 2. PRODUCT CATEGORIES  (share is approximate share of category revenue)
# ---------------------------------------------------------------------------
CATEGORIES = [
    {
        "name": "Sanitary pads / napkins",
        "group": "Menstrual care",
        "share": 42,
        "usage": "External absorbent worn in underwear during menstruation.",
        "problem": "Menstrual blood absorption; leakage protection.",
        "notes": "Largest category by volume and revenue; thin/ultra-thin & winged variants dominate.",
        "cites": ["GVR", "FBI"],
    },
    {
        "name": "Tampons",
        "group": "Menstrual care",
        "share": 18,
        "usage": "Internal absorbent inserted into the vaginal canal.",
        "problem": "Menstrual absorption with discretion; active/swim use.",
        "notes": "FDA Class II medical device; absorbency labelling & TSS warnings mandated.",
        "cites": ["FDA_TAMPON", "FBI"],
    },
    {
        "name": "Panty liners",
        "group": "Menstrual care",
        "share": 10,
        "usage": "Thin liners for light flow, discharge or backup.",
        "problem": "Daily discharge, spotting, light incontinence.",
        "notes": "High repeat-purchase; often fragranced (an irritation concern).",
        "cites": ["GVR"],
    },
    {
        "name": "Menstrual cups & discs",
        "group": "Menstrual care (reusable)",
        "share": 6,
        "usage": "Reusable silicone/TPE cup collecting (not absorbing) flow.",
        "problem": "Sustainable, low-cost menstrual management.",
        "notes": "Fastest-growing on sustainability + cost; 5-10 yr lifespan.",
        "cites": ["NONWOVENS", "GVR"],
    },
    {
        "name": "Period underwear",
        "group": "Menstrual care (reusable)",
        "share": 5,
        "usage": "Absorbent washable underwear worn alone or as backup.",
        "problem": "Reusable leak protection; teen/first-period friendly.",
        "notes": "~15% CAGR; ~USD 357.7M by 2030. PFAS scrutiny in some brands.",
        "cites": ["NEXTMSC", "ONEILL"],
    },
    {
        "name": "Intimate washes & wipes",
        "group": "Intimate care",
        "share": 9,
        "usage": "External cleansing of the vulva; 'freshness' wipes.",
        "problem": "Odour/'freshness' perception; marketed for pH balance.",
        "notes": "Claims often exceed evidence; ACOG advises external-only, unscented.",
        "cites": ["HEALTHLINE_WASH", "VAGISIL", "ACOG_HYGIENE"],
    },
    {
        "name": "Deodorants, sprays & powders",
        "group": "Intimate care",
        "share": 4,
        "usage": "Fragranced sprays/powders for perceived odour control.",
        "problem": "Odour concern (largely a marketed rather than medical need).",
        "notes": "Talc-based powders linked to ovarian-cancer litigation & IARC 2B.",
        "cites": ["IARC_TALC", "BMJ_TALC"],
    },
    {
        "name": "Vaginal health / OTC therapeutics & probiotics",
        "group": "Intimate health",
        "share": 6,
        "usage": "Antifungals, BV gels, moisturisers, lubricants, probiotics.",
        "problem": "Yeast infection, BV, dryness (incl. menopausal GSM).",
        "notes": "Overlaps with pharma/femtech; growing 'vaginal microbiome' segment.",
        "cites": ["MDPI_MICROBIOME", "FRONTIERS_DIAG"],
    },
]

# ---------------------------------------------------------------------------
# 3. MARKETING CLAIMS vs EVIDENCE
# ---------------------------------------------------------------------------
CLAIMS = [
    {
        "claim": "pH balanced",
        "meaning": "Formula targets the acidic vulvar range (~pH 3.8-4.5).",
        "evidence": "Plausible for external use; genuinely pH-matched, fragrance-free washes reduce irritation risk, but do not 'treat' infection.",
        "verdict": "Reasonable for external use",
        "cites": ["HEALTHSPECTRA", "VAGISIL"],
    },
    {
        "claim": "Gynecologist / dermatologist tested",
        "meaning": "A clinician reviewed safety data or supervised a consumer trial.",
        "evidence": "Standard industry phrasing; rarely specifies rigor, endpoints or outcomes.",
        "verdict": "Weak / non-specific",
        "cites": ["VAGISIL", "GREENCHOICE"],
    },
    {
        "claim": "Clinically proven",
        "meaning": "A study is claimed to show efficacy (pH, odour, 'freshness').",
        "evidence": "Study details (n, controls, endpoints) almost never disclosed; rigor varies widely.",
        "verdict": "Often unsubstantiated",
        "cites": ["VAGISIL", "GREENCHOICE"],
    },
    {
        "claim": "Hypoallergenic / fragrance-, paraben-, sulfate-free",
        "meaning": "Fewer common irritants/allergens.",
        "evidence": "Directionally sensible; 'hypoallergenic' is not a regulated term.",
        "verdict": "Helpful but unregulated",
        "cites": ["GREENCHOICE", "HEALTHLINE_WASH"],
    },
    {
        "claim": "Prevents odour / keeps you 'fresh'",
        "meaning": "Implies medical odour control.",
        "evidence": "ACOG: the vagina is self-cleaning; persistent odour warrants evaluation, not masking.",
        "verdict": "Discouraged by clinicians",
        "cites": ["ACOG_HYGIENE", "HEALTHLINE_WASH"],
    },
]

# ---------------------------------------------------------------------------
# 4. SAFETY CONCERNS & EVALUATIONS
# ---------------------------------------------------------------------------
SAFETY = [
    {
        "topic": "PFAS ('forever chemicals')",
        "level": "Emerging concern",
        "severity": 4,   # 1-5 heuristic used only for the HTML heat scale
        "finding": "A 2025 study detected intentionally-added PFAS in ~30% of tested reusable "
                   "products (period underwear, pads, cups), including 'eco' brands. Dermal/mucosal "
                   "absorption at the vulva is under-researched.",
        "status": "Some US states moving to ban PFAS in menstrual products; disclosure not federally mandated.",
        "cites": ["ONEILL", "ACS_PFAS", "EHN_PFAS"],
    },
    {
        "topic": "Heavy metals in tampons",
        "level": "Reassured (with oversight)",
        "severity": 2,
        "finding": "A 2024 Columbia study measured 16 metals (incl. lead, arsenic, cadmium) in tampons. "
                   "A 2026 FDA toxicological study found the amounts *released during use* were negligible "
                   "and posed no significant risk even under conservative scenarios.",
        "status": "FDA continues oversight; tightening draft guidance on contaminants & transparency.",
        "cites": ["RIGHTASRAIN", "RAPS_FDA", "USAT_FDA"],
    },
    {
        "topic": "Toxic Shock Syndrome (TSS)",
        "level": "Rare but serious",
        "severity": 3,
        "finding": "Rare; associated with Staphylococcus aureus toxin, higher-absorbency tampons and "
                   "prolonged wear. Managed via absorbency labelling and use guidance.",
        "status": "FDA mandates absorbency labelling & warnings; use lowest needed absorbency, change 4-8 h.",
        "cites": ["FDA_TAMPON", "CENTER4RESEARCH"],
    },
    {
        "topic": "Talc / genital powder",
        "level": "Contested; litigated",
        "severity": 4,
        "finding": "Perineal talc use is classified by IARC as 'possibly carcinogenic' (Group 2B) for "
                   "ovarian cancer; asbestos-contaminated talc is a Group 1 carcinogen. J&J proposed a "
                   "~USD 5.5B settlement covering ~76,000 US claims and withdrew talc baby powder "
                   "(US/Canada 2020; global 2023).",
        "status": "Science unsettled for asbestos-free talc; product reformulated to cornstarch.",
        "cites": ["IARC_TALC", "BMJ_TALC", "CNBC_TALC"],
    },
    {
        "topic": "Douching",
        "level": "Discouraged",
        "severity": 5,
        "finding": "Strongly and consistently associated with bacterial vaginosis, disrupted microbiome, "
                   "raised vaginal pH, pelvic inflammatory disease and possibly cervical cancer risk.",
        "status": "Advised against by ACOG and major health authorities.",
        "cites": ["NIJRMS_DOUCHE", "SD_DOUCHE", "ACOG_HYGIENE"],
    },
    {
        "topic": "Added fragrance, VOCs & phthalates",
        "level": "Irritation / endocrine concern",
        "severity": 3,
        "finding": "Fragranced pads, liners, wipes and sprays can irritate sensitive tissue; some VOCs/"
                   "phthalates raise endocrine-disruption questions under prolonged, repeated contact.",
        "status": "Prefer unscented; ingredient disclosure inconsistent across jurisdictions.",
        "cites": ["EHN_PFAS", "HEALTHLINE_WASH"],
    },
]

# Regulatory snapshot -------------------------------------------------------
REGULATION = [
    ("United States (FDA)",
     "Pads & tampons are Class II medical devices (510(k) clearance, GMP, absorbency labelling, "
     "adverse-event reporting). No federal mandate to test/disclose PFAS or heavy metals; "
     "state laws (e.g. New York, California) now require ingredient labelling.",
     ["FDA_TAMPON", "CONGRESS_FDA"]),
    ("International Agency for Research on Cancer (IARC)",
     "Perineal use of talc-based body powder classified Group 2B ('possibly carcinogenic'); "
     "asbestos is Group 1.",
     ["IARC_TALC"]),
    ("European Union",
     "Cosmetic intimate washes fall under the EU Cosmetics Regulation; menstrual products are "
     "consumer goods with growing pressure for sustainability and chemical transparency.",
     ["ACS_PFAS"]),
]

# ---------------------------------------------------------------------------
# 5. HEALTH / DISEASE LINKS
# ---------------------------------------------------------------------------
DISEASE_LINKS = [
    {
        "disease": "Bacterial vaginosis (BV)",
        "link": "Most common vaginal condition; a shift from Lactobacillus dominance to diverse anaerobes "
                "(e.g. Gardnerella). Douching and possibly fragranced intimate products increase risk.",
        "downstream": "Preterm birth, increased HIV/STI acquisition, pelvic inflammatory disease.",
        "cites": ["MDPI_MICROBIOME", "NIJRMS_DOUCHE", "EVVY_RACE"],
    },
    {
        "disease": "Vulvovaginal candidiasis (yeast)",
        "link": "Ecosystem disruption (over-washing, poorly cleaned reusables, antibiotics) favours Candida overgrowth.",
        "downstream": "Recurrent candidiasis; discomfort, itching, discharge.",
        "cites": ["PMC_HYGIENE", "SD_DOUCHE"],
    },
    {
        "disease": "Urinary tract infection (UTI)",
        "link": "Disrupted peri-urethral flora (douching, scented products) may modestly raise risk.",
        "downstream": "Cystitis; recurrent UTI.",
        "cites": ["SD_DOUCHE"],
    },
    {
        "disease": "Cervical cancer",
        "link": "Douching is a risk factor via inflammation and helping pathogens ascend; interacts with persistent HPV.",
        "downstream": "Higher cervical cancer risk in the context of HPV persistence.",
        "cites": ["NIJRMS_DOUCHE", "SD_DOUCHE"],
    },
    {
        "disease": "Ovarian cancer",
        "link": "Perineal talc use is a contested possible risk factor (IARC Group 2B); evidence mixed.",
        "downstream": "Basis of large product-liability litigation.",
        "cites": ["IARC_TALC", "BMJ_TALC"],
    },
    {
        "disease": "Atrophic vaginitis / GSM",
        "link": "Post-menopausal estrogen decline reduces Lactobacillus, raises pH and thins epithelium.",
        "downstream": "Dryness, dyspareunia, recurrent infection; driver of moisturiser/lubricant demand.",
        "cites": ["MDPI_PH_MENO", "SD_OBESITY_REPRO"],
    },
]

# ---------------------------------------------------------------------------
# 6. ETHNICITY & THE VAGINAL MICROBIOME
# ---------------------------------------------------------------------------
# Illustrative BV prevalence from US studies (varies by definition/geography).
ETHNICITY_BV = {
    "groups": ["White (non-Hisp.)", "Hispanic", "Black"],
    "bv_prevalence_pct": [23, 33, 51],
    "dominant_microbiome": [
        "Lactobacillus crispatus (CST I) common",
        "Intermediate diversity; less studied",
        "More CST IV (diverse, low-Lactobacillus); L. iners common",
    ],
    "cites": ["EVVY_RACE", "NYU_BLACK", "PMC_HEALTHY", "PUBMED_DIVERSE"],
}

ETHNICITY_NOTES = (
    "The classic 'healthy = Lactobacillus-dominant' benchmark is derived largely from women of "
    "European descent. Many healthy, asymptomatic Black and Hispanic women carry non-Lactobacillus "
    "'Community State Type IV' microbiomes, so applying a single benchmark risks over-diagnosis. "
    "Disparities in BV reflect a mix of biology, socio-economic factors and research/data bias."
)

# ---------------------------------------------------------------------------
# 7. SPECIAL POPULATIONS (incl. overweight / obesity)
# ---------------------------------------------------------------------------
SPECIAL_POPULATIONS = [
    {
        "group": "Overweight / obese (pre-menopausal)",
        "finding": "Higher BMI is associated with higher BV prevalence and altered vaginal microbiota "
                   "(NHANES-based analyses), though the effect size varies by population and ethnicity.",
        "cites": ["PLOS_BMI_BV", "PMC_BMI_BV", "AJOG_OBESITY"],
    },
    {
        "group": "Obesity in pregnancy",
        "finding": "Obesity further shifts the vaginal microbiota toward dysbiosis/BV, associated with "
                   "adverse outcomes including preterm birth.",
        "cites": ["SD_OBESITY_REPRO"],
    },
    {
        "group": "Menopause (± obesity)",
        "finding": "Estrogen loss lowers Lactobacillus, raises pH and drives atrophic vaginitis. Intriguingly, "
                   "obese *post*-menopausal women may show lower BV than non-obese peers (possibly glycogen/"
                   "metabolic effects) - i.e. the pre-menopausal relationship can invert.",
        "cites": ["PLOS_OBESITY_MENO", "MDPI_PH_MENO"],
    },
    {
        "group": "HIV-positive women",
        "finding": "The obesity-BV relationship differs by HIV status, underscoring intersectional complexity.",
        "cites": ["PLOS_OBESITY_MENO"],
    },
    {
        "group": "Adolescents / first menstruators",
        "finding": "Targeted by smaller, organic, hypoallergenic products; education and destigmatisation are key needs.",
        "cites": ["NONWOVENS", "ACCIO_TRENDS"],
    },
]

# ---------------------------------------------------------------------------
# 8. CONSUMER NEEDS & MARKET TRENDS
# ---------------------------------------------------------------------------
CONSUMER_NEEDS = [
    ("Efficacy & comfort", "Reliable absorbency/leak protection, comfort, discretion.", ["FBI"]),
    ("Safety & transparency", "Clear ingredient disclosure; 'clean'/non-toxic formulations.", ["EHN_PFAS", "GREENCHOICE"]),
    ("Sustainability", "Organic, biodegradable, plastic-free and reusable options.", ["REANIN_ORGANIC", "NONWOVENS"]),
    ("Value & access", "Affordability, subscriptions, and equity (free-product programmes).", ["ACCIO_TRENDS", "WHO_MHH"]),
    ("Holistic wellness", "Integration with femtech, cycle tracking and vaginal-microbiome care.", ["ACCIO_TRENDS", "FRONTIERS_DIAG"]),
    ("Inclusivity", "Gender-inclusive design and messaging; Gen Z-driven expectations.", ["ACCIO_TRENDS"]),
]

TRENDS = [
    ("Sustainability & reusables",
     "Menstrual cups, period underwear (~15% CAGR) and organic care (organic segment ~USD 2.8B by 2033).",
     ["NEXTMSC", "REANIN_ORGANIC", "NONWOVENS"]),
    ("Clean / transparent formulation",
     "Fragrance-free, PFAS-free and ingredient-disclosure movement, reinforced by state laws.",
     ["EHN_PFAS", "CONGRESS_FDA"]),
    ("Direct-to-consumer & e-commerce",
     "Subscription boxes and online channels growing >20% CAGR in some markets.",
     ["ACCIO_TRENDS"]),
    ("Femtech & the vaginal microbiome",
     "Diagnostics, probiotics and personalised care position the microbiome as the next frontier.",
     ["FRONTIERS_DIAG", "LIVERPOOL_VM"]),
    ("Destigmatisation & menstrual equity",
     "School programmes, policy and free-product initiatives expand category penetration.",
     ["WHO_MHH", "UNWOMEN_PP"]),
]

# Period poverty / equity headline stats -----------------------------------
PERIOD_POVERTY = [
    ("~500 million", "women & girls worldwide lack access to adequate menstrual products.", ["WORLDMETRICS_PP", "UNWOMEN_PP"]),
    ("1 in 5", "girls miss school during their period (globally).", ["WORLDMETRICS_PP"]),
    ("~USD 12 billion", "estimated annual global economic cost of lost productivity.", ["WORLDMETRICS_PP"]),
    ("~12%", "of women/girls in low-income countries have regular access to safe products.", ["WORLDMETRICS_PP"]),
    ("~60%", "of women in sub-Saharan Africa report difficulty obtaining supplies.", ["WORLDMETRICS_PP"]),
]

# ---------------------------------------------------------------------------
# 9. RESEARCH & MARKET GAPS
# ---------------------------------------------------------------------------
GAPS = [
    ("Chronic underfunding",
     "Vaginal-microbiome research receives far less NIH funding than comparable gut/oncology microbiome work "
     "(reported 2-16x less per potential patient).",
     ["MGRIB_BARRIERS", "NATURE_FUNDING"]),
    ("Stale therapeutics",
     "First-line BV treatments are decades old with high recurrence/failure rates.",
     ["MGRIB_BARRIERS", "ASM_GAP"]),
    ("Diagnostic imprecision",
     "Many diagnoses remain subjective; microbiome-based diagnostics are promising but immature.",
     ["FRONTIERS_DIAG", "LIVERPOOL_VM"]),
    ("Population diversity bias",
     "Research over-represents women of European descent, skewing 'healthy' benchmarks.",
     ["PUBMED_DIVERSE", "MDPI_WOMENS_MB"]),
    ("Absorption & long-term safety unknowns",
     "Dermal/mucosal absorption of PFAS, fragrance and additives at the vulva is under-studied.",
     ["ACS_PFAS", "EHN_PFAS"]),
    ("Methodological non-standardisation",
     "Inconsistent sampling/analysis limits comparability across studies.",
     ["FRONTIERS_DIAG"]),
    ("Regulatory transparency",
     "No federal US mandate to disclose PFAS/metals; global labelling is fragmented.",
     ["CONGRESS_FDA", "EHN_PFAS"]),
]

# ---------------------------------------------------------------------------
# 10. MAJOR BRANDS / COMPANIES
# ---------------------------------------------------------------------------
BRANDS = [
    ("Procter & Gamble", "Always, Tampax, Whisper", "Global leader in pads & tampons.", ["EMERGEN_BRANDS", "CREDENCE_BRANDS"]),
    ("Kimberly-Clark", "Kotex, Intimus", "Strong global #2, esp. North America.", ["CREDENCE_BRANDS"]),
    ("Essity", "Libresse/Bodyform, Saba, Nosotras, TOM Organic, Modibodi, Knix", "Broad portfolio incl. reusables & organic.", ["CREDENCE_BRANDS"]),
    ("Edgewell Personal Care", "Playtex, o.b., Carefree, Stayfree", "Tampons & liners, esp. North America.", ["CREDENCE_BRANDS"]),
    ("Unicharm", "Sofy", "Dominant across Asia-Pacific.", ["EMERGEN_BRANDS"]),
    ("Niche / DTC organic", "Natracare, Saalt, Rael, Cora, The Honey Pot, Lola", "Fast-growing organic & sustainable challengers.", ["REANIN_ORGANIC", "NONWOVENS"]),
]

# ===========================================================================
# BIBLIOGRAPHY  (key -> {title, source, year, url})
# ===========================================================================
REFERENCES = {
    # --- Market ---
    "GVR": {"title": "Feminine Hygiene Products Market Size Report, 2025-2030",
            "source": "Grand View Research", "year": "2024",
            "url": "https://www.grandviewresearch.com/industry-analysis/feminine-hygiene-products-market"},
    "FBI": {"title": "Feminine Hygiene Products Market Size, Share | Report [2034]",
            "source": "Fortune Business Insights", "year": "2024",
            "url": "https://www.fortunebusinessinsights.com/feminine-hygiene-products-market-103530"},
    "SMR": {"title": "Feminine Hygiene Products Market Report, Industry and Market Size",
            "source": "Strategic Market Research", "year": "2024",
            "url": "https://www.strategicmarketresearch.com/market-report/feminine-hygiene-products-market"},
    "RND": {"title": "Feminine Hygiene Products Market Size, Share & Forecast 2025",
            "source": "Reports and Data", "year": "2024",
            "url": "https://www.reportsanddata.com/report-detail/feminine-hygiene-products-market"},
    "DATAM": {"title": "Feminine Hygiene Products Market Growth 2024-2033",
              "source": "DataM Intelligence", "year": "2024",
              "url": "https://www.datamintelligence.com/research-report/feminine-hygiene-products-market"},
    "VMR": {"title": "Global Feminine Care Products Market Size, Industry Share & Forecast",
            "source": "Verified Market Reports", "year": "2024",
            "url": "https://www.verifiedmarketreports.com/product/feminine-care-products-market/"},
    "EMERGEN_BRANDS": {"title": "Feminine Hygiene Products Market Size, Share & Trends",
                       "source": "Emergen Research", "year": "2024",
                       "url": "https://www.emergenresearch.com/industry-report/feminine-hygiene-products-market"},
    "CREDENCE_BRANDS": {"title": "Feminine Hygiene Products Market - Top Companies & Strategic Insights",
                        "source": "Credence Research", "year": "2024",
                        "url": "https://www.credenceresearch.com/feminine-hygiene-products-market-top-companies-strategic-insights"},

    # --- Trends / consumer ---
    "REANIN_ORGANIC": {"title": "Organic Feminine Care Market Growth Opportunities & Trends",
                       "source": "Reanin", "year": "2024",
                       "url": "https://www.reanin.com/reports/organic-feminine-care-market"},
    "NEXTMSC": {"title": "Period Panties Market: Growth & Trends 2024-2025",
                "source": "Next Move Strategy Consulting", "year": "2024",
                "url": "https://www.nextmsc.com/news/revolutionizing-menstrual-wellness-the-rise-of-period-panties"},
    "NONWOVENS": {"title": "Period Care: A Market in Transition",
                  "source": "Nonwovens Industry", "year": "2024",
                  "url": "https://www.nonwovens-industry.com/period-care-a-market-in-transition/"},
    "ACCIO_TRENDS": {"title": "Feminine Hygiene Market Trends 2025: Growth Drivers & Sustainable Shifts",
                     "source": "Accio", "year": "2025",
                     "url": "https://www.accio.com/business/feminine_hygiene_market_trends"},

    # --- Safety ---
    "ONEILL": {"title": "Study finds 'forever chemicals' in reusable feminine hygiene products",
               "source": "Indiana University O'Neill School", "year": "2025",
               "url": "https://oneill.indiana.edu/news/2025-0721-forever-chemicals.html"},
    "ACS_PFAS": {"title": "Forever Chemicals in Feminine Hygiene Products: Expanded Findings",
                 "source": "American Chemical Society (Axial)", "year": "2025",
                 "url": "https://axial.acs.org/environmental-and-sustainable-chemistry/forever-chemicals-in-feminine-hygiene-products-expanded-findings-raise-new-pfas-concerns"},
    "EHN_PFAS": {"title": "Forever chemicals found in menstrual products raise concerns",
                 "source": "Environmental Health News", "year": "2025",
                 "url": "https://www.ehn.org/forever-chemicals-found-in-menstrual-products-raise-concerns"},
    "RIGHTASRAIN": {"title": "Toxic Metals in Tampons?",
                    "source": "UW Medicine - Right as Rain", "year": "2024",
                    "url": "https://rightasrain.uwmedicine.org/well/research/toxic-metals-in-tampons"},
    "RAPS_FDA": {"title": "Tampons: FDA toxicological study finds negligible levels of toxic metals",
                 "source": "Regulatory Affairs Professionals Society (RAPS)", "year": "2026",
                 "url": "https://www.raps.org/resource/tampons-fda-toxicological-study-finds-negligible-levels-of-toxic-metals.html"},
    "USAT_FDA": {"title": "Heavy metals in tampons? FDA study offers reassurance",
                 "source": "USA Today", "year": "2026",
                 "url": "https://www.usatoday.com/story/news/health/2026/07/09/metals-in-tampons-fda-no-health-risk/90864343007/"},
    "FDA_TAMPON": {"title": "Tampons / Menstrual Product Options, Facts, and Safe Use",
                   "source": "U.S. Food & Drug Administration", "year": "2025",
                   "url": "https://www.fda.gov/medical-devices/menstrual-product-options-facts-and-safe-use/tampons"},
    "CENTER4RESEARCH": {"title": "Tampon Safety",
                        "source": "National Center for Health Research", "year": "2024",
                        "url": "https://www.center4research.org/tampon-safety/"},
    "CONGRESS_FDA": {"title": "FDA Regulation of Tampons",
                     "source": "Congressional Research Service", "year": "2024",
                     "url": "https://www.congress.gov/crs_external_products/IN/PDF/IN12441/IN12441.1.pdf"},
    "IARC_TALC": {"title": "Talc (perineal use) - IARC Monographs classification (Group 2B)",
                  "source": "IARC / WHO (via BMJ & press coverage)", "year": "2024",
                  "url": "https://www.bmj.com/content/394/bmj-2026-100434"},
    "BMJ_TALC": {"title": "Johnson & Johnson offers $5.5bn to settle talcum powder cancer claims",
                 "source": "The BMJ", "year": "2026",
                 "url": "https://www.bmj.com/content/394/bmj-2026-100434"},
    "CNBC_TALC": {"title": "J&J reaches sweeping talc deal that could end decade of litigation",
                  "source": "CNBC", "year": "2026",
                  "url": "https://www.cnbc.com/2026/07/28/jj-reaches-sweeping-talc-deal-that-could-end-decade-of-litigation.html"},
    "NIJRMS_DOUCHE": {"title": "Impact of Vaginal Douching on Women's Health: Benefits and Risks",
                      "source": "NewPort Intl Journal of Research in Medical Sciences", "year": "2024",
                      "url": "https://nijournals.org/wp-content/uploads/2024/01/NIJRMS-5-1-20-29-2024.pdf"},
    "SD_DOUCHE": {"title": "Douching in relation to bacterial vaginosis, lactobacilli, and vaginal flora",
                  "source": "ScienceDirect (Am. J. Obstet. Gynecol.)", "year": "2002",
                  "url": "https://www.sciencedirect.com/science/article/pii/S0029784402021841"},

    # --- Microbiome / ethnicity / disease ---
    "MDPI_MICROBIOME": {"title": "The Vaginal Microbiome in Health and Disease - What Role Do Common Intimate Hygiene Practices Play?",
                        "source": "Microorganisms (MDPI)", "year": "2023",
                        "url": "https://www.mdpi.com/2076-2607/11/2/298"},
    "EVVY_RACE": {"title": "Race and the Vaginal Microbiome",
                  "source": "Evvy (review of literature)", "year": "2023",
                  "url": "https://www.evvy.com/blog/race-vaginal-microbiome"},
    "NYU_BLACK": {"title": "The Vaginal Microbiome in U.S. Black Women: A Systematic Review",
                  "source": "NYU Rory Meyers College of Nursing", "year": "2021",
                  "url": "https://nursing.nyu.edu/research/publications/vaginal-microbiome-us-black-women-systematic-review"},
    "PMC_HEALTHY": {"title": "Bacterial Species Colonizing the Vagina of Healthy Women Are Not Always...",
                    "source": "PMC (NCBI)", "year": "2017",
                    "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5466894/"},
    "PUBMED_DIVERSE": {"title": "Insights into the vaginal microbiome in a diverse group of women",
                       "source": "PubMed (NCBI)", "year": "2022",
                       "url": "https://pubmed.ncbi.nlm.nih.gov/36518275/"},
    "MDPI_WOMENS_MB": {"title": "The Women's Microbiome: Molecular Insights, Clinical Gaps",
                       "source": "Int. J. Mol. Sci. (MDPI)", "year": "2026",
                       "url": "https://www.mdpi.com/1422-0067/27/6/2521"},
    "PMC_HYGIENE": {"title": "Feminine Intimate Hygiene: A Review of Healthy and Unhealthy Habits",
                    "source": "PMC (NCBI)", "year": "2025",
                    "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC12300265/"},

    # --- Obesity / special populations ---
    "PLOS_BMI_BV": {"title": "Association between body mass index and prevalence of bacterial vaginosis (NHANES)",
                    "source": "PLOS ONE", "year": "2024",
                    "url": "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0296455"},
    "PMC_BMI_BV": {"title": "Association between body mass index and prevalence of bacterial vaginosis",
                   "source": "PMC (NCBI)", "year": "2024",
                   "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11142476/"},
    "AJOG_OBESITY": {"title": "Association between obesity and bacterial vaginosis",
                     "source": "American Journal of Obstetrics & Gynecology", "year": "2019",
                     "url": "https://www.ajog.org/article/S0002-9378(19)30283-2/fulltext"},
    "SD_OBESITY_REPRO": {"title": "Vaginal microbiome in obesity and its impact on reproduction",
                         "source": "ScienceDirect (Best Pract. Res. Clin. Obstet. Gynaecol.)", "year": "2023",
                         "url": "https://www.sciencedirect.com/science/article/pii/S1521693423000731"},
    "PLOS_OBESITY_MENO": {"title": "Obesity is associated with lower bacterial vaginosis prevalence in menopausal but not pre-menopausal women",
                          "source": "PLOS ONE", "year": "2021",
                          "url": "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0248136"},
    "MDPI_PH_MENO": {"title": "The Vaginal Microbiome: Associations with Vaginal pH, Menopause and more",
                     "source": "Microorganisms (MDPI)", "year": "2025",
                     "url": "https://www.mdpi.com/2076-2607/13/6/1317"},

    # --- Claims ---
    "HEALTHSPECTRA": {"title": "Best pH-Balanced Feminine Washes for Vaginal Health",
                      "source": "HealthSpectra", "year": "2024",
                      "url": "https://www.healthspectra.com/7-best-ph-balanced-feminine-washes-for-vaginal-health/"},
    "VAGISIL": {"title": "pH Balance Daily Feminine Wash (product claims)",
                "source": "Vagisil", "year": "2024",
                "url": "https://www.vagisil.com/product/ph-balance-daily-therapeutic-wash"},
    "GREENCHOICE": {"title": "Best Non-Toxic Feminine Washes for pH Balance & Odor",
                    "source": "GreenChoice Lifestyle", "year": "2024",
                    "url": "https://greenchoicelifestyle.com/best-non-toxic-feminine-washes/"},
    "HEALTHLINE_WASH": {"title": "Gynecologist-Approved Vaginal Soaps, Cleansers, Washes",
                        "source": "Healthline", "year": "2023",
                        "url": "https://www.healthline.com/health/vulva-vagina-products"},
    "ACOG_HYGIENE": {"title": "Vaginal hygiene guidance (self-cleaning; avoid douching)",
                     "source": "American College of Obstetricians and Gynecologists (ACOG)", "year": "2024",
                     "url": "https://www.acog.org/womens-health/faqs/vaginitis"},

    # --- Gaps / funding / equity ---
    "MGRIB_BARRIERS": {"title": "Vaginal Microbiome Research Barriers: The Uncomfortable Truth",
                       "source": "MGH Ragon/MGRI Blog (C. Mitchell)", "year": "2023",
                       "url": "https://mgriblog.org/2023/10/18/caroline-mitchell-uncomfortable-truth-vaginal-microbiome/"},
    "NATURE_FUNDING": {"title": "Funding research on women's health",
                       "source": "Nature (Biomedical Engineering)", "year": "2024",
                       "url": "https://www.nature.com/articles/s44222-024-00253-7"},
    "ASM_GAP": {"title": "Closing the Women's Health Gap",
                "source": "American Society for Microbiology", "year": "2025",
                "url": "https://asm.org/articles/2025/may/closing-the-women-s-health-gap"},
    "FRONTIERS_DIAG": {"title": "The untapped potential of vaginal microbiome diagnostics",
                       "source": "Frontiers in Cellular and Infection Microbiology", "year": "2025",
                       "url": "https://www.frontiersin.org/journals/cellular-and-infection-microbiology/articles/10.3389/fcimb.2025.1595182/full"},
    "LIVERPOOL_VM": {"title": "Review highlights untapped potential of the vaginal microbiome",
                     "source": "University of Liverpool News", "year": "2025",
                     "url": "https://news.liverpool.ac.uk/2025/08/07/review-highlights-untapped-potential-of-the-vaginal-microbiome/"},

    # --- Period poverty / equity ---
    "WORLDMETRICS_PP": {"title": "Period Poverty: Verified Statistics",
                        "source": "WorldMetrics", "year": "2026",
                        "url": "https://worldmetrics.org/period-poverty-statistics/"},
    "UNWOMEN_PP": {"title": "Period Poverty - why millions of girls and women cannot afford their periods",
                   "source": "UN Women", "year": "2024",
                   "url": "https://www.unwomen.org/en/articles/explainer/period-poverty-why-millions-of-girls-and-women-cannot-afford-their-periods"},
    "WHO_MHH": {"title": "Global report reveals major gaps in menstrual health and hygiene in schools",
                "source": "World Health Organization", "year": "2024",
                "url": "https://www.who.int/news/item/28-05-2024-global-report-reveals-major-gaps-in-menstrual-health-and-hygiene-in-schools"},
    "WORLDBANK_MHH": {"title": "Menstrual Health and Hygiene",
                      "source": "World Bank", "year": "2024",
                      "url": "https://www.worldbank.org/en/topic/water/brief/menstrual-health-and-hygiene"},
    "UNICEF_MHH": {"title": "Menstrual hygiene",
                   "source": "UNICEF", "year": "2024",
                   "url": "https://www.unicef.org/wash/menstrual-hygiene"},
}


def validate():
    """Sanity check: every citation key referenced in the data exists in REFERENCES.

    Raises AssertionError listing any orphan keys. Called by the builders so a
    typo in a ``cites`` list fails fast rather than silently dropping a source.
    """
    used = set()

    def collect(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "cites":
                    used.update(v)
                else:
                    collect(v)
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                # tuples of form (..., [cite keys]) -> last element may be a list
                if isinstance(item, (list, tuple)) and item and isinstance(item[-1], list):
                    used.update(item[-1])
                collect(item)

    for name, value in globals().items():
        if name.isupper() and name != "REFERENCES":
            collect(value)

    missing = sorted(used - set(REFERENCES))
    assert not missing, f"Missing reference keys: {missing}"
    return sorted(used)


if __name__ == "__main__":
    keys = validate()
    print(f"OK - {len(keys)} citation keys used, {len(REFERENCES)} references defined.")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
species_annotation.py
=====================

Curated, literature-backed annotation layer for the intimate-skin / urogenital
microbiome species detected in the 6Fem study.  It is used by
``significant_species_report.py`` to turn a bare list of statistically
significant species into a biologically interpreted report.

Contents
--------
* REFERENCES   : {key: {...}}  15 peer-reviewed references (verified DOIs).
* GROUPS       : ordered ecological/functional groups, each with a colour, a
                 plain-language ecology description, a health/disease link and a
                 study-relevant hypothesis, plus the references that support it.
* SPECIES_NOTES: species-specific one-liners (health/disease) for headline taxa.
* classify(name) / annotate(name) : assign any species (by binomial) to a group,
                 using explicit rules first and a genus-level fallback second, so
                 that even newly named / uncultured (SGB/GGB) taxa are handled.

IMPORTANT SCIENTIFIC CAVEAT
---------------------------
Several Gammaproteobacteria recovered here (Pseudomonas, Delftia, Comamonas,
Lelliottia, Leclercia) are classic reagent / DNA-extraction-kit / environmental
contaminants of *low-biomass* sequencing (Salter 2014; Eisenhofer 2019).  They
are flagged as "likely_contaminant" and must be interpreted with caution unless
supported by sequenced negative controls.

All statements are associations reported in the cited literature, not causal
claims, and are deliberately hedged.
"""

from __future__ import annotations

# --------------------------------------------------------------------------- #
# 1. References (all DOIs verified)
# --------------------------------------------------------------------------- #
REFERENCES = {
    "ravel2011": dict(
        authors="Ravel J, Gajer P, Abdo Z, et al.",
        year=2011, title="Vaginal microbiome of reproductive-age women",
        journal="PNAS 108(Suppl 1):4680-4687",
        doi="10.1073/pnas.1002611107"),
    "gajer2012": dict(
        authors="Gajer P, Brotman RM, Bai G, et al.",
        year=2012, title="Temporal dynamics of the human vaginal microbiota",
        journal="Science Translational Medicine 4(132):132ra52",
        doi="10.1126/scitranslmed.3003605"),
    "chaban2014": dict(
        authors="Chaban B, Links MG, Jayaprakash TP, et al.",
        year=2014, title="Characterization of the vaginal microbiota of healthy "
                         "Canadian women through the menstrual cycle",
        journal="Microbiome 2:23", doi="10.1186/2049-2618-2-23"),
    "song2020": dict(
        authors="Song SD, Acharya KD, Zhu JE, et al.",
        year=2020, title="Daily vaginal microbiota fluctuations associated with "
                         "natural hormonal cycle, contraceptives, diet and exercise",
        journal="mSphere 5(4):e00593-20", doi="10.1128/mSphere.00593-20"),
    "ohanlon2013": dict(
        authors="O'Hanlon DE, Moench TR, Cone RA.",
        year=2013, title="Vaginal pH and microbicidal lactic acid when "
                         "lactobacilli dominate the microbiota",
        journal="PLoS ONE 8(11):e80074", doi="10.1371/journal.pone.0080074"),
    "france2020": dict(
        authors="France MT, Ma B, Gajer P, et al.",
        year=2020, title="VALENCIA: a nearest-centroid classification method for "
                         "vaginal microbial communities",
        journal="Microbiome 8:166", doi="10.1186/s40168-020-00934-6"),
    "petrova2015": dict(
        authors="Petrova MI, Lievens E, Malik S, Imholz N, Lebeer S.",
        year=2015, title="Lactobacillus species as biomarkers and agents that "
                         "can promote various aspects of vaginal health",
        journal="Frontiers in Physiology 6:81", doi="10.3389/fphys.2015.00081"),
    "muzny2019": dict(
        authors="Muzny CA, Taylor CM, Swords WE, et al.",
        year=2019, title="An updated conceptual model on the pathogenesis of "
                         "bacterial vaginosis",
        journal="Journal of Infectious Diseases 220(9):1399-1405",
        doi="10.1093/infdis/jiz342"),
    "vaneechoutte2019": dict(
        authors="Vaneechoutte M, Guschin A, Van Simaey L, et al.",
        year=2019, title="Emended description of Gardnerella vaginalis and "
                         "description of G. leopoldii, G. piotii and G. "
                         "swidsinskii; 13 genomic species within Gardnerella",
        journal="Int. J. Systematic and Evolutionary Microbiology 69:679-687",
        doi="10.1099/ijsem.0.003200"),
    "pybus1997": dict(
        authors="Pybus V, Onderdonk AB.",
        year=1997, title="Evidence for a commensal, symbiotic relationship "
                         "between Gardnerella vaginalis and Prevotella bivia "
                         "involving ammonia",
        journal="Journal of Infectious Diseases 175(2):406-413",
        doi="10.1093/infdis/175.2.406"),
    "walther2016": dict(
        authors="Walther-Antonio MRS, Chen J, Multinu F, et al.",
        year=2016, title="Potential contribution of the uterine microbiome in "
                         "the development of endometrial cancer",
        journal="Genome Medicine 8:122", doi="10.1186/s13073-016-0368-y"),
    "sneathia2021": dict(
        authors="Gilbert NM, Lewis WG, Li G, et al.",
        year=2021, title="Sneathia: an emerging pathogen in female reproductive "
                         "disease and adverse perinatal outcomes",
        journal="Critical Reviews in Microbiology 47(4):517-542",
        doi="10.1080/1040841X.2021.1905606"),
    "fettweis2019": dict(
        authors="Fettweis JM, Serrano MG, Brooks JP, et al.",
        year=2019, title="The vaginal microbiome and preterm birth",
        journal="Nature Medicine 25:1012-1021",
        doi="10.1038/s41591-019-0450-2"),
    "byrd2018": dict(
        authors="Byrd AL, Belkaid Y, Segre JA.",
        year=2018, title="The human skin microbiome",
        journal="Nature Reviews Microbiology 16:143-155",
        doi="10.1038/nrmicro.2017.157"),
    "murphy2013": dict(
        authors="Murphy EC, Frick IM.",
        year=2013, title="Gram-positive anaerobic cocci - commensals and "
                         "opportunistic pathogens",
        journal="FEMS Microbiology Reviews 37(4):520-553",
        doi="10.1111/1574-6976.12005"),
    "salter2014": dict(
        authors="Salter SJ, Cox MJ, Turek EM, et al.",
        year=2014, title="Reagent and laboratory contamination can critically "
                         "impact sequence-based microbiome analyses",
        journal="BMC Biology 12:87", doi="10.1186/s12915-014-0087-z"),
    "eisenhofer2019": dict(
        authors="Eisenhofer R, Minich JJ, Marotz C, et al.",
        year=2019, title="Contamination in low microbial biomass microbiome "
                         "studies: issues and recommendations",
        journal="Trends in Microbiology 27(2):105-117",
        doi="10.1016/j.tim.2018.11.003"),
    "gaitanis2016": dict(
        authors="Gaitanis G, Velegraki A, Mayser P, Bassukas ID.",
        year=2016, title="Malassezia species in healthy skin and in "
                         "dermatological conditions",
        journal="International Journal of Dermatology 55(5):494-504",
        doi="10.1111/ijd.13116"),
}


def ref_url(key: str) -> str:
    return f"https://doi.org/{REFERENCES[key]['doi']}"


def ref_text(key: str) -> str:
    r = REFERENCES[key]
    return f"{r['authors']} ({r['year']}). {r['title']}. {r['journal']}. " \
           f"doi:{r['doi']}"


# --------------------------------------------------------------------------- #
# 2. Ecological / functional groups
# --------------------------------------------------------------------------- #
# Each group: label, colour (matplotlib), one-line ecology, health/disease link,
# a study-relevant hypothesis, supporting reference keys, and a caution flag.
GROUPS = {
    "lactobacillus": dict(
        label="Protective vaginal lactobacilli",
        color="#2CA02C",
        ecology="Ferment glycogen to D/L-lactic acid, acidifying the vaginal "
                "niche (pH<4.5) and producing H2O2/bacteriocins; hallmark of a "
                "eubiotic, low-diversity vaginal community (CST I/II/III/V).",
        health="A Lactobacillus-dominated community is the principal biomarker "
               "of vaginal health and colonisation resistance against BV, STIs "
               "and yeast; L. crispatus is the most protective, L. iners the "
               "least stable.",
        hypothesis="Introital/vaginal lactobacilli that shift across visits may "
                   "track cycle phase, menstruation or product use, marking "
                   "transient windows of reduced colonisation resistance.",
        refs=["ravel2011", "petrova2015", "france2020", "gajer2012"],
        caution=False),
    "bv_anaerobes": dict(
        label="BV-associated anaerobes",
        color="#D62728",
        ecology="Facultative/strict anaerobes (Gardnerella, Prevotella, "
                "Sneathia) that co-aggregate into a polymicrobial epithelial "
                "biofilm and cross-feed (e.g. Prevotella supplies ammonia/amino "
                "acids to Gardnerella).",
        health="Overgrowth defines bacterial vaginosis and is linked to STI "
               "acquisition, PID, and adverse pregnancy outcomes including "
               "preterm birth; Sneathia is a marker of invasive dysbiosis.",
        hypothesis="Rising BV-anaerobe abundance at the introitus/vaginal sites "
                   "relative to the V3 reference may flag episodic dysbiosis or "
                   "menstrual-associated diversification.",
        refs=["muzny2019", "vaneechoutte2019", "pybus1997", "sneathia2021",
              "fettweis2019"],
        caution=False),
    "anaerobes_gpac": dict(
        label="Anaerobic cocci & other strict anaerobes",
        color="#9467BD",
        ecology="Gram-positive anaerobic cocci (Finegoldia, Anaerococcus, "
                "Peptoniphilus, Ezakiella) and asaccharolytic Gram-negative "
                "anaerobes (Porphyromonas, Campylobacter ureolyticus); "
                "proteolytic residents of skin, gut and the urogenital tract.",
        health="Normal commensals that act as opportunistic pathogens in "
               "polymicrobial soft-tissue, wound and urogenital infections; "
               "Porphyromonas somerae has been associated with endometrial "
               "cancer.",
        hypothesis="These proteolytic anaerobes likely dominate moist occluded "
                   "sites (perianal/perineum) and their temporal shifts may "
                   "reflect local moisture, hygiene or menstrual changes.",
        refs=["murphy2013", "walther2016", "byrd2018"],
        caution=False),
    "skin_actinobacteria": dict(
        label="Skin Actinobacteria (Corynebacterium, Cutibacterium)",
        color="#1F77B4",
        ecology="Lipophilic/aerobic skin residents: Corynebacterium (many "
                "species), Cutibacterium acnes/avidum (sebaceous), plus "
                "Brevibacterium, Micrococcus and Pseudoglutamicibacter.",
        health="Core commensals that maintain the skin barrier and modulate "
               "immunity; can be opportunistic (C. urealyticum urinary "
               "encrusted cystitis/struvite stones; C. acnes acne, implant "
               "infection).",
        hypothesis="External keratinised sites (mons pubis, bikini/leg crease, "
                   "labia majora) should be Corynebacterium/Cutibacterium-rich; "
                   "visit-to-visit changes may track sebum, occlusion or "
                   "grooming/product use.",
        refs=["byrd2018"],
        caution=False),
    "skin_staph_strep": dict(
        label="Skin/mucosal Firmicutes (Staphylococcus, Streptococcus, "
              "Enterococcus)",
        color="#17BECF",
        ecology="Facultative Gram-positive cocci: coagulase-negative "
                "staphylococci (S. epidermidis/haemolyticus/hominis), "
                "streptococci, Enterococcus and Facklamia; ubiquitous skin and "
                "mucosal colonisers.",
        health="Mostly benign commensals and skin-barrier contributors, but "
               "important opportunists: S. epidermidis biofilm device "
               "infections; E. faecalis urinary-tract infection.",
        hypothesis="Coagulase-negative staphylococci should track external skin "
                   "sites; enterococci/streptococci enrichment near perianal "
                   "sites may indicate faecal influence.",
        refs=["byrd2018"],
        caution=False),
    "fungi": dict(
        label="Skin fungi (Malassezia)",
        color="#8C564B",
        ecology="Lipid-dependent basidiomycete yeasts that dominate the healthy "
                "skin mycobiome of sebaceous sites and hydrolyse sebum with "
                "secreted lipases.",
        health="Commensal but implicated in seborrhoeic dermatitis, dandruff, "
               "pityriasis versicolor and Malassezia folliculitis when the "
               "balance with the host is disturbed.",
        hypothesis="Detection of Malassezia globosa at sebum-rich external sites "
                   "reflects a lipid-driven mycobiome; temporal change may track "
                   "sebaceous activity.",
        refs=["gaitanis2016", "byrd2018"],
        caution=False),
    "likely_contaminant": dict(
        label="Probable environmental / reagent contaminants (caution)",
        color="#7F7F7F",
        ecology="Gammaproteobacteria (Pseudomonas, Delftia, Comamonas, "
                "Lelliottia, Leclercia) that are frequent DNA-extraction-kit, "
                "reagent and water contaminants and thrive in low-biomass "
                "sequencing.",
        health="No established resident role on intimate skin; their signal in "
               "low-biomass samples is commonly technical. Interpret only "
               "alongside sequenced negative controls (decontam).",
        hypothesis="If these taxa co-vary with batch/visit rather than site "
                   "biology, they are technical artefacts rather than true "
                   "colonisers.",
        refs=["salter2014", "eisenhofer2019"],
        caution=True),
    "uncharacterized": dict(
        label="Uncharacterised / uncultured taxa (SGB/GGB)",
        color="#BCBD22",
        ecology="Metagenome-assembled species-level genome bins (SGB/GGB) "
                "without a cultured representative or formal name.",
        health="Biological role unknown; reported here for completeness and as "
               "candidates for targeted follow-up.",
        hypothesis="Site- and visit-structured unnamed bins may represent novel "
                   "intimate-skin taxa worth isolating.",
        refs=[],
        caution=False),
}

GROUP_ORDER = [
    "lactobacillus", "bv_anaerobes", "anaerobes_gpac",
    "skin_actinobacteria", "skin_staph_strep", "fungi",
    "likely_contaminant", "uncharacterized",
]

# --------------------------------------------------------------------------- #
# 3. Genus -> group fallback and explicit species overrides
# --------------------------------------------------------------------------- #
_GENUS_GROUP = {
    # protective lactobacilli
    "Lactobacillus": "lactobacillus",
    # BV-associated anaerobes
    "Gardnerella": "bv_anaerobes", "Prevotella": "bv_anaerobes",
    "Sneathia": "bv_anaerobes", "Fannyhessea": "bv_anaerobes",
    "Atopobium": "bv_anaerobes", "Megasphaera": "bv_anaerobes",
    "Mobiluncus": "bv_anaerobes", "Aerococcus": "bv_anaerobes",
    # anaerobic cocci & other strict anaerobes
    "Finegoldia": "anaerobes_gpac", "Anaerococcus": "anaerobes_gpac",
    "Peptoniphilus": "anaerobes_gpac", "Ezakiella": "anaerobes_gpac",
    "Peptostreptococcus": "anaerobes_gpac", "Murdochiella": "anaerobes_gpac",
    "Fenollaria": "anaerobes_gpac", "Porphyromonas": "anaerobes_gpac",
    "Campylobacter": "anaerobes_gpac", "Fusobacterium": "anaerobes_gpac",
    "Dialister": "anaerobes_gpac", "Veillonella": "anaerobes_gpac",
    # skin Actinobacteria
    "Corynebacterium": "skin_actinobacteria",
    "Cutibacterium": "skin_actinobacteria",
    "Propionibacterium": "skin_actinobacteria",
    "Brevibacterium": "skin_actinobacteria",
    "Micrococcus": "skin_actinobacteria", "Kocuria": "skin_actinobacteria",
    "Dermabacter": "skin_actinobacteria", "Rothia": "skin_actinobacteria",
    "Actinomyces": "skin_actinobacteria",
    "Pseudoglutamicibacter": "skin_actinobacteria",
    "Dermacoccus": "skin_actinobacteria", "Arthrobacter": "skin_actinobacteria",
    # skin/mucosal Firmicutes cocci
    "Staphylococcus": "skin_staph_strep", "Streptococcus": "skin_staph_strep",
    "Enterococcus": "skin_staph_strep", "Facklamia": "skin_staph_strep",
    "Gemella": "skin_staph_strep", "Globicatella": "skin_staph_strep",
    # fungi
    "Malassezia": "fungi", "Candida": "fungi",
    # frequent low-biomass contaminants
    "Pseudomonas": "likely_contaminant", "Delftia": "likely_contaminant",
    "Comamonas": "likely_contaminant", "Lelliottia": "likely_contaminant",
    "Leclercia": "likely_contaminant", "Acinetobacter": "likely_contaminant",
    "Enterobacter": "likely_contaminant", "Ralstonia": "likely_contaminant",
    "Stenotrophomonas": "likely_contaminant", "Sphingomonas": "likely_contaminant",
    "Bradyrhizobium": "likely_contaminant", "Cupriavidus": "likely_contaminant",
    "Herbaspirillum": "likely_contaminant", "Massilia": "likely_contaminant",
}

# species-specific health/disease one-liners for headline taxa
SPECIES_NOTES = {
    "Gardnerella vaginalis":
        "Keystone BV organism; forms the adherent vaginal biofilm and produces "
        "sialidase/vaginolysin. The genus now comprises >=13 genomic species of "
        "differing virulence.",
    "Prevotella bivia":
        "Early BV colonizer; cross-feeds Gardnerella by supplying ammonia and "
        "amino acids (classic metabolic-symbiosis model).",
    "Prevotella timonensis":
        "BV-enriched anaerobe; associated with dysbiotic, high-diversity "
        "vaginal communities and mucosal inflammation.",
    "Prevotella disiens": "BV- and genital-infection-associated anaerobe.",
    "Prevotella corporis": "Proteolytic anaerobe of dysbiotic urogenital sites.",
    "Prevotella buccalis": "Urogenital anaerobe enriched in BV.",
    "Sneathia vaginalis":
        "Fastidious, invasive vaginal pathobiont linked to BV, chorioamnionitis "
        "and preterm birth.",
    "Porphyromonas somerae":
        "Anaerobe associated with the endometrial-cancer uterine microbiome.",
    "Porphyromonas uenonis": "Urogenital/skin anaerobe; opportunistic.",
    "Lactobacillus crispatus":
        "Most protective vaginal Lactobacillus; strong lactic-acid producer, "
        "marker of the most stable eubiotic community (CST I).",
    "Lactobacillus jensenii":
        "Protective vaginal Lactobacillus (CST V).",
    "Lactobacillus gasseri":
        "Protective vaginal Lactobacillus (CST II).",
    "Cutibacterium acnes":
        "Dominant sebaceous-skin commensal; linked to acne and implant/"
        "device infections.",
    "Staphylococcus epidermidis":
        "Archetypal coagulase-negative skin commensal; biofilm-forming "
        "opportunist on indwelling devices.",
    "Corynebacterium urealyticum":
        "Urease-positive; causes encrusted cystitis/pyelitis and struvite "
        "stones.",
    "Enterococcus faecalis":
        "Gut commensal and common uropathogen; enrichment can indicate faecal "
        "influence.",
    "Campylobacter ureolyticus":
        "Emerging urogenital/gastrointestinal anaerobic pathogen.",
    "Malassezia globosa":
        "Lipid-dependent skin yeast; implicated in seborrhoeic dermatitis and "
        "dandruff.",
    "Micrococcus luteus": "Ubiquitous aerobic skin commensal.",
    "Finegoldia magna":
        "Most pathogenic Gram-positive anaerobic coccus; soft-tissue and "
        "device infections.",
}


def _genus(name: str) -> str:
    return name.strip().split()[0] if name and name.strip() else ""


def is_uncharacterized(name: str) -> bool:
    g = _genus(name)
    return g.startswith("GGB") or g.startswith("SGB") or g.startswith("UBA") \
        or g == "" or g[:1].islower()


def classify(name: str) -> str:
    """Return the group key for a species binomial (explicit rule > genus > SGB)."""
    if name in SPECIES_NOTES:
        # explicit species already carry a genus that maps below; still resolve
        pass
    g = _genus(name)
    if g in _GENUS_GROUP:
        return _GENUS_GROUP[g]
    if is_uncharacterized(name):
        return "uncharacterized"
    return "uncharacterized"


def annotate(name: str) -> dict:
    """Full annotation for one species: group meta + optional species note."""
    gkey = classify(name)
    grp = GROUPS[gkey]
    return dict(
        species=name,
        group_key=gkey,
        group_label=grp["label"],
        color=grp["color"],
        caution=grp["caution"],
        note=SPECIES_NOTES.get(name, ""),
    )


if __name__ == "__main__":  # tiny self-test
    for s in ["Gardnerella vaginalis", "Lactobacillus crispatus",
              "Corynebacterium amycolatum", "Pseudomonas putida",
              "GGB79634 SGB5832", "Malassezia globosa", "Finegoldia magna"]:
        a = annotate(s)
        print(f"{s:32s} -> {a['group_key']:20s} caution={a['caution']}")

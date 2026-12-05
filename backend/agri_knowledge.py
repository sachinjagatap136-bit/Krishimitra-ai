"""Curated Indian agricultural knowledge base for crops, diseases, soil, fertilizers, KVKs, and MSP benchmarks."""

from __future__ import annotations

SUPPORTED_CROPS = [
    "Sweet Potato",
    "Tomato",
    "Potato",
    "Rice",
    "Wheat",
    "Cotton",
    "Onion",
    "Chilli",
    "Maize",
    "Banana",
]

# Disease library keyed by crop -> list of common Indian crop diseases
DISEASE_LIBRARY: dict[str, list[dict]] = {
    "Sweet Potato": [
        {
            "name": "Sweet Potato Feathery Mottle / Leaf Curl Viral Complex",
            "simple_explanation": "A viral infection spread mainly by tiny insects (aphids and whiteflies) or infected vine cuttings, causing mottled patterns, puckering, and stunted vines.",
            "causes": [
                "Planting vine cuttings taken from infected mother plants",
                "Sap-sucking aphids and whiteflies carrying virus from nearby weeds",
            ],
            "symptoms": [
                "Yellowish feather-like or ring patterns along leaf veins",
                "Leaf curling, crinkling, and smaller new leaves",
                "Reduced tuber size at harvest",
            ],
            "visual_tags": ["yellow", "curl", "mottle", "mosaic"],
            "organic_treatment": [
                "Uproot and destroy severely infected vines early so insects cannot spread the virus",
                "Spray Neem oil (3–5 ml per litre of water) every 7–10 days to control aphids and whiteflies",
                "Install yellow sticky traps (8–10 per acre) to catch flying vectors",
            ],
            "chemical_treatment": [
                "Control insect vectors if infestation is severe using Imidacloprid 17.8% SL (0.3 ml/litre) as advised by local KVK",
                "Note: Chemical sprays cannot cure an existing virus in a plant; focus on stopping spread to healthy vines",
            ],
            "prevention": [
                "Always select healthy, certified virus-free vine cuttings",
                "Keep field bunds free of morning glory weeds that harbor viruses",
                "Avoid reusing cuttings from stunted plants",
            ],
        },
        {
            "name": "Sweet Potato Leaf Spot / Alternaria Blight",
            "simple_explanation": "A fungal disease common during warm humid weather that creates dark brown spots with concentric rings on older leaves.",
            "causes": [
                "Alternaria fungus surviving on old crop residue in soil",
                "High humidity, morning dew, and overhead watering wetting leaves",
            ],
            "symptoms": [
                "Dark brown circular spots with target-like rings on leaves",
                "Yellow halo around brown spots",
                "Leaves drying and dropping early in severe cases",
            ],
            "visual_tags": ["brown", "dark_spot", "ring", "blight"],
            "organic_treatment": [
                "Remove heavily spotted lower leaves to improve airflow",
                "Spray Trichoderma viride or Pseudomonas fluorescens (5 g/litre) preventively",
                "Avoid wetting foliage in the evening",
            ],
            "chemical_treatment": [
                "Spray Mancozeb 75% WP (2.5 g/litre) or Copper Oxychloride (3 g/litre) at 10-day intervals if spreading rapidly",
            ],
            "prevention": [
                "Practice 2–3 year crop rotation with legumes or cereals",
                "Plant on raised ridges for good drainage",
                "Clear old vines after harvest",
            ],
        },
        {
            "name": "Sweet Potato Weevil & Tuber Rot Risk",
            "simple_explanation": "Damage caused by sweet potato weevil larvae boring into tubers and secondary fungal rot when soil cracks open.",
            "causes": [
                "Dry soil cracking that lets weevils reach underground tubers",
                "Infected planting slips or continuous sweet potato cultivation",
            ],
            "symptoms": [
                "Yellowing and wilting of vines near the base",
                "Small holes and dark bitter tunnels inside tubers",
            ],
            "visual_tags": ["wilt", "hole", "rot"],
            "organic_treatment": [
                "Earth up soil around the base of vines to seal soil cracks",
                "Use sweet potato weevil pheromone traps (1 trap per 100 sq.m)",
                "Dip vine cuttings in Beauveria bassiana or neem solution before planting",
            ],
            "chemical_treatment": [
                "Follow KVK-recommended soil drenching only in severe hotspot fields; harvest promptly at maturity",
            ],
            "prevention": [
                "Dip healthy vine cuttings before planting",
                "Maintain even soil moisture so cracks do not form",
                "Harvest on time; delayed harvesting increases weevil damage",
            ],
        },
    ],
    "Tomato": [
        {
            "name": "Tomato Early Blight (Alternaria solani)",
            "simple_explanation": "A very common fungal infection starting on older lower leaves, forming dark brown 'bull's-eye' rings.",
            "causes": [
                "Warm temperatures (24–29°C) with frequent rain or heavy dew",
                "Fungus splashing from soil onto lower leaves",
            ],
            "symptoms": [
                "Dark brown spots with concentric rings on older lower leaves",
                "Yellowing around spots causing leaves to dry up",
                "Dark sunken spots near fruit stem",
            ],
            "visual_tags": ["brown", "dark_spot", "yellow"],
            "organic_treatment": [
                "Prune lowest leaves touching the soil and mulch with dry straw",
                "Spray Copper-based bio-fungicide or Trichoderma + Pseudomonas mix (5 g/litre)",
                "Water at the root zone (drip/furrow) rather than splashing leaves",
            ],
            "chemical_treatment": [
                "Spray Mancozeb 75% WP (2.5 g/litre) or Azoxystrobin + Difenoconazole as per local agri-officer label",
            ],
            "prevention": [
                "Stake tomato plants so leaves stay off wet soil",
                "Use mulching to block soil splash",
                "Rotate tomato with non-solanaceous crops like maize or pulses",
            ],
        },
        {
            "name": "Tomato Leaf Curl Virus (ToLCV)",
            "simple_explanation": "A serious viral disease spread by whiteflies that causes upward cupping of leaves and poor fruiting.",
            "causes": [
                "Whitefly insects feeding on tender leaves and transmitting the virus",
                "Hot dry weather favoring rapid whitefly breeding",
            ],
            "symptoms": [
                "Leaves curl upward or downward and look thick/leathery",
                "Yellowing of leaf margins and stunted bushy plant growth",
                "Flowers drop without setting fruit",
            ],
            "visual_tags": ["yellow", "curl", "stunted"],
            "organic_treatment": [
                "Remove infected plants early in the first 30 days to protect the rest of the crop",
                "Spray Neem oil 1500 ppm (3–5 ml/litre) + soap sticker on leaf undersides",
                "Hang 10–12 yellow sticky traps per acre",
            ],
            "chemical_treatment": [
                "Control whitefly early using Thiamethoxam 25% WG (0.3 g/litre) or Diafenthiuron as recommended by KVK",
            ],
            "prevention": [
                "Grow ToLCV-tolerant hybrids (e.g., Arka Rakshak, Arka Samrat)",
                "Raise seedlings under 40-mesh insect-proof nylon net",
                "Plant 2 rows of marigold or maize as barrier crop",
            ],
        },
        {
            "name": "Tomato Late Blight",
            "simple_explanation": "A fast-spreading water-mold disease during cool, cloudy, rainy weather that causes dark water-soaked patches.",
            "causes": [
                "Cool, misty, rainy weather (15–22°C) with high humidity >85%",
                "Phytophthora infestans spores carried by wind and rain",
            ],
            "symptoms": [
                "Irregular greenish-black water-soaked patches on leaves and stems",
                "White cottony growth on leaf undersides in humid mornings",
                "Firm brown rot on green or ripe fruits",
            ],
            "visual_tags": ["black", "white_mold", "water_soaked", "brown"],
            "organic_treatment": [
                "Immediately remove and bury infected leaves/fruits away from the field",
                "Improve air circulation by staking and wider spacing",
                "Apply preventive Copper Oxychloride (2.5–3 g/litre) before rains",
            ],
            "chemical_treatment": [
                "In high-risk weather, apply Metalaxyl + Mancozeb (2 g/litre) or Cymoxanil + Mancozeb immediately after consulting KVK",
            ],
            "prevention": [
                "Avoid planting near potato fields",
                "Do not irrigate during cloudy evenings",
                "Scout daily when continuous rain is forecast",
            ],
        },
    ],
    "Potato": [
        {
            "name": "Potato Late Blight",
            "simple_explanation": "The most destructive potato disease in cool damp weather, rapidly blackening leaves and rotting tubers.",
            "causes": [
                "Phytophthora infestans thriving in cool (12–20°C), foggy, or rainy conditions",
                "Infected seed tubers planted without sorting",
            ],
            "symptoms": [
                "Dark brown-black water-soaked blotches at leaf tips and edges",
                "White downy ring on underside of leaves",
                "Rotting smell in severely affected fields",
            ],
            "visual_tags": ["black", "brown", "white_mold"],
            "organic_treatment": [
                "Earth up ridges properly so spores cannot wash down onto tubers",
                "Spray preventive Copper Oxychloride (3 g/litre) when fog/rain starts",
            ],
            "chemical_treatment": [
                "Spray Mancozeb (2.5 g/litre) preventively or Cymoxanil + Mancozeb / Dimethomorph at first sign per ICAR-CPRI advisory",
            ],
            "prevention": [
                "Use disease-free certified seed tubers (e.g., Kufri Jyoti, Kufri Bahar)",
                "Destroy cull piles of leftover potatoes near fields",
            ],
        },
        {
            "name": "Potato Early Blight",
            "simple_explanation": "A fungal leaf spot disease occurring during warm weather or when plants lack nitrogen/potash.",
            "causes": [
                "Nutrient stress (low nitrogen/potassium) weakening older leaves",
                "Alternaria fungus surviving in soil debris",
            ],
            "symptoms": [
                "Small dark brown spots with concentric rings on older leaves",
                "Yellowing between spots",
            ],
            "visual_tags": ["brown", "yellow", "dark_spot"],
            "organic_treatment": [
                "Apply balanced vermicompost + potash so plants stay vigorous",
                "Spray Trichoderma harzianum or neem-based bio-fungicide",
            ],
            "chemical_treatment": [
                "Spray Mancozeb 75% WP (2 g/litre) or Chlorothalonil if >5% foliage is affected",
            ],
            "prevention": [
                "Ensure balanced fertilizer application",
                "Irrigate adequately without drought stress",
            ],
        },
    ],
    "Rice": [
        {
            "name": "Rice Blast (Leaf & Neck Blast)",
            "simple_explanation": "A fungal disease creating diamond-shaped grey-white spots on rice leaves; if it hits the panicle neck, grains turn empty.",
            "causes": [
                "Excess urea (nitrogen) fertilizer making leaves overly lush and soft",
                "Cool nights, heavy dew, and prolonged leaf wetness",
            ],
            "symptoms": [
                "Spindle/diamond-shaped spots with grey center and dark brown border",
                "Drying of leaves looking like burn patches from afar",
                "Blackening at panicle neck causing white empty chaffy panicles",
            ],
            "visual_tags": ["brown", "grey", "white", "diamond"],
            "organic_treatment": [
                "Stop excess Urea top-dressing immediately; apply balanced Potash",
                "Spray Pseudomonas fluorescens (10 g/litre) as preventive bio-control",
            ],
            "chemical_treatment": [
                "Spray Tricyclazole 75% WP (0.6 g/litre) or Isoprothiolane as per KVK/agri-department guidance",
            ],
            "prevention": [
                "Treat seeds with Pseudomonas or Carbendazim before sowing",
                "Avoid excess nitrogen; split Urea into 3 doses",
                "Grow blast-tolerant varieties suited to your district",
            ],
        },
        {
            "name": "Rice Brown Spot",
            "simple_explanation": "A fungal disease strongly linked to poor or nutrient-deficient soil (low potash/zinc/organic matter).",
            "causes": [
                "Soil nutrient deficiency (especially potassium, zinc, silicon)",
                "Water stress or salinity stress",
            ],
            "symptoms": [
                "Many small oval sesame-seed-like brown spots on leaves",
                "Yellow halo around spots and discolored grains",
            ],
            "visual_tags": ["brown", "yellow", "dark_spot"],
            "organic_treatment": [
                "Improve soil health with FYM/compost and green manure",
                "Correct Zinc deficiency with Zinc Sulphate (if soil test shows low Zn)",
            ],
            "chemical_treatment": [
                "Spray Propiconazole (1 ml/litre) or Mancozeb (2.5 g/litre) if severe",
            ],
            "prevention": [
                "Use healthy seeds and hot-water/bio-agent seed treatment",
                "Apply balanced NPK + micronutrients",
            ],
        },
        {
            "name": "Rice Bacterial Leaf Blight (BLB)",
            "simple_explanation": "A bacterial infection causing yellow-white wavy stripes starting from leaf tips and drying downward.",
            "causes": [
                "High wind and rain causing tiny leaf wounds where bacteria enter",
                "High nitrogen fertilizer and stagnant deep water",
            ],
            "symptoms": [
                "Water-soaked yellow stripes along leaf edges turning straw-white",
                "Milky bacterial ooze drops on morning leaves",
            ],
            "visual_tags": ["yellow", "white", "stripe"],
            "organic_treatment": [
                "Drain excess standing water from the paddy field for 3–4 days",
                "Skip nitrogen top-dressing until symptoms stop",
                "Spray fresh cow dung extract (20 g/litre strained) or Pseudomonas spray",
            ],
            "chemical_treatment": [
                "Consult KVK before spraying Copper Oxychloride (2.5 g/litre); antibiotics should only be used if officially advised",
            ],
            "prevention": [
                "Avoid clipping seedling leaf tips before transplanting",
                "Keep field bunds clean and avoid water flowing from infected upstream fields",
            ],
        },
    ],
    "Wheat": [
        {
            "name": "Wheat Yellow / Brown Rust",
            "simple_explanation": "A wind-borne fungal disease producing bright yellow or orange-brown powder stripes on wheat leaves.",
            "causes": [
                "Cool humid winter mornings (10–20°C) with dew",
                "Susceptible wheat varieties",
            ],
            "symptoms": [
                "Powdery yellow-orange pustules arranged in stripes along leaf veins",
                "Yellow/orange powder rubs off onto fingers when touched",
            ],
            "visual_tags": ["orange", "yellow", "rust", "powder"],
            "organic_treatment": [
                "Avoid excessive irrigation during cool cloudy periods",
                "Monitor north/west field borders early in January–February",
            ],
            "chemical_treatment": [
                "Spray Propiconazole 25% EC (1 ml/litre) or Tebuconazole at first appearance per ICAR-IIWBR advisory",
            ],
            "prevention": [
                "Sow rust-resistant wheat varieties (e.g., HD-2967, HD-3086, DBW-187)",
                "Sow on recommended dates to escape peak rust weather",
            ],
        },
        {
            "name": "Wheat Powdery Mildew",
            "simple_explanation": "White flour-like fungal powder coating upper leaf surfaces in cool shaded or dense crops.",
            "causes": [
                "High humidity, dense sowing, and excessive nitrogen",
            ],
            "symptoms": [
                "White powdery patches on leaves and leaf sheaths turning grey-brown later",
            ],
            "visual_tags": ["white", "powder", "white_mold"],
            "organic_treatment": [
                "Spray wettable Sulphur (2 g/litre) or potassium bicarbonate solution",
            ],
            "chemical_treatment": [
                "Spray Propiconazole (1 ml/litre) if upper flag leaves are getting covered",
            ],
            "prevention": [
                "Avoid overly dense seed rate and excess nitrogen",
            ],
        },
    ],
}

# Fallback generic disease templates for other crops (Cotton, Onion, Chilli, Maize, Banana)
GENERIC_CROP_DISEASES: dict[str, list[dict]] = {
    "Cotton": [
        {
            "name": "Cotton Leaf Curl / Sucking Pest Stress",
            "simple_explanation": "Upward curling and vein thickening caused by whiteflies/jassids or viral stress.",
            "causes": ["Whiteflies and jassids feeding on tender leaves", "Dry hot spells"],
            "symptoms": ["Leaf margin curling upward or downward", "Yellowing/reddening of leaves"],
            "visual_tags": ["yellow", "curl", "red"],
            "organic_treatment": ["Spray Neem oil (5 ml/litre)", "Use yellow sticky traps (10/acre)"],
            "chemical_treatment": ["Consult KVK for Flonicamid or Acetamiprid only if pest crosses threshold"],
            "prevention": ["Grow tolerant Bt/Desi hybrids and avoid excess urea"],
        },
        {
            "name": "Cotton Alternaria Leaf Spot",
            "simple_explanation": "Brown circular spots with concentric rings on leaves during humid weather.",
            "causes": ["High humidity and nutrient stress"],
            "symptoms": ["Brown circular lesions with yellow halo"],
            "visual_tags": ["brown", "dark_spot"],
            "organic_treatment": ["Apply potash nutrition and remove heavily infected lower leaves"],
            "chemical_treatment": ["Spray Mancozeb (2.5 g/litre) or Copper Oxychloride if spreading"],
            "prevention": ["Crop rotation and balanced fertilization"],
        },
    ],
    "Onion": [
        {
            "name": "Onion Purple Blotch",
            "simple_explanation": "Fungal disease causing purplish-brown sunken spots on onion leaves, reducing bulb size.",
            "causes": ["High humidity, rain, and thrips damage creating entry points"],
            "symptoms": ["Small white sunken dots turning into purple-brown oval patches"],
            "visual_tags": ["brown", "purple", "white"],
            "organic_treatment": ["Control thrips with Neem oil (3 ml/litre)", "Ensure well-drained raised beds"],
            "chemical_treatment": ["Spray Mancozeb (2.5 g/litre) + sticker or Tebuconazole per KVK advice"],
            "prevention": ["Avoid overhead sprinkler irrigation during humid evenings"],
        },
    ],
    "Chilli": [
        {
            "name": "Chilli Leaf Curl (Murda Complex)",
            "simple_explanation": "Curling and crinkling of chilli leaves caused by thrips, mites, or virus.",
            "causes": ["Thrips causing upward boat-shaped curl; mites causing downward curl"],
            "symptoms": ["Narrow, crinkled, curled leaves and flower drop"],
            "visual_tags": ["curl", "yellow"],
            "organic_treatment": ["Spray Neem oil + Panchagavya or Verticillium lecanii", "Install blue & yellow sticky traps"],
            "chemical_treatment": ["Rotate Fipronil (for thrips) or Spiromesifen (for mites) after KVK check"],
            "prevention": ["Border crop of maize/sorghum and healthy nursery seedlings"],
        },
        {
            "name": "Chilli Anthracnose / Die-Back",
            "simple_explanation": "Dark sunken spots on ripening chillies and drying of branch tips.",
            "causes": ["Colletotrichum fungus spreading in rain splashes"],
            "symptoms": ["Sunken black-brown circular lesions on chilli pods", "Drying twigs from tip down"],
            "visual_tags": ["black", "brown", "dark_spot"],
            "organic_treatment": ["Pick and destroy rotting fruits; spray Trichoderma/Pseudomonas"],
            "chemical_treatment": ["Spray Azoxystrobin or Mancozeb as recommended by local agri officer"],
            "prevention": ["Treat seeds before sowing and maintain proper plant spacing"],
        },
    ],
    "Maize": [
        {
            "name": "Turcicum Leaf Blight",
            "simple_explanation": "Long cigar-shaped grey-green or tan lesions on maize leaves.",
            "causes": ["Moderate temperatures and high humidity"],
            "symptoms": ["Long boat/cigar-shaped grey-brown lesions on lower leaves moving upward"],
            "visual_tags": ["brown", "grey"],
            "organic_treatment": ["Remove severely blighted bottom leaves and maintain field hygiene"],
            "chemical_treatment": ["Spray Mancozeb (2.5 g/litre) at early tassel stage if severe"],
            "prevention": ["Use resistant hybrids and rotate with pulses"],
        },
    ],
    "Banana": [
        {
            "name": "Banana Sigatoka Leaf Spot",
            "simple_explanation": "Yellow streaks turning into dark brown/black dead streaks on banana leaves.",
            "causes": ["Warm wet weather and poor drainage/spacing"],
            "symptoms": ["Yellow-brown streaks parallel to leaf veins coalescing into dead margins"],
            "visual_tags": ["yellow", "brown", "black"],
            "organic_treatment": ["De-leafing (cut off heavily infected old leaves) and clear drainage channels"],
            "chemical_treatment": ["Spray Propiconazole (1 ml/litre) + mineral oil/sticker per ICAR-NRCB advice"],
            "prevention": ["Maintain spacing and potassium nutrition"],
        },
    ],
}

# Salinity tolerance guide (ICAR / CSSRI reference classifications)
SALINITY_CROP_GUIDE = {
    "tolerant": [
        {"crop": "Barley", "max_ec": "8.0 dS/m", "note": "One of the best cereal crops for saline soils"},
        {"crop": "Cotton", "max_ec": "7.7 dS/m", "note": "Good tolerance once seedlings establish"},
        {"crop": "Sugarbeet / Beetroot", "max_ec": "7.0 dS/m", "note": "Tolerates moderate-to-high rootzone salt"},
        {"crop": "Mustard (Indian Mustard)", "max_ec": "6.0 dS/m", "note": "Strong Rabi oilseed choice for saline belts"},
        {"crop": "Wheat (Salt-tolerant varieties like KRL-210)", "max_ec": "6.0 dS/m", "note": "Choose CSSRI KRL series varieties"},
        {"crop": "Pearl Millet (Bajra) & Sorghum", "max_ec": "5.5–6.8 dS/m", "note": "Resilient Kharif dryland options"},
    ],
    "moderately_tolerant": [
        {"crop": "Spinach (Palak)", "max_ec": "2.0–3.5 dS/m", "note": "Performs well in mildly saline garden plots"},
        {"crop": "Tomato", "max_ec": "2.5 dS/m", "note": "Yield drops above 2.5 dS/m; needs organic mulch"},
        {"crop": "Rice (Salt-tolerant varieties like CSR-30, CSR-36)", "max_ec": "3.0 dS/m", "note": "Standing water helps leach salt if drainage exists"},
        {"crop": "Sweet Potato", "max_ec": "1.5–2.5 dS/m", "note": "Grows best below 2.0 dS/m; avoid high salt"},
        {"crop": "Maize", "max_ec": "1.7–2.0 dS/m", "note": "Moderately sensitive at seedling stage"},
    ],
    "sensitive": [
        {"crop": "Onion & Garlic", "max_ec": "1.2 dS/m", "note": "Very sensitive; bulb size drops sharply"},
        {"crop": "Potato", "max_ec": "1.7 dS/m", "note": "Sensitive to salt burn and chloride accumulation"},
        {"crop": "Beans / Green Gram / Chickpea", "max_ec": "1.0–1.5 dS/m", "note": "Pulses are sensitive to salinity"},
        {"crop": "Carrot & Strawberry", "max_ec": "1.0 dS/m", "note": "Requires low-salt sweet water & soil"},
    ],
}

# Verified general ICAR / SAU baseline fertilizer ranges (kg per acre) & organic alternatives
FERTILIZER_GUIDE: dict[str, dict] = {
    "Sweet Potato": {
        "npk_kg_per_acre": {"N": 30, "P2O5": 20, "K2O": 40},
        "organic_options": [
            "Well-decomposed Cow Dung Manure (FYM): 4–5 tonnes/acre during land preparation",
            "Vermicompost: 1–1.5 tonnes/acre mixed into ridges",
            "Neem Cake: 100 kg/acre to deter soil pests & supply slow nitrogen",
            "Wood Ash / Bio-Potash: helpful for root tuber bulking",
        ],
        "chemical_schedule": [
            {"stage": "Basal (At planting)", "urea_kg": 32, "dap_kg": 43, "mop_kg": 33, "note": "Half Urea + full DAP + half MOP incorporated into ridges"},
            {"stage": "Top Dress (30–35 days after planting)", "urea_kg": 32, "dap_kg": 0, "mop_kg": 33, "note": "Remaining Urea + MOP during earthing-up; avoid excess N or vines grow too leafy with small tubers"},
        ],
        "application_method": "Apply fertilizers 5–8 cm beside the vine base inside the ridge furrow and cover with moist soil (band placement + earthing up).",
    },
    "Tomato": {
        "npk_kg_per_acre": {"N": 50, "P2O5": 35, "K2O": 40},
        "organic_options": [
            "Cow Dung Manure (FYM): 8–10 tonnes/acre before transplanting",
            "Vermicompost: 1.5–2 tonnes/acre + Trichoderma enrichment",
            "Neem Cake: 150 kg/acre for nematode & wilt suppression",
            "Jeevamrutha drench: 200 litres/acre with irrigation every 15 days",
        ],
        "chemical_schedule": [
            {"stage": "Basal (Before transplanting)", "urea_kg": 30, "dap_kg": 76, "mop_kg": 33, "note": "Full Phosphorus (DAP), half Potash (MOP), and one-third Nitrogen"},
            {"stage": "Top Dress 1 (25–30 DAT)", "urea_kg": 35, "dap_kg": 0, "mop_kg": 17, "note": "Before flowering; follow with light irrigation"},
            {"stage": "Top Dress 2 (45–50 DAT)", "urea_kg": 35, "dap_kg": 0, "mop_kg": 17, "note": "During fruit setting for size & firmness"},
        ],
        "application_method": "Place fertilizers in a ring 8–10 cm away from stem and irrigate gently. Never drop Urea directly on wet leaves.",
    },
    "Potato": {
        "npk_kg_per_acre": {"N": 60, "P2O5": 35, "K2O": 50},
        "organic_options": [
            "Well-rotted FYM / Compost: 8 tonnes/acre",
            "Vermicompost: 2 tonnes/acre + Azotobacter + PSB biofertilizer",
            "Mustard / Neem Cake: 100 kg/acre",
        ],
        "chemical_schedule": [
            {"stage": "Basal (At planting in furrows)", "urea_kg": 45, "dap_kg": 76, "mop_kg": 83, "note": "Full DAP & MOP + half Urea placed 4 cm below/beside seed tubers"},
            {"stage": "Top Dress (30–35 DAP at earthing-up)", "urea_kg": 65, "dap_kg": 0, "mop_kg": 0, "note": "Apply before earthing up soil onto ridges"},
        ],
        "application_method": "Keep chemical fertilizer 3–4 cm away from cut seed tubers to avoid rotting. Potash improves tuber skin & storage life.",
    },
    "Rice": {
        "npk_kg_per_acre": {"N": 48, "P2O5": 24, "K2O": 24},
        "organic_options": [
            "Green Manuring (Dhaincha / Sunnhemp) ploughed in 15 days before transplanting",
            "Cow Dung Manure (FYM): 4–5 tonnes/acre",
            "Azospirillum + Phosphobacteria (2 kg/acre each) + Blue Green Algae / Azolla",
        ],
        "chemical_schedule": [
            {"stage": "Basal (Last puddling)", "urea_kg": 26, "dap_kg": 52, "mop_kg": 20, "note": "Drain water to thin film before applying"},
            {"stage": "Active Tillering (20–25 DAT)", "urea_kg": 33, "dap_kg": 0, "mop_kg": 0, "note": "Use Leaf Colour Chart (LCC) before adding extra Urea"},
            {"stage": "Panicle Initiation (40–45 DAT)", "urea_kg": 33, "dap_kg": 0, "mop_kg": 20, "note": "Potash at panicle stage reduces blast and improves grain filling"},
        ],
        "application_method": "Broadcast evenly when field has only 2–3 cm shallow water (never deep flowing water, which wastes Urea).",
    },
    "Wheat": {
        "npk_kg_per_acre": {"N": 50, "P2O5": 24, "K2O": 16},
        "organic_options": [
            "FYM / Compost: 4–5 tonnes/acre before final ploughing",
            "Vermicompost: 1.5 tonnes/acre + Azotobacter seed treatment",
        ],
        "chemical_schedule": [
            {"stage": "Basal (At sowing)", "urea_kg": 33, "dap_kg": 52, "mop_kg": 27, "note": "Drilled below seed during sowing"},
            {"stage": "First Irrigation / CRI Stage (21 DAS)", "urea_kg": 33, "dap_kg": 0, "mop_kg": 0, "note": "Broadcast right before or after Crown Root Initiation irrigation"},
            {"stage": "Second Irrigation (40–45 DAS)", "urea_kg": 30, "dap_kg": 0, "mop_kg": 0, "note": "Boosts tiller survival & ear length"},
        ],
        "application_method": "Drill basal DAP/MOP with seed drill; broadcast top-dress Urea in evening on moist soil before light irrigation.",
    },
}

DEFAULT_FERTILIZER_PROFILE = {
    "npk_kg_per_acre": {"N": 40, "P2O5": 25, "K2O": 25},
    "organic_options": [
        "Well-decomposed Cow Dung Manure (FYM): 4–5 tonnes/acre",
        "Vermicompost: 1–1.5 tonnes/acre",
        "Neem Cake: 100 kg/acre + Biofertilizers (Azotobacter/PSB)",
    ],
    "chemical_schedule": [
        {"stage": "Basal (At planting/sowing)", "urea_kg": 25, "dap_kg": 54, "mop_kg": 21, "note": "Full P, half K, one-third N"},
        {"stage": "Top Dress (30 days after planting)", "urea_kg": 42, "dap_kg": 0, "mop_kg": 21, "note": "Apply near root zone with soil moisture"},
    ],
    "application_method": "Apply near root zone (5–8 cm away from stem) into moist soil; never broadcast on dry cracked ground or before heavy rain.",
}

ORGANIC_VS_CHEMICAL_COMPARISON = [
    {"factor": "Nutrient Release", "organic": "Slow & steady over months", "chemical": "Fast & immediate boost"},
    {"factor": "Soil Microbes & Earthworms", "organic": "Feeds beneficial microbes & earthworms", "chemical": "Overuse reduces microbial life & hardens soil"},
    {"factor": "Water Holding Capacity", "organic": "Improves sponge-like moisture retention", "chemical": "No improvement; high salts increase water stress"},
    {"factor": "Cost & Self-Reliance", "organic": "Low cash cost if made on farm (cow dung/compost)", "chemical": "Higher recurring cash expense each season"},
    {"factor": "Best Farming Strategy", "organic": "Use as soil foundation (50–70% nutrients)", "chemical": "Use targeted small split doses guided by Soil Health Card"},
]

# KVK Directory & Official Helplines
KVK_DIRECTORY = [
    {"state": "Karnataka", "district": "Mandya", "kvk_name": "KVK Mandya (V.C. Farm, UAS Bengaluru)", "phone": "08232-277456", "specialty": "Sugarcane, Paddy, Tomato, Horticulture & Soil Testing"},
    {"state": "Karnataka", "district": "Bengaluru Rural", "kvk_name": "KVK Doddaballapur / ICAR-IIHR Hesaraghatta", "phone": "080-28466420", "specialty": "Vegetables, Tomato, Banana, Protected Cultivation"},
    {"state": "Karnataka", "district": "Mysuru", "kvk_name": "KVK Suttur (Mysuru)", "phone": "08221-232218", "specialty": "Pulses, Millets, Paddy, Integrated Farming"},
    {"state": "Maharashtra", "district": "Pune", "kvk_name": "KVK Baramati (Pune)", "phone": "02112-255207", "specialty": "Onion, Tomato, Drip Irrigation, Soil Salinity"},
    {"state": "Maharashtra", "district": "Nashik", "kvk_name": "KVK Yashwantrao Chavan (Nashik)", "phone": "0253-2318238", "specialty": "Onion, Grapes, Tomato Disease Management"},
    {"state": "Uttar Pradesh", "district": "Lucknow", "kvk_name": "ICAR-CISH / KVK Lucknow", "phone": "0522-2841022", "specialty": "Potato, Wheat, Mango, Soil Reclamation"},
    {"state": "Punjab", "district": "Ludhiana", "kvk_name": "KVK Samrala (PAU Ludhiana)", "phone": "01628-261597", "specialty": "Wheat, Paddy, Direct Seeded Rice, Soil Health"},
    {"state": "Tamil Nadu", "district": "Coimbatore", "kvk_name": "KVK TNAU Coimbatore", "phone": "0422-6611306", "specialty": "Banana, Cotton, Turmeric, Drip Fertigation"},
    {"state": "Andhra Pradesh", "district": "Guntur", "kvk_name": "KVK Lam Farm (ANGRAU Guntur)", "phone": "0863-2524017", "specialty": "Chilli, Cotton, Rice, Pest Advisory"},
    {"state": "All India", "district": "National Helpline", "kvk_name": "Kisan Call Centre (Ministry of Agriculture)", "phone": "1800-180-1551", "specialty": "Free 22-language Toll-Free Farmer Support (6 AM – 10 PM)"},
]

# Official Government of India MSP & clearly labelled historical reference ranges
# NOTE: Never labelled as live prices! Strictly marked as Reference MSP / Benchmark Sample.
MSP_AND_BENCHMARK_REFERENCE: dict[str, dict] = {
    "Rice": {
        "msp_2025_26": 2300,
        "unit": "₹/Quintal",
        "msp_note": "GoI MSP Common Paddy reference (~₹2,300/qtl)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Mandya APMC", "min": 2180, "max": 2650, "modal": 2420},
            {"state": "Karnataka", "mandi": "Raichur APMC", "min": 2250, "max": 2850, "modal": 2540},
            {"state": "Punjab", "mandi": "Khanna Mandi", "min": 2300, "max": 2480, "modal": 2360},
            {"state": "Andhra Pradesh", "mandi": "Guntur APMC", "min": 2200, "max": 2700, "modal": 2450},
        ],
    },
    "Wheat": {
        "msp_2025_26": 2425,
        "unit": "₹/Quintal",
        "msp_note": "GoI MSP Wheat reference (~₹2,425/qtl)",
        "reference_mandis": [
            {"state": "Punjab", "mandi": "Ludhiana Mandi", "min": 2400, "max": 2580, "modal": 2475},
            {"state": "Uttar Pradesh", "mandi": "Lucknow Mandi", "min": 2350, "max": 2550, "modal": 2440},
            {"state": "Madhya Pradesh", "mandi": "Indore Mandi", "min": 2425, "max": 2850, "modal": 2620},
            {"state": "Karnataka", "mandi": "Hubballi APMC", "min": 2480, "max": 2950, "modal": 2710},
        ],
    },
    "Tomato": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (seasonal perishable; market-driven)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Kolar APMC", "min": 1200, "max": 2600, "modal": 1900},
            {"state": "Karnataka", "mandi": "Bengaluru (Binny Mill)", "min": 1500, "max": 2900, "modal": 2200},
            {"state": "Maharashtra", "mandi": "Pimpalgaon APMC", "min": 1100, "max": 2450, "modal": 1800},
            {"state": "Andhra Pradesh", "mandi": "Madanapalle APMC", "min": 1300, "max": 2700, "modal": 2050},
        ],
    },
    "Potato": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (TOP crop; seasonal range)",
        "reference_mandis": [
            {"state": "Uttar Pradesh", "mandi": "Agra Mandi", "min": 1150, "max": 1850, "modal": 1500},
            {"state": "Karnataka", "mandi": "Hassan APMC", "min": 1500, "max": 2400, "modal": 1950},
            {"state": "Maharashtra", "mandi": "Pune (Gultekdi)", "min": 1450, "max": 2300, "modal": 1880},
            {"state": "Punjab", "mandi": "Jalandhar Mandi", "min": 1100, "max": 1750, "modal": 1420},
        ],
    },
    "Sweet Potato": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (high seasonal demand during festivals/winter)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Belagavi APMC", "min": 1600, "max": 2800, "modal": 2200},
            {"state": "Karnataka", "mandi": "Bengaluru KR Market", "min": 1900, "max": 3200, "modal": 2550},
            {"state": "Odisha", "mandi": "Cuttack Mandi", "min": 1500, "max": 2500, "modal": 2000},
            {"state": "Maharashtra", "mandi": "Pune APMC", "min": 1800, "max": 3000, "modal": 2400},
        ],
    },
    "Onion": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (volatile perishable; check daily arrivals)",
        "reference_mandis": [
            {"state": "Maharashtra", "mandi": "Lasalgaon APMC", "min": 1400, "max": 2700, "modal": 2100},
            {"state": "Karnataka", "mandi": "Yeshwanthpur APMC", "min": 1600, "max": 2900, "modal": 2250},
            {"state": "Karnataka", "mandi": "Hubballi APMC", "min": 1350, "max": 2550, "modal": 1980},
        ],
    },
    "Cotton": {
        "msp_2025_26": 7121,
        "unit": "₹/Quintal",
        "msp_note": "GoI MSP Medium Staple Cotton (~₹7,121/qtl; Long Staple ~₹7,521/qtl)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Raichur APMC", "min": 6800, "max": 7650, "modal": 7220},
            {"state": "Maharashtra", "mandi": "Akola APMC", "min": 6900, "max": 7550, "modal": 7250},
            {"state": "Gujarat", "mandi": "Rajkot APMC", "min": 7000, "max": 7750, "modal": 7380},
        ],
    },
    "Maize": {
        "msp_2025_26": 2225,
        "unit": "₹/Quintal",
        "msp_note": "GoI MSP Maize (~₹2,225/qtl)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Davanagere APMC", "min": 2100, "max": 2480, "modal": 2290},
            {"state": "Karnataka", "mandi": "Haveri APMC", "min": 2080, "max": 2420, "modal": 2260},
            {"state": "Bihar", "mandi": "Gulabbagh Mandi", "min": 2050, "max": 2380, "modal": 2210},
        ],
    },
    "Chilli": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (price depends heavily on variety: Byadgi, Guntur, Teja)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Byadgi APMC", "min": 14000, "max": 26000, "modal": 19500},
            {"state": "Andhra Pradesh", "mandi": "Guntur APMC", "min": 12500, "max": 22000, "modal": 17000},
        ],
    },
    "Banana": {
        "msp_2025_26": None,
        "unit": "₹/Quintal",
        "msp_note": "No fixed MSP (varies by variety: Yelakki, Grand Naine/G9)",
        "reference_mandis": [
            {"state": "Karnataka", "mandi": "Bengaluru Binny Mill", "min": 1800, "max": 4200, "modal": 2800},
            {"state": "Tamil Nadu", "mandi": "Trichy Banana Market", "min": 1500, "max": 3400, "modal": 2400},
        ],
    },
}

CROP_PLAN_PROFILES: dict[str, dict] = {
    "Sweet Potato": {
        "duration_days": 115,
        "season": "Kharif (June–July) / Rabi (Oct–Nov)",
        "varieties": "Sree Arun, Sree Varun, Gouri, Bhu Sona (orange-fleshed), Local Red",
        "seed_rate": "25,000–30,000 vine cuttings (20–25 cm long with 3–4 nodes) per acre",
        "land_prep": "Deep plough 2–3 times; add 5 tonnes cow dung manure; form ridges 60 cm apart.",
        "planting": "Plant cuttings at 60 × 20 cm spacing at a 45° angle keeping 2 nodes buried.",
        "watering": "Irrigate right after planting, then every 7–10 days. Stop irrigation 12 days before harvest.",
        "fertilizer": "Basal: 43 kg DAP + 32 kg Urea + 33 kg MOP/acre. Top dress 32 kg Urea + 33 kg MOP at 30 days.",
        "disease_watch": "Inspect for sweet potato weevil (seal soil cracks by earthing up) & feathered leaf mottle.",
        "harvesting": "105–120 days when leaves turn yellow and tuber latex dries white cleanly without turning black.",
    },
    "Tomato": {
        "duration_days": 110,
        "season": "Kharif / Rabi / Summer (Year-round with tolerant hybrids)",
        "varieties": "Arka Rakshak, Arka Samrat, Pusa Ruby, Abhinav",
        "seed_rate": "100–120 g hybrid seed or 10,000–12,000 nursery seedlings per acre",
        "land_prep": "Plough deeply, incorporate 8–10 tonnes FYM + Neem Cake; make raised beds with mulch.",
        "planting": "Transplant 25-day seedlings at 60 × 45 cm (or 90 × 45 cm for indeterminate types) in evening.",
        "watering": "Light irrigation after transplanting; drip every 2–3 days during flowering/fruiting.",
        "fertilizer": "Basal DAP/MOP + split Urea at 25 DAT and 45 DAT + Calcium/Boron foliar spray at fruit set.",
        "disease_watch": "Monitor whiteflies (Leaf Curl Virus) with yellow sticky traps & check lower leaves for Early Blight.",
        "harvesting": "First picking starts 60–65 DAT at breaker/pink stage for distant mandis or red ripe for local sales.",
    },
    "Potato": {
        "duration_days": 100,
        "season": "Rabi (October–November planting in plains; Kharif in hills)",
        "varieties": "Kufri Jyoti, Kufri Bahar, Kufri Pukhraj, Kufri Chipsona-1",
        "seed_rate": "600–800 kg healthy certified seed tubers (30–40 g each) per acre",
        "land_prep": "Fine tilth ploughing + 8 tonnes FYM; prepare ridges 60 cm apart.",
        "planting": "Plant tubers 15–20 cm apart at 5–7 cm depth in moist ridges.",
        "watering": "Avoid flooding ridges; irrigate lightly every 7–10 days; stop 10–12 days before harvest for firm skin.",
        "fertilizer": "Full DAP + Potash + half Urea at planting; rest Urea at earthing-up (30 DAP).",
        "disease_watch": "Watch closely during winter fog/rain for Late Blight water-soaked spots.",
        "harvesting": "Cut haulms (vines) 10 days before digging so tuber skin hardens and stores longer.",
    },
    "Rice": {
        "duration_days": 125,
        "season": "Kharif (June–July) / Rabi-Summer (Jan–Feb)",
        "varieties": "MTU-1010, BPT-5204 (Samba Mahsuri), IR-64, CSR-36 (saline tolerant)",
        "seed_rate": "12–15 kg/acre for transplanting (8–10 kg for SRI)",
        "land_prep": "Plough, puddle soil twice with green manure/FYM, level field cleanly.",
        "planting": "Transplant 21–25 day seedlings at 20 × 15 cm (2–3 seedlings/hill).",
        "watering": "Use Alternate Wetting & Drying (AWD) — save 25% water while keeping rootzone moist during flowering.",
        "fertilizer": "Basal DAP/MOP + split Urea at 20 DAT and 40 DAT using Leaf Colour Chart.",
        "disease_watch": "Scout for diamond-shaped Blast spots, Brown Planthopper at base, and Bacterial Leaf Blight.",
        "harvesting": "Drain water 10 days before harvest; harvest when 80–85% panicles turn golden straw color.",
    },
    "Wheat": {
        "duration_days": 130,
        "season": "Rabi (November sowing)",
        "varieties": "HD-2967, HD-3086, DBW-187, KRL-210 (for saline/alkali soil)",
        "seed_rate": "40–45 kg/acre (line sowing with seed-cum-fertilizer drill)",
        "land_prep": "2–3 ploughings + planking; mix 4–5 tonnes FYM/compost.",
        "planting": "Line sow at 20–22 cm row spacing and 4–5 cm depth.",
        "watering": "6 critical irrigations: CRI (21 DAS), Tillering (40), Jointing (60), Flowering (80), Milky (100), Dough (115).",
        "fertilizer": "Basal DAP/MOP + Urea; top-dress Urea at 21 DAS (CRI) and 45 DAS.",
        "disease_watch": "Check leaves in Jan–Feb for Yellow/Brown Rust orange stripes and aphids on ears.",
        "harvesting": "Harvest when grain moisture drops to 14–16% and straw turns golden crisp.",
    },
}

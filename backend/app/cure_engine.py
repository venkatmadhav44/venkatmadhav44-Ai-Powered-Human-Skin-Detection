"""
Chronotherapeutic Cure & Medication Timing Engine and symptom-aware scoring
for DermaLens AI covering all 6 SkinDisNet_2 disease classes.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

MEDICAL_DISCLAIMER = (
    "MEDICAL DISCLAIMER: DermaLens AI provides educational decision-support only and is NOT "
    "a substitute for an in-person evaluation by a licensed dermatologist or physician. "
    "Seek urgent medical care if you experience fever, pus/oozing, rapid spreading redness, "
    "severe pain, or no improvement after 7–14 days."
)

DISEASE_KNOWLEDGE_BASE: dict[str, dict[str, Any]] = {
    "Atopic Dermatitis": {
        "summary": (
            "Atopic Dermatitis is a chronic, relapsing inflammatory skin condition driven by "
            "skin-barrier dysfunction and immune sensitivity, causing dry, itchy, inflamed patches."
        ),
        "is_contagious": False,
        "recommended_actives_and_care": [
            "Fragrance-free ceramide & colloidal oatmeal barrier repair emollient (2–3x daily)",
            "Over-the-counter Hydrocortisone 1% cream for short-term flare control (max 7 days on thin skin)",
            "Non-sedating oral antihistamine (e.g., Cetirizine) if itching disrupts daily focus",
            "Soap-free, pH-balanced syndet cleanser for lukewarm showers",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "07:30 AM – 09:00 AM",
                "steps": [
                    "Cleanse gently with lukewarm water and a fragrance-free syndet wash; pat dry (do not rub).",
                    "Within 3 minutes ('soak and seal'), apply a thin layer of Hydrocortisone 1% on active red flares if prescribed/needed.",
                    "Lock in moisture with a thick ceramide barrier cream, followed by mineral broad-spectrum SPF 30+ on exposed areas.",
                ],
            },
            "afternoon": {
                "time_window": "01:30 PM – 03:00 PM",
                "steps": [
                    "Reapply fragrance-free ceramide emollient to dry or tight-feeling patches.",
                    "Use a cool, damp compress for 5–10 minutes if midday itching spikes instead of scratching.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:30 PM",
                "steps": [
                    "Take a brief lukewarm shower (under 10 minutes) and pat skin damp.",
                    "Apply evening barrier ointment (petrolatum or heavy ceramide balm) to seal hydration overnight.",
                    "Keep fingernails trimmed short and sleep in breathable 100% cotton.",
                ],
            },
        },
        "precautions_and_triggers": [
            "Avoid hot showers, wool/synthetic rough fabrics, and fragranced lotions or detergents.",
            "Do not apply OTC hydrocortisone continuously for more than 7–10 days without physician review.",
            "Avoid scratching, which worsens the itch-scratch cycle and risks secondary bacterial infection.",
        ],
        "doctor_escalation_warning": (
            "Consult a doctor promptly if you notice yellow crusting, weeping/pus, fever, painful "
            "fissures, or if flares fail to improve after 7–14 days of consistent barrier care. "
            + MEDICAL_DISCLAIMER
        ),
    },
    "Contact Dermatitis": {
        "summary": (
            "Contact Dermatitis is an acute or subacute localized skin reaction caused by direct "
            "exposure to an irritant (harsh soap, solvent) or allergen (nickel, poison ivy, fragrance)."
        ),
        "is_contagious": False,
        "recommended_actives_and_care": [
            "Immediate identification and removal of the suspected trigger/allergen",
            "Cool saline or colloidal oatmeal compresses to calm acute redness and stinging",
            "OTC Hydrocortisone 1% cream for localized non-facial inflammation",
            "Bland petrolatum or ceramide barrier cream to restore the damaged stratum corneum",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "08:00 AM – 09:00 AM",
                "steps": [
                    "Rinse the affected area gently with cool-to-lukewarm water and mild fragrance-free cleanser.",
                    "Apply a thin layer of Hydrocortisone 1% cream to inflamed patches (avoiding eyes/groin).",
                    "Apply bland barrier moisturizer and broad-spectrum SPF 30+ if sun-exposed.",
                ],
            },
            "afternoon": {
                "time_window": "02:00 PM – 03:00 PM",
                "steps": [
                    "Apply a cool compress for 10 minutes if burning or itching persists.",
                    "Reapply protective barrier cream (especially on hands after washing) and wear cotton-lined gloves for chores.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:00 PM",
                "steps": [
                    "Gently wash away daytime residue with plain lukewarm water.",
                    "Apply evening Hydrocortisone 1% (if within 7-day course) followed by thick petrolatum ointment.",
                ],
            },
        },
        "precautions_and_triggers": [
            "Stop using any new cosmetics, perfumes, metal jewelry, or harsh household cleaners.",
            "Never pop blisters if present; keep them clean and covered.",
            "Avoid alcohol-based wipes or exfoliating acids over the rash.",
        ],
        "doctor_escalation_warning": (
            "Seek immediate medical care if swelling involves the face, lips, or eyelids, if "
            "blisters cover a large area, or if fever/pus develops or rash persists beyond 7–14 days. "
            + MEDICAL_DISCLAIMER
        ),
    },
    "Eczema": {
        "summary": (
            "Eczema encompasses eczematous dermatitis patterns marked by dry, scaly, erythematous "
            "plaques and pruritus resulting from skin barrier impairment and inflammation."
        ),
        "is_contagious": False,
        "recommended_actives_and_care": [
            "Rich ceramide + hyaluronic acid or shea-based fragrance-free emollient",
            "OTC Hydrocortisone 1% cream or colloidal oatmeal anti-itch lotion during active flares",
            "Gentle, soap-free lipid-replenishing body wash",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "08:00 AM – 09:00 AM",
                "steps": [
                    "Wash gently with a non-foaming moisturizing cleanser and pat dry.",
                    "Apply Hydrocortisone 1% thinly on active red/itchy plaques.",
                    "Seal with a ceramide-rich moisturizer and apply mineral sunscreen SPF 30+.",
                ],
            },
            "afternoon": {
                "time_window": "02:00 PM – 03:30 PM",
                "steps": [
                    "Perform a midday barrier-moisture top-up on dry or flexural areas.",
                    "Check for sweat buildup and blot gently with a soft cotton cloth.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:30 PM",
                "steps": [
                    "Cleanse with lukewarm water and apply a generous layer of occlusive ointment or balm.",
                    "If itching disturbs sleep, discuss an evening antihistamine with your pharmacist/doctor.",
                ],
            },
        },
        "precautions_and_triggers": [
            "Avoid scratching, fragranced body sprays, and prolonged hot baths.",
            "Do not share personal towels if skin is cracked or raw.",
            "Wash new clothes before wearing with hypoallergenic detergent.",
        ],
        "doctor_escalation_warning": (
            "See a clinician if plaques become warm, painful, ooze honey-colored fluid, or do not "
            "improve after 7–14 days of consistent emollient and OTC care. "
            + MEDICAL_DISCLAIMER
        ),
    },
    "Scabies": {
        "summary": (
            "Scabies is a contagious parasitic infestation caused by the Sarcoptes scabiei mite, "
            "classically producing intense nocturnal itching and burrows in finger webs, wrists, and waist."
        ),
        "is_contagious": True,
        "recommended_actives_and_care": [
            "Permethrin 5% cream (prescription/standard first-line scabicide applied neck-to-toes overnight)",
            "Oral antihistamine (e.g., Cetirizine or Hydroxyzine) to control post-scabietic itching",
            "Simultaneous treatment of close household/intimate contacts and hot-water laundering",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "07:00 AM – 08:30 AM",
                "steps": [
                    "After the 8–14 hour overnight Permethrin 5% application, shower thoroughly with mild soap and lukewarm water.",
                    "Put on freshly laundered clothes; apply a soothing fragrance-free moisturizer for residual dryness.",
                    "Strip bedsheets, pillowcases, and towels used in the past 72 hours and wash in hot water (>50°C / 122°F) with high-heat drying.",
                ],
            },
            "afternoon": {
                "time_window": "02:00 PM – 03:00 PM",
                "steps": [
                    "Seal non-washable items (stuffed toys, coats) in closed plastic bags for at least 72 hours.",
                    "Apply soothing calamine or ceramide lotion if daytime itching occurs; avoid scratching.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:00 PM",
                "steps": [
                    "On treatment night (Day 1 and repeat Day 7–14 per physician): apply Permethrin 5% cream thinly to cool, dry skin from neck down to soles, including under nails, finger webs, and skin folds.",
                    "Leave on for 8–14 hours overnight before washing off in the morning (reapply to hands if washed overnight).",
                ],
            },
        },
        "precautions_and_triggers": [
            "HIGHLY CONTAGIOUS via prolonged skin-to-skin contact and shared bedding/towels.",
            "Do NOT use topical steroids alone, as they mask symptoms while mites continue multiplying.",
            "Note: mild itching can persist 2–4 weeks after successful mite eradication (post-scabietic pruritus).",
        ],
        "doctor_escalation_warning": (
            "Because Scabies requires prescription-strength Permethrin 5% or oral Ivermectin and "
            "household contact tracing, consult a physician promptly—especially if crusted plaques, "
            "secondary pus/infection, fever, or persistent new burrows appear after 14 days. "
            + MEDICAL_DISCLAIMER
        ),
    },
    "Seborrheic Dermatitis": {
        "summary": (
            "Seborrheic Dermatitis is a chronic inflammatory condition linked to Malassezia yeast "
            "overgrowth in sebaceous areas (scalp, eyebrows, nasolabial folds, chest), causing greasy scales and redness."
        ),
        "is_contagious": False,
        "recommended_actives_and_care": [
            "Ketoconazole 2% (or 1% OTC) or Zinc Pyrithione / Selenium Sulfide antifungal wash",
            "Gentle non-comedogenic oil-free moisturizer for facial redness",
            "Short-course mild Hydrocortisone 1% only if severe facial/chest inflammation (avoid prolonged facial use)",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "08:00 AM – 09:00 AM",
                "steps": [
                    "Cleanse affected facial/chest zones with a gentle pH-balanced cleanser.",
                    "Apply an oil-free, non-comedogenic moisturizer and broad-spectrum SPF 30+.",
                ],
            },
            "afternoon": {
                "time_window": "02:00 PM – 03:00 PM",
                "steps": [
                    "Gently blot excess sebum/oil with a clean tissue; avoid heavy hair oils or pomades.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:00 PM",
                "steps": [
                    "Apply Ketoconazole 2% shampoo/wash (or Zinc Pyrithione wash) to affected scalp/skin, leave on for 3–5 minutes, then rinse thoroughly (3x/week).",
                    "Pat dry and apply a light, Malassezia-safe moisturizer.",
                ],
            },
        },
        "precautions_and_triggers": [
            "Avoid heavy olive oil, coconut oil, or greasy pomades that feed Malassezia yeast.",
            "Avoid prolonged topical steroid use on the face (risk of skin thinning/perioral dermatitis).",
            "Manage stress and sleep, as flares often correlate with fatigue and cold, dry weather.",
        ],
        "doctor_escalation_warning": (
            "Consult a dermatologist if scaling spreads rapidly, bleeds, develops yellow oozing/crusts, "
            "or fails to improve after 14 days of antifungal wash routine. "
            + MEDICAL_DISCLAIMER
        ),
    },
    "Tinea Corporis": {
        "summary": (
            "Tinea Corporis (ringworm) is a superficial dermatophyte fungal infection of the body "
            "characterized by annular (ring-shaped) plaques with a scaly, raised active border and central clearing."
        ),
        "is_contagious": True,
        "recommended_actives_and_care": [
            "Topical antifungal cream: Terbinafine 1% or Clotrimazole 1% (apply 1–2 cm beyond the visible border)",
            "Keep skin clean, cool, and completely dry between applications",
            "Continue antifungal therapy for 1–2 weeks AFTER the rash visually clears to prevent relapse",
        ],
        "daily_schedule": {
            "morning": {
                "time_window": "08:00 AM – 09:00 AM",
                "steps": [
                    "Wash the lesion gently with mild soap and water, then dry completely with a dedicated clean towel.",
                    "Apply a thin layer of Terbinafine 1% or Clotrimazole 1% cream covering the lesion plus a 2 cm margin.",
                    "Wear loose, breathable cotton clothing to minimize friction and moisture.",
                ],
            },
            "afternoon": {
                "time_window": "02:00 PM – 03:00 PM",
                "steps": [
                    "Change out of sweaty gym/work clothes promptly and keep skin folds dry.",
                    "Wash hands thoroughly after touching the affected area.",
                ],
            },
            "night": {
                "time_window": "09:00 PM – 10:00 PM",
                "steps": [
                    "Cleanse and dry the area thoroughly before bed.",
                    "Apply the evening dose of Terbinafine 1% or Clotrimazole 1% cream.",
                    "Use fresh sleepwear and avoid sharing bedding or towels.",
                ],
            },
        },
        "precautions_and_triggers": [
            "CRITICAL: NEVER apply topical steroid creams (e.g., Hydrocortisone) to Tinea Corporis—steroids worsen fungal spread ('tinea incognito').",
            "Contagious via skin contact, shared towels, gym mats, or infected pets.",
            "Do not stop treatment early once redness fades; finish the full 2–4 week course.",
        ],
        "doctor_escalation_warning": (
            "Seek medical evaluation if multiple widespread rings appear, scalp/nails become involved, "
            "pus/fever develops, or there is no improvement after 7–14 days of topical antifungal care. "
            + MEDICAL_DISCLAIMER
        ),
    },
}


def refine_predictions_with_symptoms(
    top_predictions: list[dict[str, Any]],
    symptoms: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """
    Apply lightweight, medically grounded rule-based probability boosts using optional
    patient symptom metadata and re-normalize confidence scores.
    """
    if not top_predictions:
        return []

    refined = deepcopy(top_predictions)
    if not symptoms:
        return refined

    itch_level = str(symptoms.get("itch_level") or "mild").lower()
    night_itching = bool(symptoms.get("night_itching", False))
    ring_shaped_border = bool(symptoms.get("ring_shaped_border", False))
    duration_days = symptoms.get("duration_days")
    body_location = str(symptoms.get("body_location") or "").lower()

    multipliers: dict[str, float] = {item["disease"]: 1.0 for item in refined}

    # Rule 1: Nocturnal itching + hands/wrists/web spaces strongly favors Scabies
    if night_itching:
        if "Scabies" in multipliers:
            multipliers["Scabies"] *= 1.35
        if any(loc in body_location for loc in ("hand", "wrist", "finger", "waist", "groin")):
            if "Scabies" in multipliers:
                multipliers["Scabies"] *= 1.15

    # Rule 2: Annular/ring-shaped active border strongly favors Tinea Corporis
    if ring_shaped_border and "Tinea Corporis" in multipliers:
        multipliers["Tinea Corporis"] *= 1.40

    # Rule 3: Acute onset (<= 7 days) favors Contact Dermatitis
    if duration_days is not None and duration_days <= 7:
        if "Contact Dermatitis" in multipliers:
            multipliers["Contact Dermatitis"] *= 1.25

    # Rule 4: Severe itching favors Scabies / Atopic Dermatitis / Eczema
    if itch_level == "severe":
        for cond in ("Scabies", "Atopic Dermatitis", "Eczema"):
            if cond in multipliers:
                multipliers[cond] *= 1.10

    # Rule 5: Scalp / face / eyebrows / chest favors Seborrheic Dermatitis
    if any(loc in body_location for loc in ("scalp", "eyebrow", "face", "nose", "ear", "chest")):
        if "Seborrheic Dermatitis" in multipliers:
            multipliers["Seborrheic Dermatitis"] *= 1.25

    # Apply multipliers and re-normalize across the candidate list
    raw_scores = []
    total_original = sum(max(float(item["confidence"]), 1e-6) for item in refined)
    for item in refined:
        boosted = max(float(item["confidence"]), 1e-6) * multipliers[item["disease"]]
        raw_scores.append(boosted)

    total_boosted = sum(raw_scores) or 1.0
    for item, score in zip(refined, raw_scores):
        normalized = (score / total_boosted) * total_original
        normalized = min(max(normalized, 0.0), 1.0)
        item["confidence"] = round(normalized, 4)
        item["confidence_percent"] = round(normalized * 100.0, 2)

    refined.sort(key=lambda x: x["confidence"], reverse=True)
    return refined


def get_treatment_plan(disease_name: str, confidence: float) -> dict[str, Any]:
    """
    Return structured chronotherapeutic care schedule and safety guidance for a diagnosed class.
    """
    entry = DISEASE_KNOWLEDGE_BASE.get(disease_name)
    if entry is None:
        raise ValueError(f"Unknown disease class: {disease_name}")

    confidence_note = (
        f"Low model confidence ({confidence * 100:.1f}% < 60%): treat this result as preliminary "
        "and confirm with a dermatologist before starting targeted medication."
        if confidence < 0.60
        else f"Model confidence: {confidence * 100:.1f}%."
    )

    return {
        "disease": disease_name,
        "overview": {
            "summary": entry["summary"],
            "is_contagious": entry["is_contagious"],
            "confidence_note": confidence_note,
        },
        "recommended_actives_and_care": entry["recommended_actives_and_care"],
        "daily_schedule": entry["daily_schedule"],
        "precautions_and_triggers": entry["precautions_and_triggers"],
        "doctor_escalation_warning": entry["doctor_escalation_warning"],
    }

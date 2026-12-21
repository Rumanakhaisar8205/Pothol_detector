"""
vlm.py — Vision Language Model description generator.
Uses Gemini Vision (primary) → Groq (fallback) → Rule-based (offline fallback)
"""

import base64
import os
from config import (
    VLM_PROVIDER,
    GEMINI_API_KEY,
    GROQ_API_KEY,
    ENABLE_GROQ_FALLBACK,
    ENABLE_RULE_BASED_FALLBACK,
)


def describe(image_path: str, damage_type: str, severity: str,
             coverage_pct: float = 0.0, num_detections: int = 1,
             analysis_notes: str = "") -> str:
    """
    Generate a natural language description of road damage.
    """
    provider = VLM_PROVIDER.lower().strip()

    if provider == "gemini":
        if not GEMINI_API_KEY:
            return _try_groq_then_rule(image_path, damage_type, severity, coverage_pct, num_detections)
        return _describe_with_gemini(image_path, damage_type, severity, coverage_pct, num_detections, analysis_notes)

    elif provider == "groq":
        if not GROQ_API_KEY:
            return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)
        return _describe_with_groq(image_path, damage_type, severity, coverage_pct, num_detections)

    else:
        return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)


def _try_groq_then_rule(image_path, damage_type, severity, coverage_pct, num_detections=1):
    if ENABLE_GROQ_FALLBACK and GROQ_API_KEY:
        return _describe_with_groq(image_path, damage_type, severity, coverage_pct, num_detections)
    return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)


def _describe_with_gemini(image_path: str, damage_type: str, severity: str,
                           coverage_pct: float, num_detections: int = 1,
                           analysis_notes: str = "") -> str:
    try:
        import google.generativeai as genai

        if not os.path.exists(image_path):
            return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)

        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")

        with open(image_path, "rb") as f:
            image_bytes = f.read()

        ext = os.path.splitext(image_path)[1].lower()
        mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".png": "image/png", ".webp": "image/webp"}
        mime_type = mime_map.get(ext, "image/jpeg")

        image_part = {"mime_type": mime_type, "data": image_bytes}

        multi = f"{num_detections} instance(s)" if num_detections > 1 else "an instance"
        notes_ctx = f"\nDetection system notes: {analysis_notes}" if analysis_notes else ""

        prompt = (
            f"You are a road damage assessment officer writing an official complaint report for "
            f"a municipal corporation in India.\n\n"
            f"The automated system detected: {damage_type} with {severity} severity, "
            f"finding {multi} covering approximately {coverage_pct:.1f}% of the road surface.{notes_ctx}\n\n"
            f"Write exactly 2-3 sentences for the complaint report describing:\n"
            f"1. What specific road damage is visible in this image\n"
            f"2. The risk it poses to vehicles, motorcycles, and pedestrians\n"
            f"3. The urgency of municipal repair action needed\n\n"
            f"Rules: Write in formal English. Be specific about what you see. "
            f"Do NOT start with 'I' or 'The image shows'. "
            f"Mention the number of damage instances if more than 1. "
            f"Keep it factual and professional."
        )

        response = model.generate_content([image_part, prompt])
        description = response.text.strip()
        print("✅ Gemini VLM description generated")
        return description

    except ImportError:
        print("⚠️  google-generativeai not installed")
        return _try_groq_then_rule(image_path, damage_type, severity, coverage_pct, num_detections)
    except Exception as e:
        print(f"⚠️  Gemini VLM error: {e}")
        return _try_groq_then_rule(image_path, damage_type, severity, coverage_pct, num_detections)


def _describe_with_groq(image_path: str, damage_type: str, severity: str,
                         coverage_pct: float, num_detections: int = 1) -> str:
    try:
        from groq import Groq

        if not os.path.exists(image_path):
            return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)

        with open(image_path, "rb") as f:
            image_data = base64.standard_b64encode(f.read()).decode("utf-8")

        ext = os.path.splitext(image_path)[1].lower()
        mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".png": "image/png", ".webp": "image/webp"}
        mime_type = mime_map.get(ext, "image/jpeg")

        client = Groq(api_key=GROQ_API_KEY)

        multi = f"{num_detections} instances" if num_detections > 1 else "an instance"
        prompt = (
            f"You are writing an official municipal road complaint report in India. "
            f"Detected: {damage_type} ({severity} severity), {multi}, "
            f"covering {coverage_pct:.1f}% of the road surface.\n\n"
            f"Write 2-3 sentences for the complaint describing the visible damage, "
            f"the risk to road users, and why urgent municipal action is needed. "
            f"Formal English. Do not start with 'I' or 'The image shows'."
        )

        response = client.chat.completions.create(
            model="llama-3.2-11b-vision-preview",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_data}"}},
                    {"type": "text", "text": prompt},
                ],
            }],
            max_tokens=250,
        )

        description = response.choices[0].message.content.strip()
        print("✅ Groq VLM description generated")
        return description

    except Exception as e:
        print(f"⚠️  Groq VLM error: {e}")
        return _describe_rule_based(damage_type, severity, coverage_pct, num_detections)


def _describe_rule_based(damage_type: str, severity: str, coverage_pct: float,
                         num_detections: int = 1) -> str:
    return (
        f"The model predicts {damage_type.lower()} in {num_detections} detected instance(s). "
        f"Summed bounding-box area is approximately {coverage_pct:.1f}% of the image; "
        "this is not a physical road-area measurement. "
        f"The rule-based priority level is {severity}. A qualified reviewer should verify the "
        "image and site conditions before deciding on any repair."
    )


if __name__ == "__main__":
    print(f"VLM Provider:   {VLM_PROVIDER}")
    print(f"Gemini key set: {'✅' if GEMINI_API_KEY else '❌'}")
    print(f"Groq key set:   {'✅' if GROQ_API_KEY else '❌'}")

    cases = [
        ("Pothole", "HIGH", 12.4, 3),
        ("Alligator Crack", "MEDIUM", 7.2, 1),
        ("Longitudinal Crack", "LOW", 2.1, 1),
    ]
    for damage, sev, cov, n in cases:
        desc = _describe_rule_based(damage, sev, cov, n)
        print(f"\n[{damage} | {sev} | {cov}% | {n} inst]")
        print(f"  {desc}")

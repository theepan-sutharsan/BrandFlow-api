import json
import re

from app.config import Config


def _language_instruction(language):
    instructions = {
        "english": "Write all content in English only.",
        "tamil": "Write all content in Tamil only (use Tamil script).",
        "bilingual": "Write content in both English and Tamil (bilingual format).",
    }
    return instructions.get(language, instructions["english"])


def _build_prompt(topic, content_type, language, brand_profile, platforms, source_text=None):
    platform_lines = []
    for p in platforms:
        platform_lines.append(
            f"- {p['name']} (slug: {p['slug']}): max {p['max_length']} chars, "
            f"max {p['hashtag_limit']} hashtags"
        )

    brand_section = ""
    if brand_profile:
        brand_section = (
            f"\nBrand voice: {brand_profile.get('tone', 'professional')}\n"
            f"Brand description: {brand_profile.get('description', '')}\n"
            f"Style sample to imitate: {brand_profile.get('sample_text', '')}\n"
        )

    source_section = ""
    if source_text:
        source_section = f"\nSource script/text to adapt:\n{source_text}\n"

    content_type_labels = {
        "caption": "social media caption",
        "script": "video script",
        "ad_copy": "advertising copy",
        "blog_post": "blog post",
        "hashtags": "hashtag and keyword suggestions",
    }

    prompt = f"""You are a social media content generator. Generate platform-specific content.

Topic: {topic}
Content type: {content_type_labels.get(content_type, content_type)}
Language: {_language_instruction(language)}
{brand_section}{source_section}
Target platforms:
{chr(10).join(platform_lines)}

Return ONLY a valid JSON array with one object per platform:
[{{"platform_slug": "instagram", "body": "...", "hashtags": "#tag1 #tag2"}}]

Respect each platform's character limit and hashtag limit. No markdown, no explanation — JSON only."""

    return prompt


def _mock_variants(topic, platforms, content_type="caption"):
    variants = []
    for p in platforms:
        slug = p["slug"] if isinstance(p, dict) else p.slug
        name = p["name"] if isinstance(p, dict) else p.name
        variants.append(
            {
                "platform_slug": slug,
                "body": f"[MOCK] {name}: {topic} — generated {content_type} content for demo.",
                "hashtags": "#Demo #BrandFlow #ContentGen",
            }
        )
    return variants


def _parse_claude_response(text):
    text = text.strip()
    json_match = re.search(r"\[[\s\S]*\]", text)
    if json_match:
        text = json_match.group(0)
    return json.loads(text)


def generate_variants(topic, content_type, language, brand_profile, platforms, source_text=None):
    brand_dict = None
    if brand_profile:
        brand_dict = brand_profile.to_dict() if hasattr(brand_profile, "to_dict") else brand_profile

    platform_dicts = []
    for p in platforms:
        if hasattr(p, "to_dict"):
            platform_dicts.append(p.to_dict())
        else:
            platform_dicts.append(p)

    if not Config.ANTHROPIC_API_KEY:
        return _mock_variants(topic, platform_dicts, content_type)

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        prompt = _build_prompt(
            topic, content_type, language, brand_dict, platform_dicts, source_text
        )

        message = client.messages.create(
            model=Config.CLAUDE_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )

        response_text = message.content[0].text
        variants = _parse_claude_response(response_text)

        slug_map = {p["slug"]: p for p in platform_dicts}
        validated = []
        for v in variants:
            slug = v.get("platform_slug", "")
            if slug in slug_map:
                validated.append(
                    {
                        "platform_slug": slug,
                        "body": v.get("body", ""),
                        "hashtags": v.get("hashtags", ""),
                    }
                )
        return validated if validated else _mock_variants(topic, platform_dicts, content_type)
    except Exception:
        raise


def generate_hashtag_suggestions(topic, platforms):
    return generate_variants(
        topic=topic,
        content_type="hashtags",
        language="english",
        brand_profile=None,
        platforms=platforms,
        source_text=None,
    )

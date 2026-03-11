from gemini_multimodal_agent import analyze_complaint
import json

text ="my neighbour jeffy broked her septic tank"
image_path = ""

result = analyze_complaint(text, image_path)
print("\n=== ANALYSIS RESULT ===")
print(result)
print("\n=== PARSED JSON ===")
try:
    # Extract JSON from markdown code blocks if present
    if "```json" in result:
        json_str = result.split("```json")[1].split("```")[0].strip()
    elif "```" in result:
        json_str = result.split("```")[1].split("```")[0].strip()
    else:
        json_str = result.strip()
    
    parsed = json.loads(json_str)
    print(json.dumps(parsed, indent=2))
    print(f"\n✓ Department: {parsed.get('department')}")
    print(f"✓ Issue Type: {parsed.get('issue_type')}")
    print(f"✓ Severity: {parsed.get('severity')}")
except Exception as e:
    print(f"Could not parse JSON: {e}")

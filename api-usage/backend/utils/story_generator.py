import google.generativeai as genai

# Configure Gemini API
genai.configure(api_key="AIzaSyAqNmFKgTXN2XE9ztWiS_ZKpwI4ZTOCwSM")

# Use Gemini Flash for speed or Gemini Pro for depth
model = genai.GenerativeModel("gemini-1.5-flash")


def generate_story(text: str) -> str:
    """
    Converts complex or technical text into clear, simple explanations with examples.
    """
    prompt = (
        "Please explain the following content in simple, clear language that anyone can understand. "
        "Break down complex concepts into easy-to-grasp explanations. "
        "Use practical examples, analogies, or comparisons when helpful to illustrate key points. "
        "Avoid jargon and technical terms unless necessary, and if you must use them, explain what they mean. "
        "Structure your explanation logically with the most important points first. "
        "Make it informative but conversational in tone:\n\n"
        f"{text}"
    )

    try:
        response = model.generate_content(prompt)
        print(response.text.strip())
        return response.text.strip()
    except Exception as e:
        print("Error while generating story from Gemini:", e)
        return "Failed to generate story-like explanation."

import os
import streamlit as st
from groq import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

MODEL_NAME = "openai/gpt-oss-120b"

st.set_page_config(
    page_title="AI Learning Roadmap Generator",
    page_icon="🗺️",
    layout="centered",
)


def get_api_key() -> str:
    try:
        if "GROQ_API_KEY" in st.secrets and st.secrets["GROQ_API_KEY"]:
            return str(st.secrets["GROQ_API_KEY"])
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "")


def calculate_study_hours(duration: str, daily_hours: float) -> tuple[int, float]:
    duration_days = {
        "1 Month": 30,
        "2 Months": 60,
        "3 Months": 90,
        "6 Months": 180,
        "9 Months": 270,
        "12 Months": 365,
    }

    if duration not in duration_days:
        raise ValueError("Invalid learning duration.")

    if not 0.5 <= daily_hours <= 8:
        raise ValueError("Daily study hours must be between 0.5 and 8.")

    total_days = duration_days[duration]
    total_hours = total_days * daily_hours
    return total_days, total_hours


def generate_learning_roadmap(
    client: Groq,
    skill: str,
    knowledge_level: str,
    duration: str,
    daily_hours: float,
) -> tuple[str, str]:
    clean_skill = skill.strip()
    if not clean_skill:
        return "Please enter a skill name.", ""

    if len(clean_skill) > 100:
        return "Skill name must not exceed 100 characters.", ""

    valid_levels = ["Beginner", "Intermediate", "Good Knowledge"]
    if knowledge_level not in valid_levels:
        return "Please select a valid knowledge level.", ""

    try:
        total_days, total_hours = calculate_study_hours(duration, daily_hours)
    except ValueError as exc:
        return str(exc), ""

    system_prompt = """
You are an expert learning path designer, educational consultant, and curriculum developer.

Your job is to create personalized learning roadmaps.

Follow these instructions:
1. Adapt the roadmap to the user's current knowledge.
2. Avoid repeating topics the learner already knows.
3. Divide the learning journey into logical phases.
4. Arrange topics according to prerequisites.
5. Allocate realistic time to each phase.
6. Do not exceed the available study hours.
7. Include practical exercises and projects.
8. Recommend useful learning resources.
9. Explain expected learning outcomes.
10. Include revision and assessments.
11. Avoid unrealistic workloads.
12. Use clear and organized Markdown formatting.
13. Identify optional topics if time is limited.
14. Do not invent resource URLs.
""".strip()

    user_prompt = f"""
Generate a personalized learning roadmap.

USER INFORMATION:
- Skill: {clean_skill}
- Current Knowledge Level: {knowledge_level}
- Learning Duration: {duration}
- Total Learning Days: {total_days}
- Daily Study Hours: {daily_hours}
- Total Available Learning Hours: {total_hours}

ROADMAP REQUIREMENTS:
1. Provide a learning overview.
2. Divide the roadmap into logical phases.
3. Include phase titles and timelines.
4. Include estimated study hours.
5. List topics and important concepts.
6. Explain the learning sequence.
7. Include practical exercises.
8. Include projects for each major phase.
9. Recommend learning resources.
10. Explain expected outcomes.
11. Include a weekly learning schedule.
12. Include revision and assessments.
13. Include a final capstone project.

IMPORTANT:
- The roadmap must be achievable within {total_days} days and {total_hours} hours.
- The sum of phase study hours must not exceed the available study hours.
- Adapt the roadmap to the selected knowledge level.
- Return the complete roadmap using structured Markdown.
""".strip()

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.5,
            max_tokens=6000,
        )

        roadmap = response.choices[0].message.content
        if not roadmap:
            return "AI returned an empty response.", ""

        summary = (
            f"### Your Learning Plan\n\n"
            f"- **Skill:** {clean_skill}\n"
            f"- **Knowledge Level:** {knowledge_level}\n"
            f"- **Duration:** {duration}\n"
            f"- **Daily Study Hours:** {daily_hours}\n"
            f"- **Total Available Hours:** {total_hours}"
        )
        return summary, roadmap

    except AuthenticationError:
        return "Authentication failed. Check your API key.", ""
    except RateLimitError:
        return "API rate limit reached. Try again later.", ""
    except APIConnectionError:
        return "Could not connect to Groq. Check your internet.", ""
    except APIStatusError as exc:
        return f"Groq API error: HTTP {exc.status_code}", ""
    except Exception as exc:
        return f"Unexpected error: {str(exc)[:300]}", ""


st.title("🗺️ AI-Powered Personalized Learning Roadmap Generator")
st.caption("Create your own learning journey with AI — powered by Groq")

default_key = get_api_key()
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Groq API Key",
        value=default_key,
        type="password",
        help="Add GROQ_API_KEY in Streamlit Secrets or enter it here.",
    )
    st.caption(f"Model: `{MODEL_NAME}`")

if not api_key:
    st.info("Enter your **GROQ_API_KEY** in the sidebar or add it to **Streamlit Secrets** to get started.")
    st.stop()

client = Groq(api_key=api_key)

st.divider()
st.subheader("1. Learning Preferences")

col1, col2 = st.columns(2)
with col1:
    skill_input = st.text_input(
        "Skill Name",
        placeholder="Example: Python, Machine Learning, Data Science",
    )
with col2:
    level_input = st.selectbox(
        "Current Knowledge Level",
        options=["Beginner", "Intermediate", "Good Knowledge"],
        index=0,
    )

col3, col4 = st.columns(2)
with col3:
    duration_input = st.selectbox(
        "Learning Duration",
        options=["1 Month", "2 Months", "3 Months", "6 Months", "9 Months", "12 Months"],
        index=2,
    )
with col4:
    hours_input = st.slider(
        "Daily Study Hours",
        min_value=0.5,
        max_value=8.0,
        value=2.0,
        step=0.5,
    )

generate_button = st.button("Generate My Learning Roadmap", type="primary", width="stretch")

if generate_button:
    with st.spinner("Generating your personalized learning roadmap..."):
        summary_text, roadmap_text = generate_learning_roadmap(
            client=client,
            skill=skill_input,
            knowledge_level=level_input,
            duration=duration_input,
            daily_hours=hours_input,
        )

    st.divider()
    st.subheader("2. Your Personalized Learning Plan")

    if not roadmap_text:
        st.error(summary_text)
    else:
        st.markdown(summary_text)
        st.divider()
        st.markdown(roadmap_text)

st.divider()
st.caption("**AI Learning Roadmap Generator** — Developed using Python, Groq API, and Streamlit.")
        st.divider()
        st.markdown(roadmap_text)

st.divider()
st.caption("**AI Learning Roadmap Generator** — Developed using Python, Groq API, and Streamlit.")

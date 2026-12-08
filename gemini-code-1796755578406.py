import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq free-tier inference")

# Get API key from environment or sidebar input
env_key = os.getenv("GROQ_API_KEY", "")
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=env_key,
        type="password",
        help="Get a free API key at console.groq.com",
    )
    model_name = st.selectbox(
        "Model",
        options=[
            "llama-3.1-8b-instant",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
        ],
        index=0,
    )

topic = st.text_input("Quiz Topic", placeholder="e.g., ISO/IEC 17025 lab quality or Python basics")
difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)


def generate_quiz(client: Groq, model: str, quiz_topic: str, level: str, count: int) -> list[dict]:
    prompt = f"""Create a {level.lower()} multiple-choice quiz about "{quiz_topic}" with {count} questions.

Return ONLY valid JSON matching this exact structure (no markdown fences, no extra text):
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this is correct."
    }}
  ]
}}
"""
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )
    raw = completion.choices[0].message.content
    data = json.loads(raw)
    return data.get("questions", [])


if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = []

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar or set GROQ_API_KEY in a .env file.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                groq_client = Groq(api_key=api_key)
                questions = generate_quiz(
                    client=groq_client,
                    model=model_name,
                    quiz_topic=topic.strip(),
                    level=difficulty,
                    count=num_questions,
                )
                if not questions:
                    st.error("No questions were returned. Try another topic or model.")
                else:
                    st.session_state.quiz_data = questions
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz_data:
    st.divider()
    user_answers = {}

    for idx, q in enumerate(st.session_state.quiz_data):
        st.subheader(f"Q{idx + 1}. {q['question']}")
        user_answers[idx] = st.radio(
            "Choose an answer:",
            options=q["options"],
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Quiz"):
        score = 0
        st.divider()
        st.subheader("Results")

        for idx, q in enumerate(st.session_state.quiz_data):
            selected = user_answers.get(idx)
            correct = q["answer"]
            is_correct = selected == correct
            if is_correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {selected or 'None'} | Correct answer: {correct}")
            if q.get("explanation"):
                st.caption(f"Explanation: {q['explanation']}")

        st.markdown(f"### Final Score: **{score} / {len(st.session_state.quiz_data)}**")
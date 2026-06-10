import streamlit as st
import ollama
import sqlite3
import random
import json

# ---------------- DATABASE ----------------

conn = sqlite3.connect("cyberguard.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS scores(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    score INTEGER
)
""")

conn.commit()

# ---------------- KNOWLEDGE BASE ----------------

try:
    with open("knowledge.txt", "r", encoding="utf-8") as f:
        knowledge = f.read()
except:
    knowledge = ""

# ---------------- PAGE ----------------

st.set_page_config(
    page_title="CyberGuard AI",
    page_icon="🔐",
    layout="wide"
)

st.title("🔐 CyberGuard AI")
st.caption("Cybersecurity Learning Assistant")

# ---------------- SESSION ----------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "xp" not in st.session_state:
    st.session_state.xp = 0

# ---------------- SIDEBAR ----------------

st.sidebar.title("⚙️ Settings")

model_choice = st.sidebar.selectbox(
    "Model",
    ["phi3", "tinyllama"]
)

persona = st.sidebar.selectbox(
    "Persona",
    [
        "Cybersecurity Teacher",
        "Ethical Hacker",
        "Security Analyst",
        "Quiz Master"
    ]
)

temperature = st.sidebar.slider(
    "Temperature",
    0.0,
    1.0,
    0.7
)

memory_window = st.sidebar.slider(
    "Memory Window",
    5,
    20,
    10
)

custom_prompt = st.sidebar.text_area(
    "Custom Prompt",
    ""
)

if st.sidebar.button("🗑 Clear Chat"):
    st.session_state.messages = []
    st.rerun()

st.sidebar.download_button(
    "⬇ Download Chat",
    str(st.session_state.messages),
    file_name="chat_history.txt"
)

# ---------------- LEVEL SYSTEM ----------------

if st.session_state.xp < 50:
    level = "🟢 Beginner"
elif st.session_state.xp < 100:
    level = "🔵 Security Analyst"
elif st.session_state.xp < 200:
    level = "🟠 Ethical Hacker"
else:
    level = "🔴 Cyber Expert"

st.sidebar.markdown("---")
st.sidebar.subheader("🏆 Profile")
st.sidebar.write(f"XP: {st.session_state.xp}")
st.sidebar.write(f"Level: {level}")

# ---------------- MODES ----------------

mode = st.sidebar.radio(
    "Select Mode",
    [
        "Chatbot",
        "Quiz",
        "Phishing Detector",
        "Leaderboard"
    ]
)

# ---------------- CHATBOT ----------------

if mode == "Chatbot":

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input(
        "Ask a cybersecurity question..."
    )

    if prompt:

        st.session_state.messages.append(
            {"role": "user", "content": prompt}
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        history = st.session_state.messages[-memory_window:]

        system_prompt = f"""
You are a {persona}.

Use this cybersecurity knowledge:

{knowledge}

Answer clearly and accurately.

{custom_prompt}
"""

        with st.chat_message("assistant"):

            full_response = ""

            placeholder = st.empty()

            stream = ollama.chat(
                model=model_choice,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    }
                ] + history,
                stream=True,
                options={
                    "temperature": temperature
                }
            )

            for chunk in stream:

                token = chunk["message"]["content"]

                full_response += token

                placeholder.markdown(
                    full_response + "▌"
                )

            placeholder.markdown(
                full_response
            )

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": full_response
            }
        )




# ---------------- QUIZ ----------------

elif mode == "Quiz":

    st.header("📝 AI Cybersecurity Quiz")

    if "quiz" not in st.session_state:

        quiz_prompt = f"""
Using this cybersecurity knowledge:

{knowledge}

Generate ONE cybersecurity multiple-choice question.

Return ONLY valid JSON:


    {{
    "question":"Question here",
    "options":[
        "Option A",
        "Option B",
        "Option C",
        "Option D"
    ],
    "answer":"Exact text of the correct option"

}}
"""

        try:

            response = ollama.chat(
                model=model_choice,
                messages=[
                    {
                        "role": "user",
                        "content": quiz_prompt
                    }
                ]
            )

            quiz_text = response["message"]["content"]

            #st.code(quiz_text)

            start = quiz_text.find("{")
            end = quiz_text.rfind("}") + 1

            try:

                quiz_json = quiz_text[start:end]

                st.session_state.quiz = json.loads(
                    quiz_json
                )

            except:

                st.session_state.quiz = {
                    "question": "What does VPN stand for?",
                    "options": [
                        "Virtual Private Network",
                        "Virtual Public Network",
                        "Verified Private Node",
                        "Visual Protocol Network"
                    ],
                    "answer": "Virtual Private Network"
                }

        except Exception as e:

            st.error(
                f"Quiz generation failed: {e}"
            )

    

    if "quiz" in st.session_state:

        q = st.session_state.quiz

        answer = st.radio(
            q["question"],
            q["options"],
            index=None
        )

        if st.button("Submit"):

            if answer is None:

                st.warning(
                    "⚠️ Please select an option first."
                )

            else:

                correct_answer = q["answer"]

                if correct_answer.startswith("Option"):

                    option_map = {
                        "Option A": q["options"][0],
                        "Option B": q["options"][1],
                        "Option C": q["options"][2],
                        "Option D": q["options"][3]
                    }

                    correct_answer = option_map.get(
                        correct_answer,
                        correct_answer
                    )

                if answer == correct_answer:

                    st.success("✅ Correct!")

                    st.session_state.xp += 10

                    cursor.execute(
                        "INSERT INTO scores(score) VALUES(?)",
                        (st.session_state.xp,)
                    )

                    conn.commit()

                else:

                    st.error(
                        f"❌ Correct answer: {correct_answer}"
                    )

        if st.button("🔄 Next Question"):

            del st.session_state.quiz

            st.rerun()
           

# ---------------- PHISHING DETECTOR ----------------

elif mode == "Phishing Detector":

    st.header("🎣 Phishing Detector")

    email_text = st.text_area(
        "Paste email text"
    )

    if st.button("Analyze"):

        result = ollama.chat(
            model=model_choice,
            messages=[
                {
                    "role": "system",
                    "content":
                    """
Analyze the email.

Detect phishing indicators.

Explain risks clearly.
"""
                },
                {
                    "role": "user",
                    "content": email_text
                }
            ]
        )

        st.write(
            result["message"]["content"]
        )

# ---------------- LEADERBOARD ----------------

elif mode == "Leaderboard":

    st.header("🏆 Leaderboard")

    cursor.execute(
        "SELECT score FROM scores ORDER BY score DESC LIMIT 10"
    )

    rows = cursor.fetchall()

    if rows:

        for i, row in enumerate(rows, start=1):
            st.write(
                f"{i}. {row[0]} XP"
            )

    else:

        st.info(
            "No scores yet."
        )
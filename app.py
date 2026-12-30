import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from pypdf import PdfReader

load_dotenv()
st.set_page_config(page_title="AI Study Assistant", page_icon="🎓", layout="wide")

st.markdown("""<style>
.hero { background: linear-gradient(120deg, #0b2545, #0f766e); border-radius: 16px;
        padding: 26px 30px; margin-bottom: 20px; }
.hero h1 { color: #ffffff; font-size: 28px; margin: 0; padding: 0; }
.hero p { color: #d5f5f0; margin: 6px 0 0 0; }
</style>""", unsafe_allow_html=True)

s = st.session_state
s.setdefault("chat", [])
s.setdefault("tasks", [])
s.setdefault("notes", [])


def header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


def read_file(file):
    if file is None:
        return ""
    if file.name.lower().endswith(".pdf"):
        return "\n".join(p.extract_text() or "" for p in PdfReader(file).pages)
    return file.read().decode("utf-8", errors="ignore")


def ask_ai(key, material, question):
    reply = Groq(api_key=key).chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system",
             "content": "You are a professional study assistant. Answer clearly and concisely, "
                        "in the language of the question."},
            {"role": "user",
             "content": f"Study material:\n{material[:12000]}\n\nQuestion: {question}"},
        ],
    )
    return reply.choices[0].message.content


st.sidebar.title("🎓 AI Study Assistant")
page = st.sidebar.radio("Navigation", ["Ask AI", "Dashboard", "Tasks", "Notes", "Marks"])

if page == "Dashboard":
    header("AI Study Assistant", "Plan, learn and track your progress in one place.")
    done = sum(t["done"] for t in s.tasks)
    a, b, c, d = st.columns(4)
    a.metric("Questions asked", len(s.chat), border=True)
    b.metric("Total tasks", len(s.tasks), border=True)
    c.metric("Completed", done, border=True)
    d.metric("Notes", len(s.notes), border=True)
    if s.tasks:
        st.progress(done / len(s.tasks), text="Task progress")
    else:
        st.info("Add your first task from the Tasks page.")

elif page == "Ask AI":
    header("Ask AI", "Upload your study material and ask a question.")
    file = st.file_uploader("Study material (PDF or TXT, optional)", type=["pdf", "txt"])
    with st.form("ask", clear_on_submit=True):
        question = st.text_area("Your question")
        sent = st.form_submit_button("Get answer", type="primary")
    if sent and question.strip():
        key = os.getenv("GROQ_API_KEY")
        if not key:
            st.error("GROQ_API_KEY is missing. Add it to your .env file.")
        else:
            try:
                with st.spinner("Preparing your answer..."):
                    s.chat.append((question, ask_ai(key, read_file(file), question)))
            except Exception as error:
                st.error(f"Could not get an answer: {error}")
    for question, answer in reversed(s.chat):
        with st.container(border=True):
            st.markdown(f"**{question}**")
            st.markdown(answer)

elif page == "Tasks":
    header("Tasks", "Keep track of your study goals.")
    with st.form("task", clear_on_submit=True):
        name = st.text_input("New task")
        if st.form_submit_button("Add task", type="primary") and name.strip():
            s.tasks.append({"name": name, "done": False})
    for i, task in enumerate(s.tasks):
        task["done"] = st.checkbox(task["name"], value=task["done"], key=f"task{i}")

elif page == "Notes":
    header("Notes", "Save key points for revision.")
    with st.form("note", clear_on_submit=True):
        title = st.text_input("Title")
        body = st.text_area("Note")
        if st.form_submit_button("Save note", type="primary") and title.strip():
            s.notes.append((title, body))
    for title, body in s.notes:
        with st.expander(title):
            st.write(body)
    if s.notes:
        text = "\n\n".join(f"{t}\n{b}" for t, b in s.notes)
        st.download_button("Download notes", text, "notes.txt")

else:
    header("Marks Calculator", "Check your percentage and grade.")
    total = st.number_input("Total marks", min_value=1, value=100)
    obtained = st.number_input("Obtained marks", min_value=0, max_value=int(total), value=0)
    percent = obtained / total * 100
    grade = "A+" if percent >= 80 else "A" if percent >= 70 else "B" if percent >= 60 \
        else "C" if percent >= 50 else "Needs improvement"
    a, b = st.columns(2)
    a.metric("Percentage", f"{percent:.1f}%", border=True)
    b.metric("Grade", grade, border=True)
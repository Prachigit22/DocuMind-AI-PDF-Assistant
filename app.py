import streamlit as st
from pypdf import PdfReader
from google import genai
import re
from collections import Counter

st.set_page_config(page_title="DocuMind AI | Smart PDF Assistant", page_icon="📄", layout="wide")

st.title("📄 DocuMind AI — Smart PDF & Study Notes Assistant")
st.markdown("Upload any **PDF Study Notes or Document** to generate instant summaries, key exam topics, and AI-powered Q&A.")

with st.sidebar:
    st.header("⚙️ AI Settings")
    api_key = st.text_input("Google Gemini API Key (Optional)", type="password", help="Enter your Gemini API key for deep generative answers, or leave blank to use built-in Smart NLP mode.")
    st.info("💡 **Mode:** " + ("Generative AI (Gemini)" if api_key else "Built-in Smart NLP Engine (Offline Ready)"))

uploaded_file = st.file_uploader("Upload your PDF file", type=["pdf"])

def extract_text(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"
    return text.strip()

def smart_summary(text, num_sentences=5):
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 30]
    return "\n\n".join(f"• {s}" for s in sentences[:num_sentences]) if sentences else text[:600]

def extract_keywords(text, top_n=8):
    stop_words = {"the", "and", "is", "in", "to", "of", "a", "for", "that", "with", "as", "on", "are", "this", "by", "be", "or", "from", "at", "an"}
    words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b', text) if w.lower() not in stop_words]
    return [word.upper() for word, _ in Counter(words).most_common(top_n)]

def local_qa(text, question):
    q_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', question.lower()))
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 20]
    scored = sorted(sentences, key=lambda s: len(q_words.intersection(set(re.findall(r'\b[a-zA-Z]{3,}\b', s.lower())))), reverse=True)
    return " ".join(scored[:3]) if scored else "Could not find an exact match in the document."

if uploaded_file:
    with st.spinner("Reading and analyzing your PDF..."):
        doc_text = extract_text(uploaded_file)

    if not doc_text:
        st.error("No readable text found in this PDF.")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Words", len(doc_text.split()))
        col2.metric("Total Characters", len(doc_text))
        col3.metric("Status", "Analyzed Ready ✅")

        tab1, tab2, tab3 = st.tabs(["📌 Smart Summary & Keywords", "💬 Ask Questions (AI Q&A)", "📝 Full Extracted Text"])

        with tab1:
            st.subheader("Key Exam Topics / Top Keywords")
            keywords = extract_keywords(doc_text)
            st.write("  |  ".join([f"**`{k}`**" for k in keywords]))

            st.subheader("Executive Summary")
            if api_key:
                try:
                    client = genai.Client(api_key=api_key)
                    resp = client.models.generate_content(model="gemini-2.5-flash", contents=f"Summarize these study notes in 5 clear bullet points:\n\n{doc_text[:12000]}")
                    st.write(resp.text)
                except Exception as e:
                    st.warning(f"API fallback to Smart NLP: {e}")
                    st.write(smart_summary(doc_text))
            else:
                st.write(smart_summary(doc_text))

        with tab2:
            st.subheader("Ask Anything About Your Notes")
            user_q = st.text_input("Enter your question (e.g., What are the main concepts explained in this document?)")
            if st.button("Get AI Answer") and user_q:
                if api_key:
                    try:
                        client = genai.Client(api_key=api_key)
                        resp = client.models.generate_content(model="gemini-2.5-flash", contents=f"Answer based on this document:\n{doc_text[:12000]}\n\nQuestion: {user_q}")
                        st.success(resp.text)
                    except Exception as e:
                        st.info(local_qa(doc_text, user_q))
                else:
                    st.info(local_qa(doc_text, user_q))

        with tab3:
            st.text_area("Extracted Document Content", doc_text, height=300)
else:
    st.info("👆 Upload a PDF file above (for example, your Resume PDF or any college notes PDF) to test DocuMind AI!")

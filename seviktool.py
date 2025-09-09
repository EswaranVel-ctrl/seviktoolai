import streamlit as st
import io
import requests
import json
import os
import tempfile
from gtts import gTTS

# Set up the Streamlit page configuration
st.set_page_config(
    page_title="Sevik - AI Audiobook Creator",
    page_icon="🎵",
    layout="wide",
)


# --- Helper Functions for AI Models ---

# This function is now replaced by the Gemini API call
# @st.cache_resource(show_spinner="Initializing LLM for text rewriting...")
# def load_llm_pipeline():
#     return pipeline("text-generation", model="distilbert/distilgpt2")

@st.cache_resource(show_spinner="Initializing TTS engine...")
def load_tts_engine():
    """
    Initializes the gTTS engine.
    """
    return gTTS


def rewrite_text_with_gemini_api(text, tone):
    """
    Rewrites the input text using the Gemini API for faster performance.
    """
    api_key = "AIzaSyAN73Cpgb7xEqZDzRd0AoBCp4ZY9o3nEik"
    if not api_key:
        return "API key not set. Please contact the developer."

    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key={api_key}"

    if tone == "Neutral":
        prompt = f"Rewrite the following text in a neutral, objective tone:\n\n'{text}'"
    elif tone == "Suspenseful":
        prompt = f"Rewrite the following text to create a sense of suspense and mystery:\n\n'{text}'"
    elif tone == "Inspiring":
        prompt = f"Rewrite the following text in an inspiring and uplifting tone:\n\n'{text}'"
    else:
        return text

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
    }

    headers = {
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(api_url, headers=headers, data=json.dumps(payload))
        response.raise_for_status()  # Raises an HTTPError for bad responses (4xx or 5xx)
        result = response.json()
        generated_text = result['candidates'][0]['content']['parts'][0]['text']
        return generated_text.strip()
    except requests.exceptions.RequestException as e:
        st.error(f"Error during API call: {e}")
        return "Sorry, I couldn't rewrite the text. Please try again."
    except KeyError:
        st.error("Invalid API response format.")
        return "Sorry, I couldn't rewrite the text. Please try again."


def generate_audio_with_tts(text):
    """
    Converts text to an in-memory audio file using gTTS.
    """
    gtts_engine = load_tts_engine()
    try:
        audio_stream = io.BytesIO()
        tts = gtts_engine(text, lang='en')
        tts.write_to_fp(audio_stream)
        audio_stream.seek(0)
        return audio_stream
    except Exception as e:
        st.error(f"Error generating audio: {e}")
        return None


# --- Main Streamlit App Layout ---

st.title("Sevik 🎵")
st.markdown("Your personal AI-powered audiobook creation system.")

# Text input and file upload
with st.container():
    st.subheader("1. Enter Your Content")
    col1, col2 = st.columns([1, 1])

    with col1:
        def update_text_from_file():
            if st.session_state.file_uploader:
                file_content = st.session_state.file_uploader.read().decode("utf-8")
                st.session_state.text_input = file_content


        st.file_uploader(
            "Upload a .txt file",
            type=["txt"],
            key="file_uploader",
            on_change=update_text_from_file
        )

        input_text = st.text_area(
            "Or paste your text here:",
            height=300,
            key="text_input",
            placeholder="Pasted text will be processed instead of the uploaded file."
        )

    with col2:
        st.subheader("2. Choose Tone & Voice")
        selected_tone = st.radio(
            "Select a tone for the narration:",
            ("Neutral", "Suspenseful", "Inspiring"),
            index=0,
            key="selected_tone"
        )

        st.selectbox(
            "Select a narrator voice:",
            ("Lisa (Default)", "Michael", "Allison"),
            index=0,
            disabled=True,
            key="voice_select"
        )
        st.caption("Note: Voice selection is a planned feature and not yet implemented in this prototype.")

        if st.button("Generate Audiobook", type="primary"):
            if not st.session_state.text_input:
                st.warning("Please enter or upload text to begin.")
            else:
                with st.spinner("Rewriting text and generating audio..."):
                    st.session_state.rewritten_text = rewrite_text_with_gemini_api(
                        st.session_state.text_input,
                        st.session_state.selected_tone
                    )

                    if st.session_state.rewritten_text:
                        st.session_state.audio_data = generate_audio_with_tts(
                            st.session_state.rewritten_text
                        )
                        if st.session_state.audio_data:
                            st.success("Audiobook generated successfully!")

# --- Display Results ---
if "rewritten_text" in st.session_state and st.session_state.rewritten_text:
    st.markdown("---")
    st.subheader("3. Preview & Download")

    col_orig, col_rewritten = st.columns(2)

    with col_orig:
        st.markdown("**Original Text**")
        st.markdown(st.session_state.text_input)

    with col_rewritten:
        st.markdown(f"**Tone-Adapted Text ({st.session_state.selected_tone})**")
        st.markdown(st.session_state.rewritten_text)

    st.markdown("---")

    if "audio_data" in st.session_state and st.session_state.audio_data:
        st.markdown("### Listen to the Narration")
        st.audio(st.session_state.audio_data, format="audio/mpeg")

        st.markdown("### Download the Audiobook")
        st.download_button(
            label="Download as MP3",
            data=st.session_state.audio_data,
            file_name="echoverse_narration.mp3",
            mime="audio/mpeg"
        )

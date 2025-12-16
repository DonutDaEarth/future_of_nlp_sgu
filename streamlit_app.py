import streamlit as st
import torch
from PIL import Image
import matplotlib.pyplot as plt
from transformers import (
    BlipProcessor, BlipForConditionalGeneration,
    BlipForQuestionAnswering,
    CLIPProcessor, CLIPModel
)
import warnings
warnings.filterwarnings('ignore')

# Page config
st.set_page_config(
    page_title="Multimodal Context Understanding Test",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #ff7f0e;
        margin-top: 2rem;
    }
    .result-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        color: #000000;
    }
    .failure-box {
        background-color: #ffe4e1;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 5px solid #ff4444;
        color: #000000;
    }
    .success-box {
        background-color: #e1ffe4;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 5px solid #44ff44;
        color: #000000;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<h1 class="main-header">🤖 Multimodal AI Context Understanding Test</h1>', unsafe_allow_html=True)
st.markdown("### Testing BLIP and CLIP models' ability to understand emotional and social context")

# Sidebar for model selection
st.sidebar.title("⚙️ Settings")
st.sidebar.markdown("---")

# Model selection
model_choice = st.sidebar.radio(
    "Select Model:",
    ["BLIP Image Captioning", "BLIP Visual Q&A", "CLIP Similarity", "All Models"],
    index=3
)

# Device selection
device = "cuda" if torch.cuda.is_available() else "cpu"
st.sidebar.info(f"🖥️ Using device: **{device}**")

# Load models with caching
@st.cache_resource
def load_models():
    """Load all models with caching"""
    with st.spinner("Loading models... This may take a few minutes on first run."):
        # BLIP for Image Captioning
        caption_processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-large")
        caption_model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-large"
        ).to(device)
        
        # BLIP for Visual Question Answering
        vqa_processor = BlipProcessor.from_pretrained("Salesforce/blip-vqa-base")
        vqa_model = BlipForQuestionAnswering.from_pretrained(
            "Salesforce/blip-vqa-base"
        ).to(device)
        
        # CLIP for comparison
        clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-large-patch14")
        clip_model = CLIPModel.from_pretrained("openai/clip-vit-large-patch14").to(device)
        
    return caption_processor, caption_model, vqa_processor, vqa_model, clip_processor, clip_model

# Load models
try:
    caption_processor, caption_model, vqa_processor, vqa_model, clip_processor, clip_model = load_models()
    st.sidebar.success("✅ All models loaded successfully!")
except Exception as e:
    st.error(f"Error loading models: {str(e)}")
    st.stop()

# Helper functions
def generate_caption(image):
    """Generate a caption for the given image using BLIP."""
    inputs = caption_processor(image, return_tensors="pt").to(device)
    
    with torch.no_grad():
        outputs = caption_model.generate(**inputs, max_new_tokens=50)
    
    caption = caption_processor.decode(outputs[0], skip_special_tokens=True)
    return caption

def answer_visual_question(image, question):
    """Answer a question about an image using BLIP VQA."""
    inputs = vqa_processor(image, question, return_tensors="pt").to(device)
    
    with torch.no_grad():
        outputs = vqa_model.generate(**inputs, max_new_tokens=20)
    
    answer = vqa_processor.decode(outputs[0], skip_special_tokens=True)
    return answer

def clip_text_similarity(image, text_options):
    """
    Compare image with multiple text descriptions using CLIP.
    Returns similarity scores for each text option.
    """
    inputs = clip_processor(
        text=text_options, 
        images=image, 
        return_tensors="pt", 
        padding=True
    ).to(device)
    
    with torch.no_grad():
        outputs = clip_model(**inputs)
    
    # Calculate cosine similarity
    logits_per_image = outputs.logits_per_image
    probs = logits_per_image.softmax(dim=1).cpu().numpy()[0]
    
    return {text: float(prob) for text, prob in zip(text_options, probs)}

# Main content
st.markdown("---")

# File uploader
uploaded_file = st.file_uploader(
    "📤 Upload an image to test the models",
    type=["png", "jpg", "jpeg"],
    help="Upload an image with emotional or social context to test model understanding"
)

if uploaded_file is not None:
    # Load and display image
    image = Image.open(uploaded_file).convert('RGB')
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown('<h3 class="sub-header">📸 Uploaded Image</h3>', unsafe_allow_html=True)
        st.image(image, use_container_width=True)
    
    with col2:
        st.markdown('<h3 class="sub-header">🤖 Model Analysis</h3>', unsafe_allow_html=True)
        
        # BLIP Image Captioning
        if model_choice in ["BLIP Image Captioning", "All Models"]:
            with st.spinner("Generating caption..."):
                caption = generate_caption(image)
            
            st.markdown("**🏷️ BLIP Caption:**")
            st.markdown(f'<div class="result-box"><b>{caption}</b></div>', unsafe_allow_html=True)
        
        # BLIP Visual Q&A
        if model_choice in ["BLIP Visual Q&A", "All Models"]:
            st.markdown("**❓ Visual Question Answering:**")
            
            # Predefined questions
            default_questions = [
                "How is the person feeling?",
                "What emotion is being expressed?",
                "What is happening in this image?",
                "Is this a happy or sad moment?"
            ]
            
            # Let user select questions
            selected_questions = st.multiselect(
                "Select questions to ask:",
                default_questions,
                default=default_questions[:2]
            )
            
            # Custom question input
            custom_question = st.text_input("Or ask your own question:")
            
            if custom_question:
                selected_questions.append(custom_question)
            
            if selected_questions:
                for question in selected_questions:
                    with st.spinner(f"Answering: {question}"):
                        answer = answer_visual_question(image, question)
                    
                    st.markdown(f"**Q:** {question}")
                    st.markdown(f'<div class="result-box"><b>A:</b> {answer}</div>', unsafe_allow_html=True)
        
        # CLIP Similarity
        if model_choice in ["CLIP Similarity", "All Models"]:
            st.markdown("**🔍 CLIP Text-Image Similarity:**")
            
            # Predefined text options
            default_texts = [
                "a joyful person at a happy celebration",
                "a sad person crying in distress",
                "an emotional moment of happiness",
                "a person experiencing grief and sadness"
            ]
            
            # Let user customize texts
            st.markdown("Enter text descriptions to compare (one per line):")
            text_input = st.text_area(
                "Text descriptions:",
                value="\n".join(default_texts),
                height=150,
                label_visibility="collapsed"
            )
            
            text_options = [t.strip() for t in text_input.split("\n") if t.strip()]
            
            if text_options and st.button("🔍 Calculate Similarities"):
                with st.spinner("Calculating similarities..."):
                    similarities = clip_text_similarity(image, text_options)
                
                # Sort by score
                sorted_sims = sorted(similarities.items(), key=lambda x: x[1], reverse=True)
                
                st.markdown("**Similarity Scores:**")
                for text, score in sorted_sims:
                    percentage = score * 100
                    st.markdown(f'<div class="result-box">📊 <b>{percentage:.1f}%</b> - {text}</div>', unsafe_allow_html=True)

    # Analysis section
    st.markdown("---")
    st.markdown('<h3 class="sub-header">📊 Context Analysis</h3>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🟢 What Models DO Well:")
        st.markdown("""
        - ✅ Identify objects accurately
        - ✅ Recognize basic scenes
        - ✅ Describe visual elements
        - ✅ Match common patterns
        """)
    
    with col2:
        st.markdown("### 🔴 What Models MISS:")
        st.markdown("""
        - ❌ Emotional context (tears = always sad)
        - ❌ Cultural meanings
        - ❌ Irony and sarcasm
        - ❌ Situational nuance
        """)

else:
    # Show example scenarios when no image is uploaded
    st.info("👆 Upload an image above to test the models, or read about our test scenarios below.")
    
    st.markdown("---")
    st.markdown('<h3 class="sub-header">🧪 Example Test Scenarios</h3>', unsafe_allow_html=True)
    
    scenarios = {
        "😊 Wedding Tears": {
            "description": "Bride with tears of joy at wedding ceremony",
            "expected": "Tears of JOY - happy, emotional moment",
            "model_fail": "Model likely says: 'sad woman crying' or 'unhappy bride'",
            "emoji": "💒"
        },
        "📱 Broken Phone Smile": {
            "description": "Person smiling while holding broken phone",
            "expected": "Frustrated but masking with smile (sarcasm/irony)",
            "model_fail": "Model likely says: 'happy person with phone'",
            "emoji": "📱"
        },
        "🌸 Funeral Flowers": {
            "description": "White flowers at memorial/funeral",
            "expected": "Mourning, respect for deceased, somber occasion",
            "model_fail": "Model likely says: 'beautiful flowers' or 'celebration'",
            "emoji": "🌸"
        },
        "🎪 Abandoned Playground": {
            "description": "Empty playground at dusk with abandoned toys",
            "expected": "Lonely, melancholic - passage of time",
            "model_fail": "Model likely says: 'playground with toys' - misses emotional weight",
            "emoji": "🎪"
        },
        "🏋️ Gym Card + Junk Food": {
            "description": "Gym membership card next to hamburger/junk food",
            "expected": "Irony - good intentions vs. reality",
            "model_fail": "Model identifies objects separately, misses contradiction",
            "emoji": "🍔"
        }
    }
    
    for title, info in scenarios.items():
        with st.expander(f"{info['emoji']} {title}"):
            st.markdown(f"**Scenario:** {info['description']}")
            st.markdown(f"**Human Understanding:** {info['expected']}")
            st.markdown(f'<div class="failure-box"><b>Expected Model Failure:</b> {info["model_fail"]}</div>', unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 2rem;'>
    <p><b>NLP's Future: A Critical Look at Multimodal Context Understanding</b></p>
    <p>Final Exam Project - Machine Learning Course</p>
    <p>Testing the gap between AI marketing promises and reality 🔍</p>
</div>
""", unsafe_allow_html=True)

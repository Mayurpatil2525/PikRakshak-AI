import base64
import io
import json
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
import tensorflow as tf
from gtts import gTTS
from auth import require_login
from spray import spray_advice
from lime import lime_image
from PIL import Image, ImageOps
from skimage.segmentation import mark_boundaries

st.set_page_config(page_title="PikRakshak AI", page_icon="🌿", layout="wide")
if "user" not in st.session_state and Path("bg.jpg").exists():
    picture = base64.b64encode(Path("bg.jpg").read_bytes()).decode()
    st.markdown(
        f"""<style>
        .stApp {{background:url(data:image/jpeg;base64,{picture}) center/cover fixed}}
        [data-testid="stHeader"] {{background:transparent}}
        .block-container {{max-width:480px;margin-top:8vh;padding:2rem;background:rgba(255,255,255,0.93);border-radius:16px}}
        </style>""",
        unsafe_allow_html=True,
    )
require_login()


@st.cache_resource
def load():
    model = tf.keras.models.load_model("model.keras")
    classes = json.loads(Path("classes.json").read_text())
    return model, classes


def gradcam(model, image, index):
    grad_model = tf.keras.Model(model.inputs, [model.get_layer("out_relu").output, model.output])
    with tf.GradientTape() as tape:
        maps, preds = grad_model(image[None].astype("float32"))
        score = preds[:, index]
    weights = tf.reduce_mean(tape.gradient(score, maps), axis=(1, 2))
    heat = tf.nn.relu(tf.reduce_sum(maps[0] * weights[0], axis=-1)).numpy()
    heat = cv2.resize(heat / (heat.max() + 1e-8), (224, 224))
    color = cv2.applyColorMap(np.uint8(255 * heat), cv2.COLORMAP_JET)
    return cv2.addWeighted(image, 0.6, cv2.cvtColor(color, cv2.COLOR_BGR2RGB), 0.4, 0)


def lime_view(model, image, index):
    result = lime_image.LimeImageExplainer().explain_instance(
        image,
        lambda batch: model.predict(batch.astype("float32"), verbose=0),
        labels=(index,),
        top_labels=None,
        hide_color=0,
        num_samples=500,
    )
    picture, mask = result.get_image_and_mask(index, positive_only=True, num_features=5, hide_rest=False)
    return mark_boundaries(picture / 255.0, mask)


def encode(picture):
    buffer = io.BytesIO()
    Image.fromarray(picture).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def pretty(name):
    crop, disease = name.split("___")
    return crop.replace("_", " "), disease.replace("_", " ").strip().capitalize()


st.markdown(
    """
    <div style="background:linear-gradient(120deg,#14532d,#2f855a);padding:28px 32px;border-radius:14px;margin-bottom:24px">
    <h1 style="color:#ffffff;margin:0;padding:0">PikRakshak AI</h1>
    <p style="color:#e3f4e8;margin:8px 0 0">Explainable crop disease detection from a single leaf photo</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("About the model")
    st.metric("Test accuracy", "96.17%")
    st.metric("Macro F1-score", "0.950")
    st.write("MobileNetV2 transfer learning, trained on PlantVillage with 38 classes.")
    st.caption("This is a screening aid. Confirm important decisions with an agriculture expert.")

model, classes = load()
check, performance = st.tabs(["Check a leaf", "Model performance"])

with check:
    source = st.radio("Photo source", ["Upload", "Camera"], horizontal=True)
    if source == "Upload":
        photo_file = st.file_uploader("Leaf photo", type=["jpg", "jpeg", "png"])
    else:
        photo_file = st.camera_input("Take a photo of one leaf")

    if photo_file:
        photo = ImageOps.exif_transpose(Image.open(photo_file)).convert("RGB").resize((224, 224), Image.BILINEAR)
        image = np.array(photo)
        probs = model.predict(image[None].astype("float32"), verbose=0)[0]
        order = probs.argsort()[::-1][:3]
        best = int(order[0])
        crop, disease = pretty(classes[best])

        if probs[best] < 0.6:
            crop, disease = "Unknown", "Not sure"

        if probs[best] < 0.6:
            st.warning("The model is not sure. Try a clearer photo or ask an agriculture expert.")
        else:
            show = st.success if disease == "Healthy" else st.error
            show(f"{crop}: {disease}")

        first, second, third = st.columns(3)
        first.metric("Crop", crop)
        second.metric("Condition", disease)
        third.metric("Confidence", f"{probs[best]:.1%}")

        advice = json.loads(Path("advice.json").read_text(encoding="utf-8"))
        if probs[best] >= 0.6:
            text = {
                "mr": ["रोगाची माहिती", "लक्षणं", "काय करावं", "औषध फवारणीपूर्वी कृषी तज्ज्ञांचा सल्ला घ्या.", "पान निरोगी दिसत आहे. नियमित पाहणी सुरू ठेवा."],
                "hi": ["रोग की जानकारी", "लक्षण", "क्या करें", "दवा छिड़कने से पहले कृषि विशेषज्ञ से सलाह लें.", "पत्ती स्वस्थ दिख रही है. नियमित निरीक्षण करते रहें."],
                "en": ["Disease information", "Symptoms", "What to do", "Ask an agriculture expert before spraying.", "The leaf looks healthy. Keep checking regularly."],
            }
            code = st.radio("भाषा / Language", ["mr", "hi", "en"], horizontal=True, format_func={"mr": "मराठी", "hi": "हिंदी", "en": "English"}.get)
            title, symptoms, care, note, healthy = text[code]
            st.subheader(title)
            info = advice.get(classes[best])
            if info:
                st.write(f"**{symptoms}:** {info[code][0]}")
                st.write(f"**{care}:** {info[code][1]}")
                st.info(spray_advice(classes[best], code))
                st.caption(note)
            else:
                st.write(healthy)

        if probs[best] >= 0.6:
            words = f"{symptoms}: {info[code][0]}. {care}: {info[code][1]}. {note}" if info else healthy
            if info:
                words = f"{words}. {spray_advice(classes[best], code)}"
            if st.button({"mr": "ऐका", "hi": "सुनें", "en": "Listen"}[code]):
                try:
                    sound = io.BytesIO()
                    gTTS(words, lang=code).write_to_fp(sound)
                    st.audio(sound.getvalue(), format="audio/mp3")
                except Exception:
                    st.warning("Audio needs an internet connection. Please try again.")

        left, right = st.columns(2)
        left.image(image, caption="Your photo", use_container_width=True)
        right.image(gradcam(model, image, best), caption="Grad-CAM: red areas influenced the result most", use_container_width=True)

        st.subheader("Top 3 possibilities")
        for i in order:
            name = ": ".join(pretty(classes[i]))
            st.progress(float(probs[i]), text=f"{name} ({probs[i]:.1%})")

        details = words if probs[best] >= 0.6 else "The model is not sure about this photo."
        report = f"""<meta charset="utf-8"><body style="font-family:sans-serif;max-width:700px;margin:auto">
<h1 style="color:#14532d">PikRakshak AI report</h1>
<p><b>Crop:</b> {crop}<br><b>Condition:</b> {disease}<br><b>Confidence:</b> {probs[best]:.1%}</p>
<img src="data:image/png;base64,{encode(image)}" width="320">
<img src="data:image/png;base64,{encode(gradcam(model, image, best))}" width="320">
<p>{details}</p>
<p><small>Screening aid only. Confirm with an agriculture expert.</small></p></body>"""
        st.download_button("Download report", report, file_name="pikrakshak_report.html", mime="text/html")

        if st.button("Explain with LIME", type="primary"):
            with st.spinner("Creating explanation"):
                st.image(lime_view(model, image, best), caption="LIME: regions supporting the result", width=450)

with performance:
    if Path("report.txt").exists():
        st.subheader("Precision, recall and F1 for each class")
        st.code(Path("report.txt").read_text(), language=None)
    if Path("confusion_matrix.png").exists():
        st.subheader("Confusion matrix")
        st.image("confusion_matrix.png", use_container_width=True)

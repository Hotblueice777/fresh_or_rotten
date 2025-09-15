from __future__ import annotations

import os
import io
from dotenv import load_dotenv  # type: ignore[reportMissingTypeStubs]
load_dotenv()

import requests  # type: ignore[reportMissingTypeStubs]
import streamlit as st  # type: ignore[reportMissingTypeStubs]
import altair as alt  # type: ignore[reportMissingTypeStubs]
from PIL import Image  # type: ignore[reportMissingTypeStubs]
import pandas as pd 

# ---------- Secrets helper: Streamlit Cloud secrets -> local .env fallback ----------
def get_secret(name: str, default: str | None = None) -> str:
    try:
        return st.secrets[name]  # Streamlit Cloud / .streamlit/secrets.toml
    except Exception:
        val = os.getenv(name, default)
        if val:
            return val
    raise RuntimeError(
        f"Missing required secret: {name}. Put it in .streamlit/secrets.toml or .env."
    )

PREDICTION_URL = get_secret("PREDICTION_URL") 
PREDICTION_KEY = get_secret("PREDICTION_KEY")
IMAGE_ENDPOINT = PREDICTION_URL.replace("/url", "/image")

HEADERS_JSON = {"Prediction-Key": PREDICTION_KEY, "Content-Type": "application/json"}
HEADERS_BIN  = {"Prediction-Key": PREDICTION_KEY, "Content-Type": "application/octet-stream"}


# ---------- Page look & feel ----------
st.set_page_config(page_title="Fruit Freshness Checker", page_icon="🍊", layout="wide")

st.markdown(
    """
       <style>
      .hero {
        padding: 18px 12px;
        background: linear-gradient(90deg,#ff8f70,#ff3d6e);
        color: white;
        border-radius: 16px;
        font-size: 54px;
        font-weight: 700;
        text-align: center;
        text-shadow: 2px 2px 6px rgba(0,0,0,0.3);
      }

      .card {
        border: 0 !important;
        background: transparent !important;
        padding: 0 !important;
        border-radius: 0 !important;
      }
      .card::before {
        content: "";
        display: block;
        height: 1px;
        background: #eaeaea;
        margin: 6px 0 14px 0; 
      }

      .badge {
        display:inline-block;
        padding:6px 10px;
        border-radius: 999px;
        background:#f5f5f7;
        font-weight:600;
        margin-right:8px;
      }

      .soft {
        color: #6b7280;
      }

  .stButton > button {
    background: #f5f5f5 !important; 
    background-image: none !important;   
    color: #333 !important;              
    border: 1px solid #ccc !important;   
    box-shadow: none !important;         
    transition: background-color .15s ease;
  }
  .stButton > button:hover,
  .stButton > button:focus {
    background: #e0e0e0 !important;      
    color: #111 !important;
    border-color: #bbb !important;
  }
  .stButton > button:active {
    background: #d9d9d9 !important;      
  }

.side-section-title { 
  font-weight: 600; 
  display: flex; 
  align-items: center; 
  gap: .5rem; 
  margin: 12px 0 6px 0;
}
.side-section-title .reset-icon {
  color:#9aa0a6;  
  font-size: 1.05rem;  
  line-height: 1;
}

    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="hero">🍊 Fresh or Rotten 🍊</div>', unsafe_allow_html=True)
st.markdown(
    "<div style='text-align: center; color: gray; font-size: 0.7em; margin-bottom:36px'>"
    "Paste an image URL <b>or</b> upload a file. We’ll call your "
    "<i>published</i> Custom Vision iteration and visualize the scores."
    "</div>",
    unsafe_allow_html=True,
)



# ---------- Sidebar (model controls/info) ----------
with st.sidebar:
    # 1) Model settings
    st.subheader("⚙️ Model Settings")
    threshold = st.slider("Confidence threshold", 0.0, 1.0, 0.5, 0.01)
    st.caption("Predictions below this threshold will be treated as low-confidence.")

    st.markdown("---") 

    # 2) Reset section
    st.markdown('<div class="side-section-title"><span class="reset-icon">↺</span> Reset</div>',
                unsafe_allow_html=True)
    st.caption("Want to start over?") 

    if st.button("Reset App", key="reset_app", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()



# ---------- Two-column layout ----------
left, right = st.columns([1.1, 1.4])

# State
if "predictions" not in st.session_state:
    st.session_state.predictions = None
if "img_to_show" not in st.session_state:
    st.session_state.img_to_show = None
if "raw_json" not in st.session_state:
    st.session_state.raw_json = None



# ---------- Left: inputs ----------
with left:
    st.markdown("#### 🧪 Try an Image")
    st.markdown('<div class="card">', unsafe_allow_html=True)

    url = st.text_input(
        "Image URL",
        placeholder="https://example.com/fruit.jpg",
        key="url_input"        
    )
    if st.button(
        "Analyze URL",
        use_container_width=True,
        key="btn_url",
        help="Call URL endpoint",
        type="secondary"
    ):
        if not url:
            st.warning("Please paste an image URL.")
        else:
            with st.spinner("Calling Azure…"):
                resp = requests.post(PREDICTION_URL, headers=HEADERS_JSON, json={"Url": url})
                if resp.ok:
                    data = resp.json()
                    st.session_state.predictions = data.get("predictions", [])
                    st.session_state.img_to_show = url
                    st.session_state.raw_json = data
                else:
                    st.error(f"Request failed: {resp.status_code} — {resp.text}")

    file = st.file_uploader(
        "Or upload a JPG/PNG (≤ 4 MB)",
        type=["jpg", "jpeg", "png"],
        key="file_uploader"
    )
    if st.button(
        "Analyze File",
        use_container_width=True,
        key="btn_file",
        help="Call image endpoint",
        type="secondary"
    ):
        if not file:
            st.info("Please choose a local image.")
        else:
            img = Image.open(file).convert("RGB")
            st.session_state.img_to_show = img
            file.seek(0)
            data = file.read()
            with st.spinner("Calling Azure…"):
                resp = requests.post(IMAGE_ENDPOINT, headers=HEADERS_BIN, data=data)
                if resp.ok:
                    data = resp.json()
                    st.session_state.predictions = data.get("predictions", [])
                    st.session_state.raw_json = data
                else:
                    st.error(f"Request failed: {resp.status_code} — {resp.text}")

    st.markdown("</div>", unsafe_allow_html=True)



# ---------- Right: results ----------
with right:
    st.markdown("#### 📊 Results")
    st.markdown('<div class="card">', unsafe_allow_html=True)

    # Image preview
    if st.session_state.img_to_show is not None:
        st.image(st.session_state.img_to_show, caption="Input image", use_container_width=True)

    preds = st.session_state.predictions
    if preds is None:
        st.markdown('<span class="soft">No predictions yet. Submit an image on the left.</span>', unsafe_allow_html=True)
    else:
        if not preds:
            st.info("No predictions returned.")
        else:
            preds = sorted(preds, key=lambda x: x["probability"], reverse=True)
            top = preds[0]
            label = top["tagName"]
            prob  = top["probability"]

            # headline badge
            st.markdown(
                f'<span class="badge" style="color:#0369a1;">Top: {label}</span>'
                f'<span class="badge">Confidence: {prob*100:.2f}%</span>',
                unsafe_allow_html=True,
            )

            # threshold hint
            if prob < threshold:
                st.warning(f"Top score {prob*100:.2f}% is below threshold {threshold*100:.0f}%. Treat with caution.")

            # bars
        try:
            import pandas as pd
            import altair as alt  # type: ignore[reportMissingTypeStubs]

            df = pd.DataFrame({
                "class": [p["tagName"] for p in preds],
                "prob":  [p["probability"] * 100 for p in preds], 
            })

            chart = (
                alt.Chart(df)
                .mark_bar(size=80, cornerRadiusEnd=1, opacity=0.5)  
                .encode(
                    x=alt.X("class:N", title=None, sort="-y"),
                    y=alt.Y("prob:Q", title="Confidence", axis=alt.Axis(format="%", grid=True)),
                    color=alt.value("#b7c6d4"),
                    tooltip=[
                        alt.Tooltip("class:N", title="Class"),
                        alt.Tooltip("prob:Q", title="Confidence", format=".2%"),
                    ],
                )
                .properties(height=260)
            )

            st.altair_chart(chart, use_container_width=True)

        except Exception as e:
            st.caption(f"(Altair chart failed: {e}. Falling back to progress bars.)")
            for p in preds:  
                st.write(f"**{p['tagName']}**")
                st.progress(min(max(p["probability"], 0.0), 1.0))

        with st.expander("Raw response (JSON)"):
            st.json(st.session_state.raw_json or {})

        st.markdown('</div>', unsafe_allow_html=True)


# ---------- Footer ----------
st.markdown(
    "<div style='text-align: center; color: gray; font-size: 0.6em; margin-top:32px'>"
    "© Joey_Qi — Azure Custom Vision: Multiclass (Fresh / Rotten)."
    "</div>",
    unsafe_allow_html=True,
)

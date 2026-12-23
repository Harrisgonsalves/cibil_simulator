import base64, io, random
from pathlib import Path
import streamlit as st
from PIL import Image, ImageDraw

TIPS = ["Use credit regularly and repay it on time.", "Think twice before being a guarantor.",
        "Don’t apply for many loans at once.", "A higher limit with the same spending lowers your ratio.",
        "Keep card use below 30%.", "Pay your dues promptly!", "Check your card statements.",
        "Limit new credit applications.", "Repay on time. Yes, again.",
        "A longer tenure lowers your EMI, but costs more interest."]


@st.cache_data
def cut_out(data):
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    img.thumbnail((400, 400))
    if img.getchannel("A").getextrema()[0] == 255:  # not transparent yet
        w, h = img.size
        for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            if img.getpixel(xy)[3]:
                ImageDraw.floodfill(img, xy, (0, 0, 0, 0), thresh=45)
    out = io.BytesIO()
    img.save(out, "PNG")
    return base64.b64encode(out.getvalue()).decode()


@st.fragment(run_every=10)
def mascot(upload):
    showing = st.session_state.get("bird", False)
    st.session_state.bird = not showing and random.random() < .6
    if not st.session_state.bird:
        return
    path = Path(__file__).parent / "assets" / "shoebill.png"
    data = upload.getvalue() if upload else path.read_bytes() if path.exists() else None
    face = (f'<img src="data:image/png;base64,{cut_out(data)}" width="120">' if data
            else '<span style="font-size:72px">🐦</span>')
    st.markdown(f'<div style="position:fixed;right:16px;bottom:16px;z-index:999;display:flex;'
                f'align-items:flex-end;pointer-events:none"><div style="background:#fff;color:#1a1113;'
                f'border-radius:14px 14px 0 14px;padding:10px;max-width:220px;margin-bottom:50px">'
                f'{random.choice(TIPS)}</div>{face}</div>', unsafe_allow_html=True)

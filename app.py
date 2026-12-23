import altair as alt
import pandas as pd
import streamlit as st
from engine import WEIGHTS, advice, band, colour, simulate
from mascot import mascot

st.set_page_config(page_title="CIBIL score simulator", layout="wide")
st.title("CIBIL score simulator")
st.caption("An estimate for learning. CIBIL’s real formula is private.")

with st.sidebar:
    st.header("Your details today")
    num = st.number_input
    base = dict(score=num("Current CIBIL score", 300, 900, 720),
                income=num("Monthly income ₹", 0, value=60000, step=1000),
                budget=num("Monthly repayment budget ₹", 0, value=20000, step=500),
                missed=num("Late payments, last 24 months", 0, 24, 1),
                age=num("Oldest account age, years", 0, 50, 3),
                inquiries=num("Credit applications, last 6 months", 0, 20, 1))
    target = num("Target score", 300, 900, 760)
    months = num("Reach it in (months)", 1, 60, 12)
    upload = st.file_uploader("Mascot picture", type=["png", "jpg", "jpeg", "webp"])

st.subheader("Loans and credit cards")
start = pd.DataFrame([["Card 1", "Card", 65000, 100000, 6000, 40.0, 0, 5],
                      ["Personal loan", "Loan", 180000, 0, 8500, 14.0, 24, 10]],
                     columns=["name", "type", "balance", "limit", "monthly", "rate", "emis_left", "due_day"])
table = st.data_editor(start, num_rows="dynamic", hide_index=True, column_config={
    "type": st.column_config.SelectboxColumn(options=["Card", "Loan"], required=True, default="Card"),
    **{c: st.column_config.NumberColumn(min_value=0, default=0)
       for c in ["balance", "limit", "monthly", "rate", "emis_left"]},
    "due_day": st.column_config.NumberColumn(min_value=1, max_value=31, default=1)})
accounts = table.fillna({"name": "Account", "type": "Card", "balance": 0, "limit": 0, "monthly": 0,
                         "rate": 0, "emis_left": 0, "due_day": 1}).to_dict("records")

st.subheader("Try an action before you take it")
ideal = st.toggle("Choose the best plan for me", help="Pays dues on time and puts spare budget on cards. Ignores the other actions.")
c1, c2, c3 = st.columns(3)
money = lambda col, label: col.number_input(label, 0, value=0, step=1000, disabled=ideal)
actions = dict(
    extra=money(c1, "Extra card payment a month ₹"), lump=money(c1, "One-time card payment ₹"),
    lump_month=c1.number_input("Pay it in month", 1, 60, 1, disabled=ideal),
    raise_limit=money(c2, "Raise card limit by ₹"), new_loan=money(c2, "New loan amount ₹"),
    new_emi=money(c2, "New loan EMI ₹"),
    new_cards=c3.number_input("New card applications", 0, 10, 0, disabled=ideal),
    new_month=c3.number_input("Apply in month", 1, 60, 1, disabled=ideal),
    miss=c3.number_input("Payments you miss", 0, 24, 0, disabled=ideal),
    close=c3.checkbox("Close oldest card (first in table)", disabled=ideal),
    guarantor=c3.checkbox("Guaranteed loan defaults", disabled=ideal))
if ideal:
    actions = dict(ideal=True)

span = max(12, months)
plan = simulate(base, accounts, actions, span)
same = simulate(base, accounts, {}, span)
end = plan[months]["score"]

for col, label, s in zip(st.columns(2), ["Score today", f"Your plan, month {months}"], [base["score"], end]):
    col.markdown(f'{label}<div style="font-size:4rem;font-weight:800;color:{colour(s)}">{s}</div>{band(s)}',
                 unsafe_allow_html=True)
if end >= target:
    first = next(r["month"] for r in plan if r["score"] >= target)
    st.success(f"Target {target} met by your deadline (first reached in month {first}).")
else:
    st.error(f"{target - end} points short of {target} by month {months}.")

st.subheader("Score trend")
df = pd.DataFrame([dict(Month=r["month"], Score=r["score"], Line=name)
                   for name, rows in (("Your plan", plan), ("No changes", same)) for r in rows])
lines = alt.Chart(df).mark_line(strokeWidth=3).encode(
    x="Month:Q", y=alt.Y("Score:Q", scale=alt.Scale(zero=False)),
    color=alt.Color("Line:N", scale=alt.Scale(domain=["Your plan", "No changes"], range=["#ff5a5f", "#888888"])))
goal = alt.Chart(pd.DataFrame({"Score": [target]})).mark_rule(color="white", strokeDash=[6, 5]).encode(y="Score:Q")
st.altair_chart(lines + goal, use_container_width=True)
st.caption("Total outstanding debt under your plan (₹)")
st.line_chart(pd.DataFrame(plan).set_index("month")["debt"], color="#e5383b")

left, right = st.columns(2)
with left:
    st.subheader("What is affecting your score")
    for (name, weight), value in zip(WEIGHTS.items(), plan[0]["factors"]):
        st.progress(float(value), text=f"{name} ({weight}%): {value:.0%}")
with right:
    st.subheader("What to do next")
    for i, tip in enumerate(advice(base, accounts), 1):
        st.write(f"{i}. {tip}")

st.subheader("Payment schedule")
st.dataframe(pd.DataFrame(accounts, columns=start.columns)[["name", "monthly", "due_day", "emis_left"]]
             .sort_values("due_day"), hide_index=True)
mascot(upload)

"""Rule-based score model. No training."""
WEIGHTS = {"Payment history": 35, "Credit utilisation": 30, "Credit age": 15,
           "Credit mix": 10, "New applications": 10}
NO_ACTIONS = dict(extra=0, lump=0, lump_month=1, raise_limit=0, miss=0, new_loan=0,
                  new_emi=0, new_cards=0, new_month=1, close=False, guarantor=False, ideal=False)


def colour(score):
    for limit, c in ((550, "#ff2d2d"), (650, "#ff6a3d"), (700, "#f5a623"), (750, "#b5d33d")):
        if score < limit:
            return c
    return "#2ecc71"


def band(score):
    if score < 650:
        return "Low to poor: higher chance of rejection"
    if score < 700:
        return "Fair: moderate approval odds"
    if score < 750:
        return "Good: solid standing"
    return "Excellent: strongest approval odds"


def util_factor(u):
    pts = [(0, .95), (.1, 1), (.3, .85), (.5, .55), (.75, .25), (1, 0)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if u <= x1:
            return y0 + (y1 - y0) * (u - x0) / (x1 - x0)
    return 0


def simulate(base, accounts, actions, months):
    w = {**NO_ACTIONS, **actions}
    accts = [dict(a) for a in accounts]
    first_card = next((a for a in accts if a["type"] == "Card"), None)
    applied, rows = [], []
    start = max(1, w["new_month"])
    for m in range(months + 1):
        if m:
            if w["new_loan"] > 0 and m == start:
                accts.append(dict(type="Loan", balance=w["new_loan"], limit=0,
                                  monthly=w["new_emi"], rate=14))
                applied.append(m)
            if m == start:
                applied += [m] * int(w["new_cards"])
            missing = m <= w["miss"]
            spare = base["budget"]
            for a in accts:
                a["balance"] *= 1 + a["rate"] / 1200
                due = a["balance"] * .05 if w["ideal"] and a["type"] == "Card" else a["monthly"]
                paid = 0 if missing else min(due, a["balance"])
                a["balance"] -= paid
                spare -= paid
            more = 0
            if not missing:
                more = max(0, spare) if w["ideal"] else w["extra"]
                if m == max(1, w["lump_month"]):
                    more += w["lump"]
            for c in sorted((a for a in accts if a["type"] == "Card"), key=lambda a: -a["rate"]):
                p = min(more, c["balance"])
                c["balance"] -= p
                more -= p
        closed = w["close"] and m > 0 and first_card is not None
        cards = [a for a in accts if a["type"] == "Card"]
        open_cards = [a for a in cards if not (closed and a is first_card)]
        limit = sum(a["limit"] for a in open_cards) + (w["raise_limit"] if m else 0)
        used = sum(a["balance"] for a in cards)
        util = used / limit if limit else (1 if used else 0)
        bad = base["missed"] * max(0, 1 - (6 + m) / 36)
        bad += min(m, w["miss"]) * 1.5 * max(.5, 1 - max(0, m - w["miss"]) / 36)
        age = max(0, base["age"] + m / 12 - (1.5 if closed else 0) - len(applied) * .5)
        inq = base["inquiries"] * (1 if m < 6 else .5 if m < 12 else 0)
        inq += sum(1 for i in applied if m - i < 12)
        loans = any(a["type"] == "Loan" and a["balance"] > 0 for a in accts)
        factors = [max(0, 1 - .18 * bad), util_factor(util) if cards else .7,
                   min(1, age / 8), 1 if loans and open_cards else .6 if loans or open_cards else .3,
                   max(0, 1 - .2 * inq)]
        points = sum(k * 6 * f for k, f in zip(WEIGHTS.values(), factors))
        rows.append(dict(month=m, factors=factors, points=points,
                         debt=sum(a["balance"] for a in accts)))
    for r in rows:
        penalty = 60 if w["guarantor"] and r["month"] else 0
        raw = base["score"] + .7 * (r["points"] - rows[0]["points"]) - penalty
        r["score"] = round(min(900, max(300, raw)))
    return rows


def advice(base, accounts):
    cards = [a for a in accounts if a["type"] == "Card"]
    need = sum(a["balance"] * .05 if a["type"] == "Card" else a["monthly"] for a in accounts)
    tips = []
    if base["budget"] < need:
        tips.append(f"Your budget is ₹{need - base['budget']:,.0f} short of EMIs plus card minimums "
                    "(assumed 5%). Cut spending or ask your lender about a longer tenure.")
    else:
        tips.append(f"Set up autopay. Pay ₹{need:,.0f} in EMIs and minimums, then put the spare "
                    f"₹{base['budget'] - need:,.0f} on cards, highest interest first.")
    used, limit = sum(a["balance"] for a in cards), sum(a["limit"] for a in cards)
    if limit and used > .3 * limit:
        tips.append(f"Card use is {used / limit:.0%}. Pay down ₹{used - .3 * limit:,.0f} to get under 30%.")
    if base["inquiries"]:
        tips.append("Don’t apply for new credit for at least 6 months.")
    if cards:
        tips.append("Keep your oldest card open and avoid being a guarantor.")
    if base["missed"]:
        tips.append("Late payments fade with time. Check your CIBIL report and dispute any errors.")
    if base["budget"] > base["income"] * .5:
        tips.append("Your repayment budget is over half your income. Check that you can sustain it.")
    return tips

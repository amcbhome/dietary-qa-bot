from io import StringIO
import re
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Dietary Q&A Bot",
    page_icon="🥗",
    layout="centered",
    initial_sidebar_state="collapsed",
)

DIETARY_CSV = """Food,Category,3-Day Qty (g),Per Day (g)
Cheddar cheese,Dairy,500,167
Rolled oats,Dry Goods,2500,833
Wholewheat pasta (uncooked),Dry Goods,2112,704
Walnuts,Dry Goods,60,20
Salmon fillet (raw),Meat & Fish,1481,494
Tofu (firm),Meat Alternatives,176,59
Spinach (raw),Produce,776,259
Broccoli (raw),Produce,295,98
Red lentils (dried),Tins & Dry Goods,767,256
"""


@st.cache_data
def load_diet_data() -> pd.DataFrame:
    df = pd.read_csv(StringIO(DIETARY_CSV))
    df["Food_clean"] = df["Food"].str.strip()
    df["Category_clean"] = df["Category"].str.strip()
    return df


def answer_question(question: str, df: pd.DataFrame) -> str:
    q = question.lower().strip()

    if any(
        k in q
        for k in ["total", "how much altogether", "overall", "summary", "overview"]
    ):
        total_3d = int(df["3-Day Qty (g)"].sum())
        total_1d = int(df["Per Day (g)"].sum())
        cat_summary = (
            df.groupby("Category_clean")["3-Day Qty (g)"]
            .sum()
            .sort_values(ascending=False)
        )
        lines = [
            f"**Total across {len(df)} items:** {total_3d:,} g (3-day) | {total_1d:,} g/day sum.",
            "**By category (3-day):**",
        ]
        for cat, grams in cat_summary.items():
            lines.append(f"- {cat}: {grams:,} g")
        return "\n".join(lines)

    for cat in df["Category_clean"].unique():
        if cat.lower() in q:
            sub = df[df["Category_clean"] == cat]
            subtotal = int(sub["3-Day Qty (g)"].sum())
            items = [
                f"- {r['Food_clean']}: {int(r['3-Day Qty (g)']):,} g (3-day) / {int(r['Per Day (g)']):,} g/day"
                for _, r in sub.iterrows()
            ]
            return f"**{cat}** ({subtotal:,} g over 3 days):\n" + "\n".join(items)

    if "most" in q or "highest" in q or "largest" in q:
        col = "Per Day (g)" if "day" in q else "3-Day Qty (g)"
        row = df.loc[df[col].idxmax()]
        return f"**Highest ({col}):** {row['Food_clean']} — {int(row[col]):,} g."

    if "least" in q or "lowest" in q or "smallest" in q:
        col = "Per Day (g)" if "day" in q else "3-Day Qty (g)"
        row = df.loc[df[col].idxmin()]
        return f"**Lowest ({col}):** {row['Food_clean']} — {int(row[col]):,} g."

    tokens = [t for t in re.findall(r"[a-z]+", q) if len(t) >= 3]
    matches = df[
        df["Food_clean"]
        .str.lower()
        .apply(lambda name: any(tok in name for tok in tokens))
    ]
    if not matches.empty:
        return "\n".join(
            f"**{r['Food_clean']}** ({r['Category_clean']}): "
            f"{int(r['3-Day Qty (g)']):,} g over 3 days, {int(r['Per Day (g)']):,} g/day."
            for _, r in matches.iterrows()
        )

    food_list = ", ".join(df["Food_clean"].tolist())
    return (
        "I couldn't match a specific food or category in that question. Try asking:\n"
        "- *What is the total 3-day quantity?*\n"
        "- *How much Dry Goods do I have?*\n"
        "- *How much salmon per day?*\n"
        "- *Which food is lowest?*\n\n"
        f"**Tracked foods:** {food_list}"
    )


def main() -> None:
    st.title("🥗 Dietary Q&A Bot")
    st.caption("Mobile-ready lookup over your embedded 3-day dietary plan")

    df = load_diet_data()

    with st.expander("View dietary table", expanded=False):
        st.dataframe(
            df[["Food", "Category", "3-Day Qty (g)", "Per Day (g)"]],
            use_container_width=True,
            hide_index=True,
        )

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Ask me about totals, daily targets, categories "
                    "(e.g., *Produce*, *Dry Goods*), or a specific food."
                ),
            }
        ]

    st.markdown("**Quick questions**")
    c1, c2, c3 = st.columns(3)
    starter_prompt = None
    if c1.button("Totals", use_container_width=True):
        starter_prompt = "What is the total summary?"
    if c2.button("Produce", use_container_width=True):
        starter_prompt = "Show Produce items"
    if c3.button("Lowest item", use_container_width=True):
        starter_prompt = "What is the lowest item?"

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask about your diet plan...") or starter_prompt
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        reply = answer_question(prompt, df)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)


if __name__ == "__main__":
    main()

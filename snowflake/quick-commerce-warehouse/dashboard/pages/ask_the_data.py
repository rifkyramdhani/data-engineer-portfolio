"""Chat with the store_operations semantic view through Cortex Analyst. Runs only in Snowflake."""
import json

import streamlit as st

SEMANTIC_VIEW = "QUICK_COMMERCE.ANALYTICS_MARTS.STORE_OPERATIONS"
EXAMPLES = ["Toko mana yang paling sering terlambat?", "Berapa omzet per kota?",
            "Which payment method brings the most revenue?"]

st.set_page_config(page_title="Ask the data")
st.title("Ask the data")
st.caption("Answers use the metric definitions in the semantic view. Ask in Indonesian or English.")

try:
    import _snowflake
    from snowflake.snowpark.context import get_active_session
    session = get_active_session()
except ImportError:
    st.info("This page needs Cortex Analyst, so it only works in Snowflake.")
    st.stop()


def ask(history):
    response = _snowflake.send_snow_api_request(
        "POST", "/api/v2/cortex/analyst/message", {}, {},
        {"messages": history, "semantic_view": SEMANTIC_VIEW}, None, 60000)
    body = json.loads(response["content"])
    if response["status"] >= 400:
        raise RuntimeError(body.get("message", "Cortex Analyst did not answer"))
    return body["message"]["content"]


@st.cache_data(ttl=600, show_spinner=False)
def run(sql):
    return session.sql(sql.rstrip().rstrip(";")).to_pandas()


def show(message):
    with st.chat_message("user" if message["role"] == "user" else "assistant"):
        for block in message["content"]:
            if block["type"] == "text":
                st.markdown(block["text"])
            elif block["type"] == "suggestions":
                st.markdown("\n".join(f"- {s}" for s in block["suggestions"]))
            elif block["type"] == "sql":
                st.dataframe(run(block["statement"]), hide_index=True, use_container_width=True)
                with st.expander("SQL"):
                    st.code(block["statement"], language="sql")


history = st.session_state.setdefault("history", [])
question = st.chat_input("Ask about revenue, orders or late deliveries")
if not history:
    for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES):
        if column.button(example, use_container_width=True):
            question = example

for message in history:
    show(message)

if question:
    asked = {"role": "user", "content": [{"type": "text", "text": question}]}
    show(asked)
    try:
        with st.spinner("Working on it"):
            answer = {"role": "analyst", "content": ask(history + [asked])}
        show(answer)
        history += [asked, answer]
    except Exception as error:
        st.error(f"The question could not be answered: {error}")

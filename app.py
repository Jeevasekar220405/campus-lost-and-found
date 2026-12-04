import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client

st.set_page_config(page_title="Campus Lost & Found", page_icon="🔎", layout="wide")

@st.cache_resource
def get_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

sb = get_client()

CATEGORIES = ["Electronics", "ID Card", "Books", "Clothing", "Accessories", "Keys", "Other"]
STATUSES = ["Lost", "Found", "Claimed", "Returned"]

def load_items():
    data = sb.table("items").select("*").order("created_at", desc=True).execute().data
    return pd.DataFrame(data)

st.title("🔎 Campus Lost & Found")
tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "➕ Report Item", "🔍 Browse & Update"])

with tab1:
    df = load_items()
    if df.empty:
        st.info("No items yet. Add one in the 'Report Item' tab.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Items", len(df))
        c2.metric("Lost", int((df["status"] == "Lost").sum()))
        c3.metric("Found", int((df["status"] == "Found").sum()))
        c4.metric("Returned", int((df["status"] == "Returned").sum()))

        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(df, names="status", title="Items by Status")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            cat = df["category"].value_counts().reset_index()
            cat.columns = ["category", "count"]
            fig2 = px.bar(cat, x="category", y="count", title="Items by Category")
            st.plotly_chart(fig2, use_container_width=True)

        loc = df["location"].value_counts().reset_index()
        loc.columns = ["location", "count"]
        fig3 = px.bar(loc, x="location", y="count", title="Items by Location")
        st.plotly_chart(fig3, use_container_width=True)

with tab2:
    st.subheader("Report a Lost / Found Item")
    with st.form("add_item", clear_on_submit=True):
        name = st.text_input("Item name *")
        category = st.selectbox("Category", CATEGORIES)
        status = st.radio("Status", ["Lost", "Found"], horizontal=True)
        location = st.text_input("Location (e.g. Hostel Block A, Library)")
        description = st.text_area("Description")
        contact = st.text_input("Contact (phone / email)")
        submitted = st.form_submit_button("Submit")
    if submitted:
        if not name.strip():
            st.error("Item name is required.")
        else:
            sb.table("items").insert({
                "item_name": name.strip(),
                "category": category,
                "status": status,
                "location": location.strip(),
                "description": description.strip(),
                "contact": contact.strip(),
            }).execute()
            st.success("Item saved!")

with tab3:
    df = load_items()
    if df.empty:
        st.info("No items to show.")
    else:
        f1, f2 = st.columns(2)
        status_filter = f1.multiselect("Filter by status", STATUSES, default=STATUSES)
        search = f2.text_input("Search item name")
        view = df[df["status"].isin(status_filter)]
        if search:
            view = view[view["item_name"].str.contains(search, case=False, na=False)]
        st.dataframe(
            view[["id", "item_name", "category", "status", "location", "contact", "created_at"]],
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Update Status")
        options = {f'{r.id} - {r.item_name}': r.id for r in df.itertuples()}
        pick = st.selectbox("Select item", list(options.keys()))
        new_status = st.selectbox("New status", STATUSES)
        if st.button("Update"):
            sb.table("items").update({"status": new_status}).eq("id", options[pick]).execute()
            st.success("Status updated! Refresh the page to see it.")

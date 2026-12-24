import streamlit as st
import pandas as pd
import json
from pathlib import Path
from datetime import date
from openai import OpenAI

cfg = json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8-sig"))
kind = cfg.get("kind", "")
names = {"accountant": "AI Accountant", "realestate": "AI Real Estate Agent", "clinic": "AI Clinic Assistant"}
st.set_page_config(page_title=names.get(kind, cfg["name"]), page_icon="💼", layout="wide")
st.title("💼 " + names.get(kind, cfg["name"]))
st.caption(cfg.get("tagline", "AI-powered business workspace"))

if "records" not in st.session_state:
    st.session_state.records = []

# AI provider configuration
st.sidebar.header("AI Provider Settings")
providers = {
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash-lite"),
    "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "DeepSeek": ("https://api.deepseek.com", "deepseek-chat"),
    "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "Custom OpenAI-compatible": ("", "")
}
provider = st.sidebar.selectbox("Provider", list(providers))
default_url, default_model = providers[provider]
base_url = st.sidebar.text_input("API base URL", value=default_url)
model = st.sidebar.text_input("Model name", value=default_model)
api_key = st.sidebar.text_input("Your API key", type="password")
st.sidebar.caption("Your key is used for this session. Never commit it to GitHub.")

def ask_ai(prompt, system=None):
    if not api_key:
        return "Please enter your own API key in the sidebar."
    try:
        client = OpenAI(api_key=api_key, base_url=base_url or None, timeout=60)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system or cfg.get("prompt", "You are a helpful business assistant.")},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5
        )
        return response.choices[0].message.content or "No response received."
    except Exception as e:
        return f"AI request failed: {e}"

def money(value):
    return f"₹{float(value or 0):,.2f}"

# ---------------- ACCOUNTANT ----------------
if kind == "accountant":
    tabs = st.tabs(["Dashboard", "Transactions", "Invoices & Reports", "AI Accountant", "Records"])

    with tabs[0]:
        st.subheader("Business Financial Dashboard")
        income = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Income")
        expenses = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Expense")
        a, b, c, d = st.columns(4)
        a.metric("Total income", money(income))
        b.metric("Total expenses", money(expenses))
        c.metric("Net balance", money(income - expenses))
        d.metric("Transactions", len(st.session_state.records))
        if st.session_state.records:
            df = pd.DataFrame(st.session_state.records)
            st.subheader("Transaction overview")
            st.dataframe(df, use_container_width=True)
            if "Category" in df.columns and "Amount" in df.columns:
                st.bar_chart(df.groupby("Category")["Amount"].sum())
        else:
            st.info("Add your first transaction in the Transactions tab.")
        st.caption("MVP: records are held in the current app session. Download backups regularly.")

    with tabs[1]:
        st.subheader("Add Income or Expense")
        with st.form("account_transaction", clear_on_submit=True):
            typ = st.selectbox("Transaction type", ["Income", "Expense"])
            description = st.text_input("Description")
            amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0)
            category = st.selectbox("Category", ["Sales", "Services", "Salary", "Rent", "Marketing", "Travel", "Utilities", "Supplies", "Other"])
            tx_date = st.date_input("Transaction date", value=date.today())
            payment = st.selectbox("Payment method", ["Cash", "Bank transfer", "UPI", "Card", "Other"])
            if st.form_submit_button("Save transaction"):
                if description.strip() and amount > 0:
                    st.session_state.records.append({
                        "Type": typ, "Description": description, "Amount": amount,
                        "Category": category, "Date": str(tx_date), "Payment": payment
                    })
                    st.success("Transaction added.")
                else:
                    st.warning("Enter a description and an amount greater than zero.")

    with tabs[2]:
        st.subheader("Invoice Draft & Financial Reports")
        st.caption("Create drafts and summaries; verify tax and compliance details with a qualified professional.")
        with st.form("invoice_form"):
            customer = st.text_input("Customer / Business name")
            invoice_desc = st.text_input("Product or service description")
            qty = st.number_input("Quantity", min_value=1, value=1)
            rate = st.number_input("Rate per item (₹)", min_value=0.0)
            tax = st.number_input("Tax rate (%)", min_value=0.0, max_value=100.0)
            if st.form_submit_button("Generate invoice draft"):
                subtotal = qty * rate
                total = subtotal + subtotal * tax / 100
                st.markdown(f"### Invoice draft")
                st.write(f"**Customer:** {customer}")
                st.write(f"**Description:** {invoice_desc}")
                st.write(f"Subtotal: {money(subtotal)}")
                st.write(f"Tax: {tax}%")
                st.subheader(f"Total: {money(total)}")
                st.info("Draft only. Confirm applicable tax rules and invoice requirements before issuing.")
        if st.button("Generate financial summary"):
            inc = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Income")
            exp = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Expense")
            with st.spinner("Preparing report..."):
                st.markdown(ask_ai(f"Prepare a clear small-business financial summary using these figures: income {inc}, expenses {exp}, net {inc-exp}. Explain limitations and do not invent transactions."))

    with tabs[3]:
        st.subheader("AI Accountant")
        task = st.selectbox("Choose assistance", ["Explain accounting concept", "Budget planning", "Expense analysis", "Cash flow suggestions", "Invoice wording", "Bookkeeping guidance"])
        question = st.text_area("Describe your question or business situation")
        if st.button("Ask AI Accountant", type="primary"):
            if question.strip():
                with st.spinner("Preparing answer..."):
                    st.markdown(ask_ai(f"Task: {task}\nQuestion: {question}\nGive practical, clearly explained guidance. Do not invent financial facts."))
            else:
                st.warning("Enter your question.")
        st.warning("AI output is informational, not professional accounting, tax, audit or investment advice.")

    with tabs[4]:
        st.subheader("Transaction Records")
        if st.session_state.records:
            df = pd.DataFrame(st.session_state.records)
            st.dataframe(df, use_container_width=True)
            st.download_button("Download CSV backup", df.to_csv(index=False).encode("utf-8-sig"), "accounting_records.csv", "text/csv")
            if st.button("Clear all session records"):
                st.session_state.records = []
                st.rerun()
        else:
            st.info("No transactions yet.")

# ---------------- REAL ESTATE ----------------
elif kind == "realestate":
    tabs = st.tabs(["Dashboard", "Properties", "Leads", "Listing Studio", "AI Agent", "Records"])

    with tabs[0]:
        st.subheader("Real Estate Business Dashboard")
        properties = [r for r in st.session_state.records if r.get("Record type") == "Property"]
        leads = [r for r in st.session_state.records if r.get("Record type") == "Lead"]
        available = [r for r in properties if r.get("Status") == "Available"]
        a, b, c, d = st.columns(4)
        a.metric("Properties", len(properties))
        b.metric("Available", len(available))
        c.metric("Leads", len(leads))
        d.metric("Total listed value", money(sum(float(r.get("Price", 0) or 0) for r in properties)))
        if properties:
            st.subheader("Property inventory")
            st.dataframe(pd.DataFrame(properties), use_container_width=True)
        if leads:
            st.subheader("Recent leads")
            st.dataframe(pd.DataFrame(leads), use_container_width=True)
        st.caption("Listing prices and property details are user-entered, not independently verified.")

    with tabs[1]:
        st.subheader("Property Inventory")
        with st.form("property_form", clear_on_submit=True):
            ptype = st.selectbox("Property type", ["Apartment", "House", "Villa", "Plot", "Commercial", "Office", "Shop", "Other"])
            location = st.text_input("Location")
            price = st.number_input("Asking price (₹)", min_value=0.0, step=100000.0)
            bedrooms = st.number_input("Bedrooms", min_value=0, max_value=50, value=2)
            bathrooms = st.number_input("Bathrooms", min_value=0, max_value=50, value=1)
            area = st.number_input("Area (sq ft)", min_value=0.0)
            features = st.text_area("Property features")
            status = st.selectbox("Listing status", ["Available", "Under negotiation", "Sold", "Rented"])
            if st.form_submit_button("Add property"):
                if location.strip() and price > 0:
                    st.session_state.records.append({
                        "Record type": "Property", "Property type": ptype, "Location": location,
                        "Price": price, "Bedrooms": bedrooms, "Bathrooms": bathrooms,
                        "Area sq ft": area, "Features": features, "Status": status
                    })
                    st.success("Property added.")
                else:
                    st.warning("Location and a price greater than zero are required.")
        st.divider()
        for i, r in enumerate(st.session_state.records):
            if r.get("Record type") == "Property":
                with st.expander(f"{r.get('Property type')} — {r.get('Location')} — {money(r.get('Price'))}"):
                    st.write(r)

    with tabs[2]:
        st.subheader("Client Lead Manager")
        with st.form("lead_form", clear_on_submit=True):
            lead_name = st.text_input("Client name")
            lead_contact = st.text_input("Contact details (optional)")
            requirement = st.text_area("Property requirement")
            budget = st.number_input("Budget (₹)", min_value=0.0, step=100000.0)
            lead_status = st.selectbox("Lead status", ["New", "Contacted", "Viewing planned", "Negotiation", "Closed", "Not interested"])
            if st.form_submit_button("Save lead"):
                if lead_name.strip():
                    st.session_state.records.append({
                        "Record type": "Lead", "Client": lead_name, "Contact": lead_contact,
                        "Requirement": requirement, "Budget": budget, "Lead status": lead_status
                    })
                    st.success("Lead saved.")
                else:
                    st.warning("Enter a client name.")
        st.caption("Only collect contact details with appropriate consent.")

    with tabs[3]:
        st.subheader("AI Property Listing Studio")
        listing_type = st.text_input("Property type", key="listing_type")
        listing_location = st.text_input("Property location", key="listing_location")
        listing_price = st.text_input("Price (as provided)")
        listing_features = st.text_area("Verified property features and details")
        audience = st.selectbox("Target audience", ["Families", "Students", "Professionals", "Investors", "Businesses", "General"])
        if st.button("Create Property Listing", type="primary"):
            if listing_type.strip() and listing_location.strip() and listing_features.strip():
                prompt = f"""
                Create a professional real-estate listing using ONLY these supplied facts:
                Type: {listing_type}; Location: {listing_location}; Price: {listing_price};
                Features: {listing_features}; Audience: {audience}.
                Generate headline, description, key features, short social media post and buyer FAQs.
                Do not invent amenities, legal approvals, measurements, distances, ownership or returns.
                Mark missing details as needing confirmation.
                """
                with st.spinner("Creating listing..."):
                    st.markdown(ask_ai(prompt))
            else:
                st.warning("Enter property type, location and verified features.")

    with tabs[4]:
        st.subheader("AI Real Estate Agent")
        task = st.selectbox("AI tool", ["Buyer requirement analysis", "Property comparison", "Client follow-up message", "Viewing checklist", "Rental listing", "Seller preparation checklist", "Property FAQ"])
        details = st.text_area("Enter property or client details")
        if st.button("Generate with AI"):
            if details.strip():
                with st.spinner("Working..."):
                    st.markdown(ask_ai(f"Task: {task}\nDetails: {details}\nNever fabricate property facts, legal status, market prices or investment returns."))
            else:
                st.warning("Enter some details.")

    with tabs[5]:
        st.subheader("All Records")
        if st.session_state.records:
            df = pd.DataFrame(st.session_state.records)
            st.dataframe(df, use_container_width=True)
            st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8-sig"), "real_estate_records.csv", "text/csv")
            if st.button("Clear all records"):
                st.session_state.records = []
                st.rerun()
        else:
            st.info("No properties or leads saved yet.")

# ---------------- CLINIC ----------------
elif kind == "clinic":
    tabs = st.tabs(["Dashboard", "Appointments", "Clinic Services", "AI Admin Assistant", "Records"])

    with tabs[0]:
        st.subheader("Clinic Administration Dashboard")
        appointments = [r for r in st.session_state.records if r.get("Record type") == "Appointment"]
        today_items = [r for r in appointments if r.get("Date") == str(date.today())]
        pending = [r for r in appointments if r.get("Status") == "Scheduled"]
        a, b, c = st.columns(3)
        a.metric("Total appointments", len(appointments))
        b.metric("Today's appointments", len(today_items))
        c.metric("Scheduled", len(pending))
        if appointments:
            st.dataframe(pd.DataFrame(appointments), use_container_width=True)
        else:
            st.info("No appointments added yet.")
        st.caption("Use this MVP for basic administration only. Avoid entering diagnoses, medical histories or other sensitive clinical details.")

    with tabs[1]:
        st.subheader("Appointment Manager")
        with st.form("appointment_form", clear_on_submit=True):
            patient_name = st.text_input("Patient / Contact name")
            appointment_date = st.date_input("Appointment date", value=date.today())
            appointment_time = st.time_input("Appointment time")
            service = st.selectbox("Service", ["General consultation", "Dental", "Eye care", "Follow-up", "Vaccination", "Lab visit", "Other"])
            contact = st.text_input("Contact detail (optional)")
            status = st.selectbox("Appointment status", ["Scheduled", "Confirmed", "Completed", "Cancelled"])
            if st.form_submit_button("Save appointment"):
                if patient_name.strip():
                    st.session_state.records.append({
                        "Record type": "Appointment", "Name": patient_name,
                        "Date": str(appointment_date), "Time": str(appointment_time),
                        "Service": service, "Contact": contact, "Status": status
                    })
                    st.success("Appointment saved.")
                else:
                    st.warning("Enter a patient or contact name.")
        st.divider()
        st.subheader("Update appointment status")
        appointment_indices = [i for i, r in enumerate(st.session_state.records) if r.get("Record type") == "Appointment"]
        if appointment_indices:
            labels = {i: f"{st.session_state.records[i].get('Name')} — {st.session_state.records[i].get('Date')} — {st.session_state.records[i].get('Time')}" for i in appointment_indices}
            selected = st.selectbox("Choose appointment", appointment_indices, format_func=lambda x: labels[x])
            new_status = st.selectbox("New status", ["Scheduled", "Confirmed", "Completed", "Cancelled"], key="new_appt_status")
            if st.button("Update status"):
                st.session_state.records[selected]["Status"] = new_status
                st.success("Appointment status updated.")
                st.rerun()

    with tabs[2]:
        st.subheader("Clinic Services & FAQs")
        if "services" not in st.session_state:
            st.session_state.services = []
        with st.form("service_form", clear_on_submit=True):
            service_name = st.text_input("Service name")
            service_desc = st.text_area("Public service description")
            duration = st.text_input("Duration (optional)")
            if st.form_submit_button("Add service"):
                if service_name.strip():
                    st.session_state.services.append({"Service": service_name, "Description": service_desc, "Duration": duration})
                    st.success("Service added.")
                else:
                    st.warning("Enter a service name.")
        if st.session_state.services:
            st.dataframe(pd.DataFrame(st.session_state.services), use_container_width=True)
            st.download_button("Download services CSV", pd.DataFrame(st.session_state.services).to_csv(index=False).encode("utf-8-sig"), "clinic_services.csv", "text/csv")
        faq = st.text_area("Ask AI to draft a general clinic FAQ")
        if st.button("Generate FAQ"):
            if faq.strip():
                with st.spinner("Drafting FAQ..."):
                    st.markdown(ask_ai("Draft a general administrative clinic FAQ. Do not provide diagnosis, treatment, prescriptions or medical claims. Request that patients contact the clinic for individual advice.\n" + faq))
            else:
                st.warning("Enter a topic for the FAQ.")

    with tabs[3]:
        st.subheader("AI Clinic Admin Assistant")
        admin_task = st.selectbox("Choose task", ["Appointment reminder message", "Appointment confirmation", "Rescheduling message", "General clinic FAQ", "Reception desk response", "Clinic announcement"])
        details = st.text_area("Enter non-sensitive administrative details")
        if st.button("Generate Admin Content", type="primary"):
            if details.strip():
                with st.spinner("Preparing draft..."):
                    st.markdown(ask_ai(f"Create a professional clinic administration draft. Task: {admin_task}. Details: {details}. Do not diagnose, prescribe, interpret symptoms or expose private information."))
            else:
                st.warning("Enter details.")
        st.warning("This assistant is not a medical professional. It must not be used for diagnosis, prescriptions or emergencies.")

    with tabs[4]:
        st.subheader("Appointment Records")
        if st.session_state.records:
            df = pd.DataFrame(st.session_state.records)
            st.dataframe(df, use_container_width=True)
            st.download_button("Download CSV backup", df.to_csv(index=False).encode("utf-8-sig"), "clinic_records.csv", "text/csv")
            if st.button("Clear all session records"):
                st.session_state.records = []
                st.rerun()
        else:
            st.info("No records saved yet.")

else:
    st.error("Unknown project configuration. Check project.json.")

st.divider()
st.caption("Business MVP. Data is held in the current Streamlit session and may reset. Export backups. AI output should be reviewed before business use.")

"""
Contract Management POC - Streamlit Dashboard

Interactive dashboard for SOW management and status tracking.
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime, date
import json

# Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="Contract Management POC",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .status-draft { background-color: #e0e0e0; padding: 5px 10px; border-radius: 5px; }
    .status-started { background-color: #fff3cd; padding: 5px 10px; border-radius: 5px; }
    .status-reviewed { background-color: #cfe2ff; padding: 5px 10px; border-radius: 5px; }
    .status-approved { background-color: #d1e7dd; padding: 5px 10px; border-radius: 5px; }
    .status-completed { background-color: #198754; color: white; padding: 5px 10px; border-radius: 5px; }
    .status-expired { background-color: #dc3545; color: white; padding: 5px 10px; border-radius: 5px; }
    .metric-card { 
        background-color: #f8f9fa; 
        padding: 20px; 
        border-radius: 10px; 
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .expiring-warning { background-color: #fff3cd; padding: 10px; border-radius: 5px; margin: 5px 0; }
</style>
""", unsafe_allow_html=True)


def api_request(endpoint: str, method: str = "GET", data: dict = None):
    """Make API request with error handling"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=5)
        elif method == "PUT":
            response = requests.put(url, json=data, timeout=5)
        elif method == "DELETE":
            response = requests.delete(url, timeout=5)
        
        if response.status_code < 400:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to API. Make sure the server is running on http://localhost:8000")
        return None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None


def render_sidebar():
    """Render sidebar navigation"""
    with st.sidebar:
        st.title("📄 Contract Management")
        st.markdown("---")
        
        page = st.radio(
            "Navigation",
            ["🏠 Dashboard", "📋 SOW List", "👥 Clients", "🔄 Compare SOWs", "📤 Import SOW"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("### Quick Stats")
        
        # Try to get stats
        stats = api_request("/sows/stats")
        if stats:
            st.metric("Total SOWs", stats.get("total_sows", 0))
        
        expiring = api_request("/sows/expiring?days=30")
        if expiring:
            st.metric("Expiring (30 days)", len(expiring))
        
        st.markdown("---")
        st.caption("Contract Management POC v1.0")
        
        return page


def render_dashboard():
    """Render main dashboard"""
    st.title("🏠 Dashboard")
    st.markdown("Overview of contract management status")
    
    # Get dashboard data
    dashboard_data = api_request("/status/dashboard")
    
    if not dashboard_data:
        st.warning("Unable to load dashboard data. Is the API running?")
        return
    
    # Top metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📊 Total SOWs", dashboard_data.get("total_sows", 0))
    
    with col2:
        st.metric("⚠️ Expiring (30 days)", dashboard_data.get("expiring_within_30_days", 0))
    
    with col3:
        st.metric("🔴 Expiring (7 days)", dashboard_data.get("expiring_within_7_days", 0))
    
    with col4:
        # Calculate in-progress count
        breakdown = dashboard_data.get("status_breakdown", [])
        in_progress = sum(
            s["count"] for s in breakdown 
            if s["status"] not in ["Completed", "Expired", "Cancelled", "Draft"]
        )
        st.metric("🔄 In Progress", in_progress)
    
    st.markdown("---")
    
    # Status breakdown
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📈 Status Distribution")
        breakdown = dashboard_data.get("status_breakdown", [])
        if breakdown:
            df = pd.DataFrame(breakdown)
            st.bar_chart(df.set_index("status")["count"])
    
    with col2:
        st.subheader("📊 By Status")
        for item in breakdown:
            st.write(f"**{item['status']}**: {item['count']} ({item['percentage']}%)")
    
    st.markdown("---")
    
    # Expiring SOWs Alert
    expiring = dashboard_data.get("expiring_sows", [])
    if expiring:
        st.subheader("⚠️ SOWs Expiring Soon")
        for sow in expiring:
            days = sow.get("days_until_expiry", 0)
            color = "🔴" if days <= 7 else "🟡" if days <= 14 else "🟢"
            st.markdown(
                f"{color} **{sow['sow_number']}** - {sow['client_name']} - "
                f"Expires: {sow['end_date']} ({days} days)"
            )
    
    # Recent SOWs
    st.markdown("---")
    st.subheader("📝 Recent Activity")
    recent = dashboard_data.get("recent_sows", [])
    if recent:
        df = pd.DataFrame(recent)
        st.dataframe(df, use_container_width=True)


def render_sow_list():
    """Render SOW list view"""
    st.title("📋 Statement of Work List")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "Draft", "Started", "Reviewed", "Approved", 
             "Sent for Signature", "Signed by Client", "Signed by BairesDev",
             "Completed", "Expired", "Cancelled"]
        )
    
    with col2:
        client_filter = st.text_input("Filter by Client")
    
    with col3:
        st.write("")  # Spacer
        refresh = st.button("🔄 Refresh")
    
    # Build query
    endpoint = "/sows/"
    params = []
    if status_filter != "All":
        params.append(f"status={status_filter}")
    if client_filter:
        params.append(f"client_name={client_filter}")
    if params:
        endpoint += "?" + "&".join(params)
    
    # Get SOWs
    sows = api_request(endpoint)
    
    if not sows:
        st.info("No SOWs found.")
        return
    
    st.markdown(f"**Showing {len(sows)} SOWs**")
    
    # Display as table
    df = pd.DataFrame([
        {
            "ID": s["id"],
            "SOW #": s["sow_number"],
            "Client": s["client_name"],
            "Status": s["status"],
            "Effective Date": s["effective_date"],
            "End Date": s.get("end_date", "N/A"),
            "Days Until Expiry": s.get("days_until_expiry", "N/A")
        }
        for s in sows
    ])
    
    st.dataframe(df, use_container_width=True)
    
    # Detail view
    st.markdown("---")
    st.subheader("📄 SOW Details")
    
    sow_ids = [f"{s['sow_number']} - {s['client_name']}" for s in sows]
    selected = st.selectbox("Select SOW to view details", [""] + sow_ids)
    
    if selected:
        idx = sow_ids.index(selected)
        sow = sows[idx]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"**SOW Number:** {sow['sow_number']}")
            st.markdown(f"**Client:** {sow['client_name']}")
            st.markdown(f"**Provider:** {sow['provider_name']}")
            st.markdown(f"**Status:** {sow['status']}")
        
        with col2:
            st.markdown(f"**Effective Date:** {sow['effective_date']}")
            st.markdown(f"**End Date:** {sow.get('end_date', 'N/A')}")
            st.markdown(f"**Engagement:** {sow['minimum_engagement_months']} months")
        
        # Profiles
        st.markdown("**Rate Card:**")
        profiles = sow.get("profiles", [])
        if profiles:
            for p in profiles:
                st.write(f"  • {p['title']}: ${p['hourly_rate']}/hr")
        
        # Scope
        st.markdown("**Scope:**")
        scope = sow.get("scope", [])
        if scope:
            for item in scope:
                st.write(f"  • {item}")
        
        # Status update
        st.markdown("---")
        st.subheader("🔄 Update Status")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            new_status = st.selectbox(
                "New Status",
                ["Draft", "Started", "Reviewed", "Approved", 
                 "Sent for Signature", "Signed by Client", "Signed by BairesDev",
                 "Completed"]
            )
        with col2:
            changed_by = st.text_input("Changed By")
        with col3:
            notes = st.text_input("Notes")
        
        if st.button("Update Status"):
            result = api_request(
                f"/status/sow/{sow['id']}/transition?to_status={new_status}&changed_by={changed_by}&notes={notes}",
                method="POST"
            )
            if result:
                st.success(f"Status updated to {new_status}")
                st.rerun()


def render_clients():
    """Render clients view"""
    st.title("👥 Clients")
    
    # Get clients
    clients = api_request("/clients/")
    
    if not clients:
        st.info("No clients found.")
    else:
        df = pd.DataFrame([
            {
                "ID": c["id"],
                "Name": c["name"],
                "Contact": c.get("contact_name", "N/A"),
                "Email": c.get("contact_email", "N/A"),
                "Active SOWs": c.get("active_sow_count", 0),
                "Total SOWs": c.get("total_sow_count", 0)
            }
            for c in clients
        ])
        st.dataframe(df, use_container_width=True)
    
    # Add new client
    st.markdown("---")
    st.subheader("➕ Add New Client")
    
    with st.form("new_client"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Client Name*")
            contact_name = st.text_input("Contact Name")
        with col2:
            contact_email = st.text_input("Contact Email")
            industry = st.text_input("Industry")
        
        notes = st.text_area("Notes")
        
        if st.form_submit_button("Add Client"):
            if name:
                result = api_request("/clients/", method="POST", data={
                    "name": name,
                    "contact_name": contact_name,
                    "contact_email": contact_email,
                    "industry": industry,
                    "notes": notes
                })
                if result:
                    st.success(f"Client '{name}' added successfully!")
                    st.rerun()
            else:
                st.error("Client name is required")


def render_compare():
    """Render SOW comparison view"""
    st.title("🔄 Compare SOW Versions")
    st.markdown("Compare two SOW versions to identify changes")
    
    # Get all SOWs for selection
    sows = api_request("/sows/")
    
    if not sows or len(sows) < 2:
        st.warning("Need at least 2 SOWs to compare.")
        return
    
    sow_options = {f"{s['sow_number']} - {s['client_name']}": s['id'] for s in sows}
    
    col1, col2 = st.columns(2)
    
    with col1:
        sow_a = st.selectbox("Older Version (A)", list(sow_options.keys()))
    
    with col2:
        sow_b = st.selectbox("Newer Version (B)", list(sow_options.keys()))
    
    if st.button("Compare"):
        if sow_a == sow_b:
            st.error("Please select different SOWs to compare")
            return
        
        sow_a_id = sow_options[sow_a]
        sow_b_id = sow_options[sow_b]
        
        result = api_request(f"/sows/compare?sow_a_id={sow_a_id}&sow_b_id={sow_b_id}", method="POST")
        
        if result:
            st.markdown("---")
            st.subheader("📊 Comparison Results")
            
            # Material changes warning
            if result.get("has_material_changes"):
                st.error("⚠️ MATERIAL CHANGES DETECTED - Review Required!")
            else:
                st.success("✅ No material changes detected")
            
            # Summary
            st.markdown("### Summary")
            st.text(result.get("summary", "No summary available"))
            
            # Detailed changes
            changes = result.get("changes", [])
            if changes:
                st.markdown("### Detailed Changes")
                
                material = [c for c in changes if c["is_material"]]
                expected = [c for c in changes if not c["is_material"]]
                
                if material:
                    st.markdown("**🔴 Material Changes:**")
                    for c in material:
                        st.write(f"  • **{c['field']}**: `{c['old_value']}` → `{c['new_value']}`")
                
                if expected:
                    st.markdown("**🟢 Expected Changes:**")
                    for c in expected:
                        st.write(f"  • **{c['field']}**: `{c['old_value']}` → `{c['new_value']}`")


def render_import():
    """Render SOW import view"""
    st.title("📤 Import SOW Document")
    st.markdown("Upload and parse a SOW markdown document")
    
    uploaded_file = st.file_uploader(
        "Choose a markdown file",
        type=["md", "markdown", "txt"],
        help="Upload a Statement of Work document in markdown format"
    )
    
    if uploaded_file:
        content = uploaded_file.read().decode("utf-8")
        
        st.markdown("### 📄 Document Preview")
        with st.expander("Show raw content"):
            st.code(content[:2000] + "..." if len(content) > 2000 else content)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔍 Parse Only"):
                # Parse without saving
                files = {"file": (uploaded_file.name, content.encode(), "text/markdown")}
                try:
                    response = requests.post(f"{API_BASE_URL}/sows/parse", files=files)
                    if response.status_code == 200:
                        result = response.json()
                        st.success("Document parsed successfully!")
                        
                        parsed = result.get("parsed_sow", {})
                        validation = result.get("validation", {})
                        
                        st.markdown("**Extracted Data:**")
                        st.json(parsed)
                        
                        st.markdown("**Validation:**")
                        if validation.get("valid"):
                            st.success("✅ Document is valid")
                        else:
                            st.error("❌ Validation errors:")
                            for err in validation.get("errors", []):
                                st.write(f"  • {err}")
                        
                        if validation.get("warnings"):
                            st.warning("Warnings:")
                            for warn in validation.get("warnings", []):
                                st.write(f"  • {warn}")
                    else:
                        st.error(f"Parse error: {response.text}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        
        with col2:
            if st.button("📥 Import & Save"):
                # Import and save
                files = {"file": (uploaded_file.name, content.encode(), "text/markdown")}
                try:
                    response = requests.post(f"{API_BASE_URL}/sows/import", files=files)
                    if response.status_code == 200:
                        result = response.json()
                        st.success("Document imported successfully!")
                        st.json(result.get("sow", {}))
                    else:
                        st.error(f"Import error: {response.text}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")


def main():
    """Main application entry point"""
    page = render_sidebar()
    
    if page == "🏠 Dashboard":
        render_dashboard()
    elif page == "📋 SOW List":
        render_sow_list()
    elif page == "👥 Clients":
        render_clients()
    elif page == "🔄 Compare SOWs":
        render_compare()
    elif page == "📤 Import SOW":
        render_import()


if __name__ == "__main__":
    main()

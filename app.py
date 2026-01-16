import streamlit as st
import requests
import json
from typing import Optional, List, Dict, Any
import pandas as pd
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration
API_HOST = os.getenv("API_HOST", "localhost")
API_PORT = os.getenv("API_PORT", "8000")
API_BASE_URL = f"http://{API_HOST}:{API_PORT}"

# Page configuration
st.set_page_config(
    page_title="Clinical Summary Generator",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS styling for professional medical interface
st.markdown("""
    <style>
    /* Main header styling */
    .header-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 30px;
        border-radius: 10px;
        color: white;
        margin-bottom: 30px;
    }
    .header-title {
        font-size: 2.5em;
        font-weight: bold;
        margin: 0;
        padding: 0;
    }
    .header-subtitle {
        font-size: 1.1em;
        opacity: 0.9;
        margin-top: 5px;
    }
    
    /* Patient selection section */
    .patient-selector-container {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 8px;
        margin-bottom: 20px;
        border-left: 4px solid #667eea;
    }
    
    /* Summary section */
    .summary-section {
        background-color: #ffffff;
        padding: 20px;
        margin: 15px 0;
        border-radius: 8px;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    /* Citation styling */
    .citation-table-container {
        background-color: #f0f8ff;
        padding: 15px;
        border-radius: 8px;
        margin: 15px 0;
        border-left: 4px solid #0084d4;
    }
    
    .citation-header {
        font-weight: bold;
        color: #667eea;
        font-size: 1.1em;
        margin-bottom: 10px;
    }
    
    /* Button styling */
    .stButton > button {
        width: 100%;
        padding: 12px;
        font-size: 16px;
        font-weight: bold;
        border-radius: 6px;
    }
    
    /* Tabs styling */
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 14px;
        font-weight: 600;
        padding: 10px 15px;
    }
    
    /* Info boxes */
    .info-box {
        background-color: #e8f4f8;
        border-left: 4px solid #0084d4;
        padding: 15px;
        border-radius: 6px;
        margin: 15px 0;
    }
    
    /* Status indicator */
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 5px;
    }
    
    .status-online {
        background-color: #28a745;
    }
    
    .status-offline {
        background-color: #dc3545;
    }
    </style>
""", unsafe_allow_html=True)


def check_api_connection() -> bool:
    """Check if the API is running and accessible."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except Exception as e:
        return False


def get_available_patients() -> List[int]:
    """Fetch list of available patients from API."""
    try:
        response = requests.get(f"{API_BASE_URL}/patients", timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get("patients", [])
    except Exception as e:
        st.error(f"Error fetching patients: {str(e)}")
    return []


def get_patient_summary(patient_id: int) -> Optional[Dict[str, Any]]:

    try:
        response = requests.post(
            f"{API_BASE_URL}/generate_summary",
            json={"patient_id": patient_id},
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
    except requests.exceptions.Timeout:
        st.error("Request timed out. The summary generation took too long.")
    except Exception as e:
        st.error(f"Error generating summary: {str(e)}")
    return None


def get_raw_patient_data(patient_id: int) -> Optional[Dict[str, Any]]:
    """Fetch raw patient data from API."""
    try:
        response = requests.get(f"{API_BASE_URL}/patient/{patient_id}/data", timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Error fetching patient data: {str(e)}")
    return None


def render_summary(summary_data: Dict[str, Any]):
    """Render the clinical summary with citations."""
    
    # Patient info header
    patient_id = summary_data.get("patient_id", "Unknown")
    st.markdown(f"## 📋 Clinical Summary - Patient {patient_id}")
    
    # Main summary text in highlighted box
    st.markdown(
        f'<div class="summary-section">'
        f'<p style="font-size: 16px; line-height: 1.6; color: #333;">{summary_data["summary"]}</p>'
        f'</div>',
        unsafe_allow_html=True
    )
    
    # Citations section
    if summary_data.get("citations"):
        st.markdown("### 📚 Evidence & Citations")
        
        # Create citations dataframe
        citations_list = []
        for i, citation in enumerate(summary_data["citations"], 1):
            citations_list.append({
                "#": i,
                "Evidence": citation.get("text", "")[:80] + "..." if len(citation.get("text", "")) > 80 else citation.get("text", ""),
                "Source": citation.get("source_file", ""),
                "Date": citation.get("date", "-")
            })
        
        if citations_list:
            st.markdown(
                '<div class="citation-table-container">',
                unsafe_allow_html=True
            )
            df = pd.DataFrame(citations_list)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        # Sources summary
        st.markdown("**📄 Data Sources Referenced:**")
        unique_sources = {}
        for citation in summary_data["citations"]:
            source = citation.get("source_file", "Unknown")
            unique_sources[source] = unique_sources.get(source, 0) + 1
        
        col1, col2, col3 = st.columns(3)
        for idx, (source, count) in enumerate(sorted(unique_sources.items())):
            col = [col1, col2, col3][idx % 3]
            with col:
                st.metric(f"📄 {source}", f"{count} citation{'s' if count > 1 else ''}")


def render_raw_data(patient_data: Dict[str, Any]):
    """Render raw patient data in organized tabs."""
    
    st.markdown("## 📊 Detailed Patient Information")
    
    # Patient ID display
    patient_id = patient_data.get("patient_id", "Unknown")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Patient ID", patient_id)
    with col2:
        diagnoses_count = len(patient_data.get("diagnoses", []))
        st.metric("Diagnoses", diagnoses_count)
    with col3:
        medications_count = len(patient_data.get("medications", []))
        st.metric("Medications", medications_count)
    
    st.markdown("---")
    
    # Create tabs for different data types
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🔬 Diagnoses",
        "💊 Medications",
        "📈 Vitals",
        "🩹 Wounds",
        "📋 OASIS",
        "📝 Clinical Notes"
    ])
    
    # Diagnoses tab
    with tab1:
        if patient_data.get("diagnoses"):
            df = pd.DataFrame(patient_data["diagnoses"])
            if "diagnosis" in df.columns and "code" in df.columns:
                st.dataframe(df[["diagnosis", "code"]], use_container_width=True, hide_index=True)
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No diagnoses recorded for this patient.")
    
    # Medications tab
    with tab2:
        if patient_data.get("medications"):
            df = pd.DataFrame(patient_data["medications"])
            cols_to_show = [col for col in ["medication_name", "frequency", "classification", "reason"] if col in df.columns]
            if cols_to_show:
                st.dataframe(df[cols_to_show], use_container_width=True, hide_index=True)
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No medications recorded for this patient.")
    
    # Vitals tab
    with tab3:
        if patient_data.get("vitals"):
            df = pd.DataFrame(patient_data["vitals"])
            cols_to_show = [col for col in ["vital_type", "reading", "visit_date"] if col in df.columns]
            if cols_to_show:
                st.dataframe(df[cols_to_show], use_container_width=True, hide_index=True)
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No vital signs recorded for this patient.")
    
    # Wounds tab
    with tab4:
        if patient_data.get("wounds"):
            df = pd.DataFrame(patient_data["wounds"])
            cols_to_show = [col for col in ["description", "location", "visit_date"] if col in df.columns]
            if cols_to_show:
                st.dataframe(df[cols_to_show], use_container_width=True, hide_index=True)
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No wound records found for this patient.")
    
    # OASIS tab
    with tab5:
        if patient_data.get("oasis"):
            df = pd.DataFrame(patient_data["oasis"])
            cols_to_show = [col for col in ["assessment_type", "assessment_date", "ambulation", "transfer"] if col in df.columns]
            if cols_to_show:
                st.dataframe(df[cols_to_show], use_container_width=True, hide_index=True)
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No OASIS assessments found for this patient.")
    
    # Clinical Notes tab
    with tab6:
        if patient_data.get("notes"):
            for idx, note in enumerate(patient_data["notes"], 1):
                st.markdown(f"**Note {idx}** - {note.get('note_type', 'Note')} ({note.get('note_date', 'Date N/A')})")
                st.markdown(f"> {note.get('note_text', 'No text')}")
                if idx < len(patient_data["notes"]):
                    st.divider()
        else:
            st.info("ℹ️ No clinical notes found for this patient.")


def main():
    
    # Header
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">🏥 Clinical Summary Generator</div>'
        '<div class="header-subtitle">Generate evidence-based clinical summaries from patient EHR data</div>'
        '</div>',
        unsafe_allow_html=True
    )
    
    # Check API connection
    api_connected = check_api_connection()
    
    # Connection status
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if api_connected:
            st.markdown(
                '<span class="status-indicator status-online"></span><b>Backend API:</b> Online',
                unsafe_allow_html=True
            )
        else:
            st.error(
                "⚠️ **Backend API Offline**\n\n"
                "The API is not running. Please start it with:\n"
                "`python main.py` in another terminal"
            )
            st.stop()
    
    # Get available patients
    with st.spinner("Loading patient database..."):
        patients = get_available_patients()
    
    if not patients:
        st.error("❌ No patients found in database.")
        st.stop()
    
    with col2:
        st.metric("Available Patients", len(patients))
    
    # Patient Selection Section
    st.markdown("---")
    st.markdown("## 👤 Patient Selection")
    
    patient_col1, patient_col2 = st.columns([3, 1])
    
    with patient_col1:
        selected_patient = st.selectbox(
            "Select a patient:",
            options=patients,
            format_func=lambda x: f"Patient ID: {x}",
            key="patient_selector",
            label_visibility="collapsed"
        )
    
    with patient_col2:
        # Show raw data toggle
        show_raw = st.checkbox(
            "📊 Show Details",
            value=False,
            key="show_raw"
        )
    
    # Generate Summary Button
    col_generate, col_space = st.columns([1, 3])
    with col_generate:
        generate_btn = st.button(
            "🔄 Generate Summary",
            key="generate_btn",
            use_container_width=True,
            type="primary"
        )
    
    # Main content area
    st.markdown("---")
    
    if generate_btn:
        # Generate summary
        with st.spinner(f"⏳ Generating clinical summary for Patient {selected_patient}..."):
            summary_data = get_patient_summary(selected_patient)
        
        if summary_data:
            # Display summary
            render_summary(summary_data)
            
            # Show raw data if requested
            if show_raw and summary_data.get("raw_data"):
                st.markdown("---")
                render_raw_data(summary_data["raw_data"])
        
    else:
        # Welcome message
        col_welcome = st.container()
        with col_welcome:
            st.markdown(
                '<div class="info-box">'
                '<b>👋 Welcome to Clinical Summary Generator</b><br><br>'
                '1️⃣ Select a patient from the dropdown above<br>'
                '2️⃣ Click <b>Generate Summary</b> to create an evidence-based clinical summary<br>'
                '3️⃣ Review the summary with citations and evidence sources<br>'
                '4️⃣ Enable <b>Show Details</b> to explore raw patient data in detail<br>'
                '</div>',
                unsafe_allow_html=True
            )
        
        # Show raw data if requested without generating summary
        if show_raw:
            st.markdown("---")
            st.markdown("## 📊 Patient Data Preview")
            with st.spinner(f"Loading patient data for Patient {selected_patient}..."):
                patient_data = get_raw_patient_data(selected_patient)
            
            if patient_data:
                render_raw_data(patient_data)


if __name__ == "__main__":
    main()

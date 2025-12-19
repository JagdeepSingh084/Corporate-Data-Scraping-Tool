import streamlit as st
import requests
import json
from PIL import Image
import base64
import io

# API Configuration
API_BASE_URL = "http://127.0.0.1:8000"

# Page configuration
st.set_page_config(
    page_title="Medical & Business Analytics",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Medical & Business Analytics Platform")

# Create tabs
tab1, tab2, tab3 = st.tabs(["📊 Medical Image Analysis", "🏢 Company Data", "👥 People Data"])

# ============================================
# TAB 1: Medical Image Analysis
# ============================================
with tab1:
    st.header("Medical Image Analysis")
    st.write("Upload an X-ray image to analyze for fractures and abnormalities")
    
    uploaded_file = st.file_uploader(
        "Choose an X-ray image", 
        type=['jpg', 'jpeg', 'png'],
        key="xray_uploader"
    )
    
    if uploaded_file is not None:
        # Display uploaded image
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Image")
            image = Image.open(uploaded_file)
            st.image(image, use_container_width=True)
        
        # Analyze button
        if st.button("🔍 Analyze", type="primary", key="analyze_btn"):
            with st.spinner("Analyzing image... This may take a moment."):
                try:
                    # Reset file pointer
                    uploaded_file.seek(0)
                    
                    # Send request to API
                    files = {'image': uploaded_file}
                    response = requests.post(
                        f"{API_BASE_URL}/analyze",
                        files=files,
                        timeout=120
                    )
                    
                    if response.status_code == 200:
                        result = response.json()

                        # Check if result is None or has error
                        if result is None:
                            st.error("❌ Error: No response from server")
                        elif isinstance(result, dict) and 'error' in result:
                            st.error(f"❌ Error: {result['error']}")
                        else:
                        # Display segmented image
                            with col2:
                                st.subheader("Segmented Image")
                                if 'segmented_image_base64' in result:
                                    # Decode base64 image
                                    img_data = base64.b64decode(result['segmented_image_base64'])
                                    seg_image = Image.open(io.BytesIO(img_data))
                                    st.image(seg_image, use_container_width=True)
                            
                            # Display analysis results
                            st.subheader("📋 Analysis Results")
                        
                            # Analysis text
                            if 'analysis' in result:
                                st.markdown("### Medical Analysis:")
                                st.info(result['analysis'])
                        
                            st.success("✅ Analysis completed successfully!")
                    else:
                        st.error(f"❌ Error {response.status_code}: {response.text}")
                
                except requests.exceptions.Timeout:
                    st.error("⏱️ Request timed out. Please try again.")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

# ============================================
# TAB 2: Company Data
# ============================================
with tab2:
    st.header("Company Data Search")
    st.write("Search for companies based on your query")
    
    # Query input
    query = st.text_area(
        "Enter your search query:",
        placeholder="e.g., Companies from australia that is looking for AI services",
        height=100,
        key="company_query"
    )
    
    # Search button
    if st.button("🔍 Search", type="primary", key="company_search_btn"):
        if not query.strip():
            st.warning("⚠️ Please enter a search query")
        else:
            with st.spinner("Searching for companies..."):
                try:
                    payload = {"query": query}
                    response = requests.post(
                        f"{API_BASE_URL}/Company_data",
                        json=payload
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        if isinstance(result, list):
                            st.write(f"**Number of Items:** {len(result)}")
                        
                        st.subheader("📊 Search Results")
                        
                        # Display in a more readable format
                        if isinstance(result, list) and len(result) > 0:
                            st.markdown(f"### Found {len(result)} Companies")
                            
                            for idx, item in enumerate(result, 1):
                                # Get company name for the header
                                company_name = item.get('company_name', item.get('Company_name', f'Company {idx}'))
                                
                                with st.expander(f"🏢 {idx}. {company_name}", expanded=(idx == 1)):
                                    # Create two columns for better layout
                                    col1, col2 = st.columns(2)
                                    
                                    # Display all fields from the item
                                    field_count = 0
                                    for key, value in item.items():
                                        # Alternate between columns
                                        current_col = col1 if field_count % 2 == 0 else col2
                                        
                                        with current_col:
                                            # Format the key nicely
                                            formatted_key = key.replace('_', ' ').title()
                                            
                                            # Special handling for URLs
                                            if 'url' in key.lower() or 'website_url' in key.lower():
                                                if value and value != 'NULL':
                                                    st.markdown(f"**{formatted_key}:** [{value}]({value})")
                                                else:
                                                    st.write(f"**{formatted_key}:** N/A")

                                            else:
                                                if value and value != 'NULL':
                                                    st.write(f"**{formatted_key}:** {value}")
                                                else:
                                                    st.write(f"**{formatted_key}:** N/A")
                                        
                                        field_count += 1
                        
                        
                        else:
                            st.json(result)
                        
                        st.success(f"✅ Search completed!")
                    else:
                        st.error(f"❌ Error {response.status_code}: {response.text}")
                
                except requests.exceptions.Timeout:
                    st.error("⏱️ Request timed out. Please try again.")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())


# ============================================
# TAB 3: People Data
# ============================================
with tab3:
    st.header("People Data Search")
    st.write("Search for people based on companies and/or intent")
    
    # Company list input
    st.subheader("Companies")
    st.write("Add companies one by one:")
    
    # Initialize session state for companies
    if 'company_list' not in st.session_state:
        st.session_state.company_list = []
    
    col1, col2 = st.columns([3, 1])
    with col1:
        company_name = st.text_input(
            "Company name:",
            placeholder="e.g., Google",
            key="company_input"
        )
    with col2:
        st.write("")  # Spacer
        st.write("")  # Spacer
        if st.button("➕ Add", key="add_company_btn"):
            if company_name.strip():
                st.session_state.company_list.append(company_name.strip())
                st.success(f"Added: {company_name}")
    
    # Display current list
    if st.session_state.company_list:
        st.write("**Current companies:**")
        for idx, comp in enumerate(st.session_state.company_list):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.write(f"{idx + 1}. {comp}")
            with col2:
                if st.button("🗑️", key=f"remove_{idx}"):
                    st.session_state.company_list.pop(idx)
                    st.rerun()
    
    # Clear list button
    if st.session_state.company_list:
        if st.button("🗑️ Clear All Companies", key="clear_companies"):
            st.session_state.company_list = []
            st.rerun()
    
    st.divider()
    
    # Intent input
    st.subheader("Search Intent")
    intent = st.text_area(
        "Enter your search intent:",
        placeholder="e.g., Find the founders and C-level executives",
        height=100,
        key="intent_input"
    )
    
    st.info("💡 **Note:** You can provide either companies, intent, or both.")
    
    # Search button
    if st.button("🔍 Search", type="primary", key="people_search_btn"):
        if not st.session_state.company_list and not intent.strip():
            st.warning("⚠️ Please provide at least one of: companies or intent")
        else:
            try:
                with st.spinner("🔍 Searching for people..."):
                    payload = {}
                    
                    if st.session_state.company_list:
                        payload["company_list"] = st.session_state.company_list
                    
                    if intent.strip():
                        payload["intent"] = intent.strip()
                    
                    response = requests.post(
                        f"{API_BASE_URL}/person_data",
                        json=payload
                    )

                    if response.status_code == 200:
                        try:
                            result = response.json()
                            # If result is a string, parse it again
                            if isinstance(result, str):
                                result = json.loads(result)

                            if not result or len(result) == 0:
                               st.subheader("📊 Search Results")
                                
                           # Check if we got the search query object instead of results
                            if isinstance(result, dict) and "query" in result and "max_results" in result:
                                st.error("⚠️ Unexpected data format received - got search query instead of results")
                                st.info("This indicates the backend API might not be processing the request correctly.")
                                with st.expander("Show raw response"):
                                    st.json(result)
                                st.stop()

                            if not result or len(result) == 0:
                                st.warning("No verified people data found for the given input.")
                            else:
                       
                            # Also display in a more readable format if it's a list
                                if isinstance(result, list):
                                    for idx, company_data in enumerate(result, 1):
                                        company_name = company_data.get('COMPANY_DETAILS', {}).get('company_name', f'Company {idx}')
                                        with st.expander(f"Company {idx}: {company_name}", expanded=True):
                                            # Display company details
                                            if 'COMPANY_DETAILS' in company_data:
                                                st.markdown("#### 🏢 Company Information")
                                                comp_details = company_data['COMPANY_DETAILS']
                                                col1, col2 = st.columns(2)
                                                
                                                for i, (key, value) in enumerate(comp_details.items()):
                                                    current_col = col1 if i % 2 == 0 else col2
                                                    with current_col:
                                                        formatted_key = key.replace('_', ' ').title()
                                                        st.write(f"**{formatted_key}:** {value if value else 'N/A'}")
                                            
                                            st.divider()
                                    
                                            # Display person details
                                            if 'PERSON_DETAILS' in company_data and company_data['PERSON_DETAILS']:
                                                st.markdown("#### 👥 People Found")
                                                st.write(f"**Total people found:** {len(company_data['PERSON_DETAILS'])}")
                                                
                                                for person_idx, person in enumerate(company_data['PERSON_DETAILS'], 1):
                                                    with st.container():
                                                        st.markdown(f"##### Person {person_idx}")
                                                        
                                                        col1, col2 = st.columns(2)
                                                        
                                                        field_idx = 0
                                                        for key, value in person.items():
                                                            current_col = col1 if field_idx % 2 == 0 else col2
                                                            
                                                            with current_col:
                                                                formatted_key = key.replace('_', ' ').title()
                                                                
                                                                if key == 'linkedin_url' and value:
                                                                    st.markdown(f"**{formatted_key}:** [{value}]({value})")
                                                                elif key == 'Email_address' and value:
                                                                    st.markdown(f"**{formatted_key}:** `{value}`")
                                                                else:
                                                                    st.write(f"**{formatted_key}:** {value if value else 'N/A'}")
                                                            
                                                            field_idx += 1
                                                        
                                                        if person_idx < len(company_data['PERSON_DETAILS']):
                                                            st.divider()
                                            else:
                                                st.info("ℹ️ No people details found for this company")
                                else:
                                    st.warning("⚠️ Unexpected data format received")
                                    with st.expander("Show raw data"):
                                        st.json(result)
                        
                        except (json.JSONDecodeError, ValueError) as e:
                            st.error(f"❌ Failed to parse response: {str(e)}")
                            with st.expander("Show response content"):
                                st.code(response.text[:1000])
                    else:
                        st.error(f"❌ Error {response.status_code}: {response.text}")
            
            except requests.exceptions.Timeout:
                st.error("⏱️ Request timed out. Please try again.")
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Network error: {str(e)}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {str(e)}")
                import traceback
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())
                    
# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>Medical & Business Analytics Platform | Make sure the API server is running on port 8000</p>
</div>
""", unsafe_allow_html=True)
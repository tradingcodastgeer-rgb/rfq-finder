import streamlit as st
from google import genai
from google.genai import types
import requests
import json
import urllib.parse

st.set_page_config(page_title="RFQ Sourcing App", page_icon="📦", layout="wide")
st.title("📦 RFQ Item & Local Supplier Finder")

# Sidebar for API Keys & Location
with st.sidebar:
    st.header("⚙️ Settings")
    gemini_key = st.text_input("Gemini API Key", type="password")
    serper_key = st.text_input("Serper.dev API Key", type="password")
    city = st.text_input("Your Location / District", value="Riyadh, Saudi Arabia")

uploaded_file = st.file_uploader("Upload RFQ (PDF, PNG, JPG)", type=["pdf", "png", "jpg", "jpeg"])

def search_serper(endpoint, query, api_key):
    url = "https://" + "google." + "serper.dev/" + endpoint
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    response = requests.post(url, headers=headers, json={"q": query, "gl": "sa"})
    return response.json()

if uploaded_file and gemini_key and serper_key:
    if st.button("🔍 Analyze RFQ & Find Suppliers", type="primary"):
        with st.spinner("Reading RFQ and extracting items..."):
            client = genai.Client(api_key=gemini_key)
            file_bytes = uploaded_file.read()
            
            prompt = f"""
            Extract all requested items from this RFQ document (supports Arabic and English).
            Return ONLY a valid JSON list of objects with these exact keys:
            - "item_name": Clear product name
            - "specs": Model number, size, or technical details
            - "quantity": Requested quantity
            - "image_query": Exact brand + model + product name for Google Image Search
            - "supplier_query": Best Google Maps search query to find wholesale/retail suppliers for this item in {city}
            """
            
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[
                    types.Part.from_bytes(data=file_bytes, mime_type=uploaded_file.type),
                    prompt
                ],
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            
            items = json.loads(response.text)

        st.success(f"Found {len(items)} items in the RFQ!")

        for idx, item in enumerate(items, 1):
            st.divider()
            col1, col2, col3 = st.columns([1, 2, 2])
            
            # 1. Fetch Exact Product Image
            img_data = search_serper("images", item["image_query"], serper_key)
            img_url = img_data.get("images", [{}])[0].get("imageUrl", "")
            
            with col1:
                if img_url:
                    st.image(img_url, caption=item["image_query"], use_container_width=True)
                else:
                    st.info("No exact image found")

            # 2. Display Item Details
            with col2:
                st.subheader(f"{idx}. {item['item_name']}")
                st.write(f"**Specs / Model:** {item['specs']}")
                st.write(f"**Quantity:** {item['quantity']}")

            # 3. Fetch Nearby Suppliers
            places_data = search_serper("places", item["supplier_query"], serper_key)
            places = places_data.get("places", [])[:3]

            with col3:
                st.markdown(f"**📍 Top Suppliers in {city}:**")
                if not places:
                    st.write("No local listings found.")
                for place in places:
                    name = place.get("title", "Unknown Supplier")
                    address = place.get("address", "No address")
                    phone = place.get("phoneNumber", "")
                    maps_link = f"https://google.com{urllib.parse.quote(name + ' ' + address)}"
                    
                    st.markdown(f"**{name}**")
                    st.caption(f"📍 {address}")
                    if phone:
                        clean_phone = "".join(filter(str.isdigit, phone))
                        if clean_phone.startswith("05"):
                            clean_phone = "966" + clean_phone[1:]
                        wa_link = f"https://wa.me{clean_phone}"
                        st.markdown(f"📞 `{phone}` | [💬 WhatsApp]({wa_link}) | [🗺️ Map]({maps_link})")
                    else:
                        st.markdown(f"[🗺️ View on Google Maps]({maps_link})")

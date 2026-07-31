import csv
import os
import re
import xml.etree.ElementTree as ET
import unicodedata
import requests
from deep_translator import GoogleTranslator

# --- PRESTASHOP CONFIGURATION ---
PRESTASHOP_URL = ""
API_KEY = ""

AUDIT_REPORT_PATH = "translations.csv"
RAW_SQL_PATH = "prestadb.csv"

PRESTASHOP_LANG_IDS = {
    "CS": "1", "SK": "2", "EN": "3", "PL": "4", "DE": "5", "HU": "6", "RO": "7", "HR": "8", "SI": "9"
}

TRANSLATOR_LANG_MAP = {
    "CS": "cs", "SK": "sk", "EN": "en", "PL": "pl", "DE": "de", "HU": "hu", "RO": "ro", "HR": "hr", "SI": "sl"
}

def repair_mojibake(text):
    """Detects and automatically fixes Latin-1/UTF-8 encoding corruption."""
    if not text: 
        return ""
    try:
        # Reverses the broken encoding conversion path
        return text.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        # If text is already valid UTF-8, return it untouched
        return text

def slugify(text):
    """Generates a clean, URL-safe slug required by PrestaShop's link_rewrite."""
    if not text: 
        return "product"
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    return re.sub(r'[\s-]+', '-', text).strip('-')[:128]

def translate_text(text, source_lang, target_lang):
    if not text or text.strip() in ["", "NONE"]: return ""
    try:
        # Keep translation blocks within deep_translator safe chunk bounds
        return GoogleTranslator(source=TRANSLATOR_LANG_MAP[source_lang], target=TRANSLATOR_LANG_MAP[target_lang]).translate(text[:4500])
    except Exception as e:
        print(f"   ⚠️ Translation failed ({source_lang} -> {target_lang}): {e}")
        return text

def update_single_language_api(product_id, lang, title_text, desc_short_text, desc_long_text):
    url = f"{PRESTASHOP_URL}/{product_id}"
    lang_id = PRESTASHOP_LANG_IDS.get(lang)
    if not lang_id: return False

    try:
        # Fetch current remote product schema state
        response = requests.get(url, auth=(API_KEY, ''), timeout=15)
        if response.status_code != 200:
            print(f"   ❌ PrestaShop GET failed for Product {product_id} (Status {response.status_code})")
            return False
            
        root = ET.fromstring(response.content)
        product_node = root.find('product')
        name_node = product_node.find('name')
        desc_short_node = product_node.find('description_short')
        desc_long_node = product_node.find('description')
        link_node = product_node.find('link_rewrite')
        
        if desc_long_node is None:
            desc_long_node = ET.SubElement(product_node, 'description')
        if link_node is None:
            link_node = ET.SubElement(product_node, 'link_rewrite')
        
        # Enforce exact character limits for structural validation safety
        safe_title = title_text[:125] if title_text else ""
        safe_short = desc_short_text if desc_short_text else ""
        if len(safe_short) > 800:
            safe_short = safe_short[:795] + "..."
        safe_long = desc_long_text if desc_long_text else ""
        safe_slug = slugify(safe_title) if safe_title else f"product-{product_id}"

        # Update language target blocks safely
        for node, val in [(name_node, safe_title), (desc_short_node, safe_short), (desc_long_node, safe_long), (link_node, safe_slug)]:
            updated = False
            for tag in node.findall('language'):
                if tag.get('id') == lang_id:
                    tag.text = val
                    updated = True
            if not updated: 
                ET.SubElement(node, 'language', id=lang_id).text = val

        # Truncate any long historical fields that might cause schema validation rejection
        for tag in name_node.findall('language'):
            if tag.text and len(tag.text) > 125: tag.text = tag.text[:125]
        for tag in desc_short_node.findall('language'):
            if tag.text and len(tag.text) > 800: tag.text = tag.text[:795] + "..."
        for tag in link_node.findall('language'):
            if tag.text and len(tag.text) > 128: tag.text = tag.text[:128]

        # Evict uneditable or virtual read-only parameters to avoid Server 500 errors
        uneditable_fields = [
            'manufacturer_name', 'quantity', 'id_shop_default', 
            'default_image', 'date_add', 'date_upd',
            'cache_default_attribute', 'cache_has_attachments', 
            'cache_is_pack', 'position_in_category',
            'redirect_type', 'id_type_redirected'
        ]
        for uneditable in uneditable_fields:
            node = product_node.find(uneditable)
            if node is not None: product_node.remove(node)

        xml_data = ET.tostring(root, encoding='utf-8')
        put_resp = requests.put(url, data=xml_data, auth=(API_KEY, ''), headers={'Content-Type': 'text/xml'}, timeout=15)
        
        if put_resp.status_code in [200, 204]:
            return True
        else:
            print(f"   ❌ PrestaShop API PUT Rejected [{lang}]! Status Code: {put_resp.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Connection Error on ID {product_id} [{lang}]: {e}")
        return False

def sync_from_audit():
    if not os.path.exists(AUDIT_REPORT_PATH):
        print("❌ Audit report file not found. Run your audit script first!")
        return

    # Cache raw export dataset dictionary for localized column queries
    raw_store = {}
    with open(RAW_SQL_PATH, mode='r', encoding='utf-8-sig') as rf:
        delim = ';' if ';' in rf.read(1024) else ','
        rf.seek(0)
        r_reader = csv.DictReader(rf, delimiter=delim)
        for row in r_reader:
            pid = row['Product_ID'].strip()
            raw_store[pid] = row

    print("🚀 Initializing Smart Encoding-Aware Translation Engine...")
    with open(AUDIT_REPORT_PATH, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            product_id = row['Product ID'].strip()
            master_lang = row['Detected Master Language'].strip()
            lost_langs_str = row['Lost Translations (Empty)'].strip()
            
            if not lost_langs_str or lost_langs_str == "NONE":
                continue
                
            lost_languages = lost_langs_str.split(';')
            product_data = raw_store.get(product_id)
            
            if not product_data:
                print(f"⚠️ Warning: Product {product_id} listed in audit but missing in CSV file dataset.")
                continue

            # Extract source values and pass them through the Mojibake Healer function
            source_title = repair_mojibake(product_data.get(f'Name_{master_lang}', ''))
            source_short = repair_mojibake(product_data.get(f'ShortDesc_{master_lang}', ''))
            source_long = repair_mojibake(product_data.get(f'FullDesc_{master_lang}', ''))
            
            if not source_title.strip() and not source_short.strip() and not source_long.strip():
                print(f"⚠️ Skipping Product {product_id} | Master [{master_lang}] values are empty.")
                continue
            
            print(f"\n📦 Product {product_id} | Clean Source Language Context: [{master_lang}]")
            
            for target_lang in lost_languages:
                print(f"   ➔ Translating [{master_lang} -> {target_lang}]...")
                t_title = translate_text(source_title, master_lang, target_lang)
                t_short = translate_text(source_short, master_lang, target_lang)
                t_long = translate_text(source_long, master_lang, target_lang)
                
                success = update_single_language_api(product_id, target_lang, t_title, t_short, t_long)
                if success:
                    print(f"   ✅ Saved [{target_lang}] successfully.")
                else:
                    print(f"   ⚠️ Skipping [{target_lang}] due to API rejection.")

if __name__ == "__main__":
    sync_from_audit()
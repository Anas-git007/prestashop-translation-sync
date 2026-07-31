# PrestaShop Translation Sync

A production-oriented automation tool that detects missing product translations in a **multilingual PrestaShop store**, repairs corrupted source text, machine-translates product content, and synchronizes the missing languages back into PrestaShop through its **XML Webservice API**.

Built during an **AI Automation Internship**.

## Overview

Managing translations across thousands of products in a multilingual e-commerce store is time-consuming and error-prone. This tool automates the entire localization workflow by:

* Detecting missing language entries
* Repairing mojibake / encoding corruption
* Translating product content into missing languages
* Updating only the required language fields in PrestaShop
* Preserving all existing translations and product data

The tool is designed for **safe, repeatable batch execution** across large product catalogs.

## Architecture

```text
translations.csv (audit report)
           │
           ▼
      Translation Sync
           │
           ▼
     prestadb.csv (source text)
           │
           ▼
   Mojibake Repair + Translation
           │
           ▼
 PrestaShop XML Webservice API
           │
           ▼
Updated Multilingual Product Catalog
```

## Features

* Automatic detection of missing product translations
* Mojibake / UTF-8 encoding repair
* Google Translate integration via `deep_translator`
* Non-destructive multilingual field updates
* Automatic slug (`link_rewrite`) generation
* Safe field-length enforcement for PrestaShop
* Read-only XML field sanitization
* CSV delimiter auto-detection
* Resilient batch processing with per-language error handling

## Tech Stack

* **Python 3**
* **PrestaShop XML Webservice API**
* **deep_translator (Google Translate)**
* **Requests**
* **XML ElementTree**
* **CSV Processing**

## Project Structure

```text
translation-sync/
├── translation_sync.py
├── translations.csv
└── prestadb.csv
```

## Supported Languages

The tool supports 9 languages out of the box:

* Czech
* Slovak
* English
* Polish
* German
* Hungarian
* Romanian
* Croatian
* Slovenian

## Usage

```bash
pip install requests deep-translator

python translation_sync.py
```

## Engineering Highlights

This project demonstrates:

* **Data reconciliation** across multiple CSV sources
* **Encoding normalization** and mojibake recovery
* **Machine translation pipeline integration**
* **XML API manipulation**
* **Safe multilingual synchronization**
* **Defensive data validation**
* **Batch automation workflows**
* **Localization engineering**

## Future Improvements

* Environment-variable based configuration
* Dry-run mode
* Retry and exponential backoff
* Structured logging
* Automated tests
* DeepL integration for higher-quality translations

## Author

**Muhammad Anas**

Bachelor of Computer Science (Data Analysis) — University of Messina

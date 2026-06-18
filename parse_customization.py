"""
Acumatica Customization → Acubot Specification Generator

Converts an Acumatica Customization Project export (.zip or extracted folder)
into a structured Markdown document that can be uploaded to Acubot's
Customer Knowledge Layer for AI-powered contextual responses.

Usage:
    python parse_customization.py <path-to-zip-or-folder>

Requirements:
    Python 3.8+  (uses only the standard library — no pip installs needed)
"""

import xml.etree.ElementTree as ET
import os
import sys
import zipfile
import tempfile
import shutil
import re


# ──────────────────────────────────────────────────────────────────────────────
# ASPX parsing
# ──────────────────────────────────────────────────────────────────────────────

def _parse_aspx_ui(aspx_path: str) -> dict:
    """Parses an ASPX file using Regex to extract UI controls safely without XML strictness."""
    ui_data = {
        "graph": "Unknown",
        "tabs": [],
        "fields": [],
        "actions": []
    }
    
    try:
        with open(aspx_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            
        # 1. Graph / Data Source
        graph_match = re.search(r'<px:PXDataSource[^>]*TypeName="([^"]+)"', content, re.IGNORECASE)
        if graph_match:
            ui_data["graph"] = graph_match.group(1).split('.')[-1]  # Get class name only
            
        # 2. Tabs
        tabs = re.findall(r'<px:PXTabItem[^>]*Text="([^"]+)"', content, re.IGNORECASE)
        if tabs:
            ui_data["tabs"] = tabs
            
        # 3. Fields (DataField attribute on any px: control)
        fields = re.findall(r'DataField="([^"]+)"', content, re.IGNORECASE)
        if fields:
            ui_data["fields"] = sorted(list(set(fields)))
            
        # 4. Actions / Buttons
        callbacks = re.findall(r'<px:PXDSCallbackCommand[^>]*Name="([^"]+)"', content, re.IGNORECASE)
        toolbar_btns = re.findall(r'<px:PXToolBarButton[^>]*Text="([^"]+)"', content, re.IGNORECASE)
        
        actions = callbacks + toolbar_btns
        if actions:
            ui_data["actions"] = sorted(list(set(actions)))
            
    except Exception as e:
        print(f"Warning: Failed to parse ASPX file {aspx_path}: {e}")
        
    return ui_data

# ──────────────────────────────────────────────────────────────────────────────
# XML → Markdown Extraction
# ──────────────────────────────────────────────────────────────────────────────

def parse_project_xml(xml_path: str, output_path: str, project_name: str, base_dir: str) -> str:
    """Parse a project.xml and write a structured Markdown specification.

    Returns the absolute path to the generated file.
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()

    # Build Field Display Name lookup from Automations
    automation_fields = {}
    for auto in root.findall(".//Automation"):
        screen_id = auto.get("screen", "").upper()
        if not screen_id:
            continue
            
        if screen_id not in automation_fields:
            automation_fields[screen_id] = {}
            
        for field in auto.findall(".//Field"):
            field_name = field.get("FieldName", "")
            display_name = field.get("DisplayName", "")
            if field_name and display_name:
                automation_fields[screen_id][field_name] = display_name

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Acumatica Customization Specification: {project_name}\n\n")
        f.write(
            f"This document provides the technical specifications and structural "
            f"modifications introduced by the **{project_name}** customization "
            f"package in Acumatica.\n\n"
        )

        # ── 1. Custom Screens & UI Extensibility ─────────────────────────────
        f.write("## 1. Custom Screens & UI Interfaces\n")
        pages = root.findall(".//Page")
        if pages:
            for p in pages:
                url_path = p.get("path", "Unknown")
                
                # Extract screen ID from path (e.g. ~/pages/zw/zwfc1010.aspx -> ZWFC1010)
                screen_id_match = re.search(r'([a-zA-Z0-9]+)\.aspx$', url_path, re.IGNORECASE)
                screen_id = screen_id_match.group(1).upper() if screen_id_match else "Unknown"
                
                f.write(f"### Screen: {screen_id}\n")
                f.write(f"- **URL Path:** {url_path}\n")
                
                # Try to parse the corresponding ASPX file from disk for deep UI context
                aspx_file_path = os.path.join(base_dir, url_path.replace("~/", "").replace("/", os.sep))
                
                if not os.path.exists(aspx_file_path) and screen_id_match:
                    aspx_filename = screen_id_match.group(0)
                    for dp, _, fns in os.walk(base_dir):
                        for fn in fns:
                            if fn.lower() == aspx_filename.lower():
                                aspx_file_path = os.path.join(dp, fn)
                                break
                
                if os.path.exists(aspx_file_path):
                    ui_data = _parse_aspx_ui(aspx_file_path)
                    
                    if ui_data["graph"] != "Unknown":
                        f.write(f"- **Backend Graph (BLC):** `{ui_data['graph']}`\n")
                        
                    if ui_data["tabs"]:
                        f.write(f"- **Tabs:** {', '.join(ui_data['tabs'])}\n")
                        
                    if ui_data["actions"]:
                        f.write(f"- **Toolbar Actions / Commands:** {', '.join(ui_data['actions'])}\n")
                        
                    if ui_data["fields"]:
                        f.write(f"- **UI Fields (Extracted from screen):**\n")
                        screen_auto_fields = automation_fields.get(screen_id, {})
                        for field_name in ui_data["fields"]:
                            # Try to map human readable display name from automation
                            display_name = screen_auto_fields.get(field_name, field_name)
                            if display_name != field_name:
                                f.write(f"  - {display_name} (`{field_name}`)\n")
                            else:
                                f.write(f"  - `{field_name}`\n")
                else:
                    f.write(f"- *(ASPX file not found in package for deeper UI parsing)*\n")
                    
                f.write("\n")
        else:
            f.write("No custom pages defined.\n\n")

        # ── 2. Database Schema Changes ───────────────────────────────────────
        f.write("## 2. Database Schema Changes\n")
        tables = root.findall(".//Table")
        if tables:
            for t in tables:
                table_name = t.get("TableName", "Unknown")
                f.write(f"### Table: {table_name}\n")
                columns = t.findall(".//Column")
                for c in columns:
                    col_name = c.get("ColumnName", "Unknown")
                    col_type = c.get("ColumnType", "Unknown")
                    f.write(f"- Field: `{col_name}` (Type: {col_type})\n")
                f.write("\n")
        else:
            f.write("No database schema changes defined.\n\n")

        # ── 3. Screen Automations & Fields ───────────────────────────────────
        f.write("## 3. Screen Automations & Backend Mappings\n")
        automations = root.findall(".//Automation")
        if automations:
            for a in automations:
                screen = a.get("screen", "Unknown")
                f.write(f"### Automation for Screen: {screen}\n")
                fields = a.findall(".//Field")
                for field in fields:
                    display_name = field.get("DisplayName", "")
                    field_name = field.get("FieldName", "")
                    obj_name = field.get("ObjectName", "")
                    f.write(f"- {display_name} (`{field_name}`) in `{obj_name}`\n")
                f.write("\n")
        else:
            f.write("No screen automations defined.\n\n")

        # ── 4. Source Files ──────────────────────────────────────────────────
        f.write("## 4. Source Files & DLLs\n")
        files = root.findall(".//File")
        if files:
            for file_node in files:
                path = file_node.get("AppRelativePath", "Unknown")
                f.write(f"- {path}\n")
            f.write("\n")
        else:
            f.write("No source files defined.\n\n")

        # ── 5. Generic Inquiries & Business Events ───────────────────────────
        f.write("## 5. Generic Inquiries & Business Events\n")
        gis = root.findall(".//row[@Name]")
        found_gi = False
        for gi in gis:
            name = gi.get("Name", "")
            screen_id = gi.get("ScreenID", "")
            if name and screen_id:
                f.write(f"### Generic Inquiry: {name} (Screen: {screen_id})\n")
                found_gi = True
                
        if not found_gi:
            f.write("No generic inquiries or business events defined.\n")
            
        events = root.findall(".//BPEvent/row")
        if events:
            for ev in events:
                name = ev.get("Name", "")
                screen_id = ev.get("ScreenID", "")
                desc = ev.get("Description", "")
                if name:
                    f.write(f"### Business Event: {name}\n")
                    if screen_id:
                        f.write(f"- **Trigger Screen:** {screen_id}\n")
                    if desc:
                        f.write(f"- **Description:** {desc}\n")
        f.write("\n")

    return os.path.abspath(output_path)


# ──────────────────────────────────────────────────────────────────────────────
# ZIP Handling & Entry Point
# ──────────────────────────────────────────────────────────────────────────────

def find_project_xml(folder: str) -> str:
    """Walk a folder tree and return the path to `project.xml`."""
    for dirpath, _, filenames in os.walk(folder):
        for name in filenames:
            if name.lower() == "project.xml":
                return os.path.join(dirpath, name)
    return ""


def run(input_path: str) -> None:
    """Main pipeline: accept a .zip or folder, find project.xml, generate spec."""

    input_path = os.path.abspath(input_path)
    tmp_dir = None  # track temp extraction folder for cleanup

    # ── Resolve input to a folder containing project.xml ─────────────────
    if zipfile.is_zipfile(input_path):
        project_name = os.path.splitext(os.path.basename(input_path))[0]
        # Strip common Acumatica export suffixes like "[51] 1"
        project_name = project_name.split("[")[0].strip()

        tmp_dir = tempfile.mkdtemp(prefix="acubot_cust_")
        print(f"  Extracting ZIP → {tmp_dir}")
        with zipfile.ZipFile(input_path, "r") as zf:
            zf.extractall(tmp_dir)
        search_root = tmp_dir

    elif os.path.isdir(input_path):
        project_name = os.path.basename(input_path)
        search_root = input_path

    else:
        print(f"ERROR: '{input_path}' is not a valid .zip file or folder.")
        sys.exit(1)

    # ── Locate project.xml ───────────────────────────────────────────────
    xml_path = find_project_xml(search_root)
    if not xml_path:
        print(f"ERROR: No project.xml found inside '{input_path}'.")
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        sys.exit(1)

    # ── Generate spec ────────────────────────────────────────────────────
    output_filename = f"Spec_{project_name}.md"
    output_path = os.path.join(os.getcwd(), output_filename)

    print(f"  Parsing:  {xml_path}")
    result_path = parse_project_xml(xml_path, output_path, project_name, search_root)
    print(f"  Output:   {result_path}")

    # ── Cleanup temp dir if we created one ───────────────────────────────
    if tmp_dir:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(f"\nDone!  Upload '{output_filename}' to Acubot -> Customizations tab.")


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Acumatica Customization → Acubot Spec Generator")
        print("=" * 50)
        print()
        print("Usage:")
        print("  python parse_customization.py <path>")
        print()
        print("Where <path> is either:")
        print("  • A .zip file exported from Acumatica  (e.g. MyProject.zip)")
        print("  • A folder containing a project.xml    (e.g. ./MyProject/)")
        print()
        print("The generated Markdown file will be saved in the current directory.")
        sys.exit(0)

    input_arg = sys.argv[1]
    print(f"\nProcessing: {input_arg}")
    run(input_arg)

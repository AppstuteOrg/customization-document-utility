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


# ──────────────────────────────────────────────────────────────────────────────
# XML → Markdown Extraction
# ──────────────────────────────────────────────────────────────────────────────

def parse_project_xml(xml_path: str, output_path: str, project_name: str) -> str:
    """Parse a project.xml and write a structured Markdown specification.

    Returns the absolute path to the generated file.
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Acumatica Customization Specification: {project_name}\n\n")
        f.write(
            f"This document provides the technical specifications and structural "
            f"modifications introduced by the **{project_name}** customization "
            f"package in Acumatica.\n\n"
        )

        # ── 1. Custom Screens ────────────────────────────────────────────────
        f.write("## 1. Custom Screens & Pages\n")
        pages = root.findall(".//Page")
        if pages:
            for p in pages:
                path = p.get("path", "Unknown")
                f.write(f"- **Screen URL/Path:** {path}\n")
        else:
            f.write("No custom pages defined.\n")
        f.write("\n")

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
        else:
            f.write("No database schema changes defined.\n")
        f.write("\n")

        # ── 3. Screen Automations & Fields ───────────────────────────────────
        f.write("## 3. Screen Automations & Fields\n")
        automations = root.findall(".//Automation")
        if automations:
            for a in automations:
                screen = a.get("screen", "Unknown")
                f.write(f"### Screen: {screen}\n")
                fields = a.findall(".//Field")
                for field in fields:
                    display_name = field.get("DisplayName", "")
                    field_name = field.get("FieldName", "")
                    obj_name = field.get("ObjectName", "")
                    f.write(f"- {display_name} (`{field_name}`) in `{obj_name}`\n")
        else:
            f.write("No screen automations defined.\n")
        f.write("\n")

        # ── 4. Source Files ──────────────────────────────────────────────────
        f.write("## 4. Source Files\n")
        files = root.findall(".//File")
        if files:
            for file_node in files:
                path = file_node.get("AppRelativePath", "Unknown")
                f.write(f"- {path}\n")
        else:
            f.write("No source files defined.\n")
        f.write("\n")

        # ── 5. Generic Inquiries & Business Events ───────────────────────────
        f.write("## 5. Generic Inquiries & Business Events\n")
        gis = root.findall(".//row[@Name]")
        found_gi = False
        for gi in gis:
            name = gi.get("Name", "")
            screen_id = gi.get("ScreenID", "")
            if name and screen_id:
                f.write(f"- **{name}** (Screen: {screen_id})\n")
                found_gi = True
        if not found_gi:
            f.write("No generic inquiries or business events defined.\n")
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
    result_path = parse_project_xml(xml_path, output_path, project_name)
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

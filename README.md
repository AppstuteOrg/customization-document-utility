# Acumatica Customization → Acubot Document Utility

Convert your Acumatica Customization Project exports into structured documents that [Acubot](https://acubot.zingworks.com) can understand — so your AI assistant knows about **your** custom screens, fields, and workflows.

---

## What Does This Do?

When you build customizations in Acumatica (custom screens, fields, automations, etc.), that knowledge lives inside a `.zip` export file in a complex XML format. **Acubot can't read that directly.**

This utility bridges that gap. It reads your customization export and produces a clean, structured document that you upload to Acubot's **Customizations** tab. Once uploaded, Acubot will understand your custom screens, fields, and business logic — and give you accurate, context-aware answers about them.

**Before:** _"I don't have information about screen ZWFC1000"_
**After:** _"ZWFC1000 is part of your ZWFinancialPeriodCloseTool customization. It includes fields for Plan ID, Branch, and Subledger on the CRActivity table..."_

---

## Quick Start

### Prerequisites

- **Python 3.8 or higher** (check with `python --version`)
- No additional packages needed — the script uses only Python's standard library

### Step 1: Get Your Customization Export

In Acumatica, go to **Customization Projects** and export the project you want Acubot to know about:

1. Open **Customization Projects** (SM204505)
2. Select your project → click **Export**
3. Save the `.zip` file to your computer

### Step 2: Run the Utility

```bash
python parse_customization.py MyCustomization.zip
```

That's it. The script will:
1. Extract the ZIP automatically
2. Find and parse the `project.xml` inside
3. Generate a file called `Spec_MyCustomization.md` in your current directory

> **Already extracted the ZIP?** You can point directly at the folder:
> ```bash
> python parse_customization.py ./MyCustomization/
> ```

### Step 3: Upload to Acubot

1. Open [Acubot](https://acubot.zingworks.com)
2. Switch to the **Customizations** tab.
3. Upload the generated `Spec_*.md` file choosing the "Curated Document" method.
4. Wait for processing to complete (usually under a minute)

You're done! Acubot now understands your customization.

---

## What Gets Extracted

The utility reads your `project.xml` and deeply scans any custom `.aspx` files to extract:

| Section | What It Captures |
|---------|-----------------|
| **Custom Screens & UI Interfaces** | All custom ASPX pages, URL paths, Sitemap titles, Backend Graphs (BLCs), Tabs, and Toolbar Actions |
| **UI Containers & Layouts** | Form views (`PXFormView`), grids (`PXGrid`), panels (`PXPanel`), and tabs to show visual structure |
| **Workflow States & UI Restrictions** | State rules, hidden/disabled field overrides, required conditions, and state transitions |
| **Role-Based Access Rights & Security** | Security roles and specific access rights (Revoked, View Only, Edit, Insert, Full Access) |
| **Screen Aliases & Keywords** | Natural language terminology automatically indexed for enhanced AI semantic search |
| **UI Fields & Mappings** | Deep extraction of UI fields from ASPX, mapped to human-readable Display Names from XML |
| **Database Schema Changes** | New tables and fields (DAC extensions) with data types |
| **Screen Automations & Backend** | How custom fields map to specific backend objects |
| **Source Files** | DLLs, C# files, and ASPX pages included in the package |
| **Generic Inquiries & Events** | GIs and Business Events defined in the project |

---

## Example

**Input:** `ZWFinancialPeriodCloseTool.zip` (exported from Acumatica)

**Output:** `Spec_ZWFinancialPeriodCloseTool.md`

```markdown
# Acumatica Customization Specification: ZWFinancialPeriodCloseTool

## 1. Custom Screens & UI Interfaces
### Screen: ZWFC1010
- **URL Path:** ~/pages/zw/zwfc1010.aspx
- **Backend Graph (BLC):** `ZWFTPlanConfigurationMaint`
- **Tabs:** Document Settings, Advanced
- **Toolbar Actions / Commands:** `Save`, `AutomaticaTaskGeneration`
- **UI Fields (Extracted from screen):**
  - Plan ID (`UsrPlanID`)
  - Plan Name (`UsrPlanName`)
  - Status (`Status`)

## 2. Database Schema Changes
### Table: CRActivity
- Field: `UsrTaskID` (Type: string)
- Field: `UsrPlanID` (Type: string)
- Field: `UsrBranchID` (Type: int)

...
```

---

## Multiple Customizations

If you have several customization packages, simply run the script once for each:

```bash
python parse_customization.py FinancialTools.zip
python parse_customization.py InventoryExtensions.zip
python parse_customization.py CRMCustomizations.zip
```

Then upload all the generated `Spec_*.md` files to Acubot. Each customization's knowledge is handled independently and can be enabled or disabled individually from the Customizations tab.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `python` not found | Install Python from [python.org](https://www.python.org/downloads/). On Windows, check "Add to PATH" during installation. |
| `No project.xml found` | Make sure you're pointing at a valid Acumatica Customization export. The ZIP must contain a `project.xml` file. |
| Script runs but output is mostly empty | Your customization may use features not yet covered by the parser. Please open an issue. |

---

## How It Works (Technical Details)

The script uses a hybrid parsing approach:

1. **Deep UI Parsing**: It uses regular expressions to scan physical `.aspx` files in the package to extract precise UI layout structures (`PXDataSource`, `PXFormView`, `PXGrid`, `PXPanel`, `PXTabItem`, `DataField`, `PXToolBarButton`) and generates keyword indexing aliases.
2. **Universal XML Scanning & Version Mapping**: It parses `product-version` attributes from `project.xml` to algorithmically map target Acumatica releases (e.g. `2025 R1`) and scans XML files across the customization package to extract:
   - Backend Graph (BLC) class names across `<SiteMap>`, `<SiteMapNode>`, `<AUSchedule>`, and automation elements
   - Sitemap titles and routing paths
   - Workflow state restrictions and UI automation rules (`StateID`, `ActionName`, hidden/disabled field overrides)
   - Security role access rights and permissions across screens
3. **XML Cross-Referencing**: It parses `project.xml` using XPath selectors:
   - `.//Page`, `.//File`, and physical `.aspx` paths -> Custom screen definitions and screen map
   - `.//Table` + `.//Column` -> DAC extensions and database field definitions
   - `.//Automation` + `.//Field` -> UI field mappings to resolve raw fields into human-readable names
   - `.//File` -> Embedded source files (DLLs, ASPX, C#)
   - `.//row[@Name]` -> Generic Inquiries and Business Events

The output is intentionally structured as Markdown headings and bullet points — this format is optimized for Acubot's AI extraction pipeline, which processes the document into a searchable knowledge graph.

---

## License

This utility is provided by [Zingworks](https://zingworks.com) for use with Acubot.

# GHG Inventory Tool — Quick-Start User Guide

**Application:** Resource Advisor Plus — GHG Inventories Module  
**URL:** https://vertex-non.sb.se.com/carbon/inventories  
**Audience:** Users familiar with GHG protocols (GHG Protocol / ISO 14064) who are new to this tool  
**Environment:** Non-production sandbox (vertex-non.sb.se.com)

---

## Table of Contents

1. [Getting Started](#1-getting-started)
2. [The GHG Inventories Landing Page](#2-the-ghg-inventories-landing-page)
3. [Creating a New Inventory](#3-creating-a-new-inventory)
   - [Step 1: Basic Info](#step-1-basic-info)
   - [Step 2: Org Boundaries](#step-2-org-boundaries)
   - [Step 3: Ops Boundaries](#step-3-ops-boundaries)
   - [Step 4: Calculation Methods](#step-4-calculation-methods)
   - [Step 5: Review](#step-5-review)
4. [Inventory Detail Page](#4-inventory-detail-page)
   - [Overview Tab](#overview-tab)
   - [Entities and Activities Details Tab](#entities-and-activities-details-tab)
   - [Audit Trail and Traceability Tab](#audit-trail-and-traceability-tab)
   - [EF Selection & Review Tab](#ef-selection--review-tab)

---

## 1. Getting Started

### Logging In

Navigate to:

```
https://vertex-non.sb.se.com/carbon/inventories
```

You will be redirected to the Schneider Electric identity provider login page. Enter your credentials and complete any multi-factor authentication steps required.

### Selecting Your Organization

After authenticating, the application redirects you to the **Select Organization** page before you can access any inventory data.

![Organization selection page](screenshots/01-org-selection.png)

**Steps:**

1. On the **Select organization** page, click inside the **Organizations** dropdown field.
2. Type `Chunkd Cookies LLC` to filter the list.
3. Click **Chunkd Cookies LLC** in the results.
4. Click the **Select** button (it becomes active once an organization is chosen).

You are now taken to the Home dashboard showing sustainability performance for Chunkd Cookies LLC.

> **Note:** You must select an organization before accessing any inventory features. If you navigate directly to the inventories URL without an active organization session, you will be redirected back to the organization selector.

### Switching Organizations

If you need to change the active organization at any time, click the **Chunkd Cookies LLC** link in the top header bar (next to the application logo). This returns you to the organization selection page.

---

## 2. The GHG Inventories Landing Page

Navigate to the GHG Inventories module by going to:

```
https://vertex-non.sb.se.com/carbon/inventories
```

![GHG Inventories landing page](screenshots/02-inventories-landing.png)

### Page Overview

The landing page has three main areas:

#### Summary Stats Bar

Four counters display the current state of inventories for the selected organization:

| Stat | Description |
|---|---|
| **Total Inventories** | Total number of inventories created for this organization |
| **Draft** | Inventories still being configured or not yet finalized |
| **Locked** | Inventories that have been finalized and locked from further edits |
| **Total Entities** | Number of organizational entities included across all inventories |

#### Search Bar

Use the **Search inventories...** field to filter the inventory list by name.

#### Action Buttons

Two buttons appear in the top-right of the page header:

- **Activity Data** — Access raw activity data records associated with inventories
- **Create Inventory** — Opens the five-step inventory creation wizard (see Section 3)

#### Inventory List

Each inventory is displayed as a card showing:

- **Name** — The inventory's display name
- **Date range** — Reporting period (e.g., Jan 1, 2025 – Dec 31, 2025)
- **Framework** — The GHG accounting framework used (e.g., GhgProtocol)
- **Scope breakdown** — S1, S2, and S3 emission totals in tCO₂e
- **Activity count** — Number of activity records included
- **Total emissions** — Combined tCO₂e figure
- **Avg score** — Average data quality score (if calculated)
- **Status badge** — Draft or Locked

Click any inventory card to open its detail page.

---

## 3. Creating a New Inventory

Click the **Create Inventory** button on the landing page. A five-step modal wizard opens.

You can navigate between completed steps using the step tabs at the top of the modal, or use the **Previous** and **Next** buttons at the bottom. Click **Cancel** at any time to discard the new inventory without saving.

---

### Step 1: Basic Info

![Create inventory wizard — Step 1: Basic Info (empty)](screenshots/03-wizard-step1-basic-info.png)

This step defines the core identity and parameters of the inventory.

| Field | Required | Notes |
|---|---|---|
| **Inventory name** | Yes | Free-text name for the inventory (e.g., `Chunkd Cookies LLC 2025`) |
| **Start date** | Yes | Beginning of the reporting period. Type in `YYYY-MM-DD` format or use the calendar icon |
| **End date** | Yes | End of the reporting period. Type in `YYYY-MM-DD` format or use the calendar icon |
| **GHG Framework** | Yes | Select **GHG Protocol** or **ISO 14064** from the dropdown. You must make an explicit selection — the field will not auto-populate |
| **GWP Version** | No | Global Warming Potential version. Options: AR6, AR5, AR4, SAR. Defaults to AR6 |
| **Description** | No | Optional free-text description of the inventory's purpose or scope |

**Example values for this guide:**

- Name: `Chunkd Cookies LLC 2025`
- Start date: `2025-01-01`
- End date: `2025-12-31`
- GHG Framework: `GHG Protocol`
- GWP Version: `AR6`

![Create inventory wizard — Step 1: Basic Info (filled in)](screenshots/03b-wizard-step1-filled.png)

> **Important:** The **GHG Framework** field requires an explicit selection from the dropdown even if options appear pre-loaded. Clicking **Next** without selecting a framework will display a validation error: *"GHG framework is required."*

Click **Next** to proceed.

---

### Step 2: Org Boundaries

![Create inventory wizard — Step 2: Org Boundaries with all entities selected](screenshots/04-wizard-step2-org-boundaries.png)

This step defines which organizational entities are included in the inventory's boundary.

**Instruction shown:** *"Select the business entities to include in this inventory."*

#### Entity Hierarchy

Entities are organized in a four-level hierarchy:

| Level | Label | Example |
|---|---|---|
| L1 | Region | Chunkd Cookies LLC |
| L2 | State | Midwest |
| L3 | Facility | Indiana |
| L4 | Asset | Fishers Store, Indianapolis Store, etc. |

#### How to Select Entities

1. Click the **expand arrow** (►) next to a parent node to reveal its children.
2. Click the **label** of any entity to select it. Selecting a parent automatically selects all of its children.
3. The counter at the bottom of the panel updates to show **N entities selected**.

**For a full organizational inventory of Chunkd Cookies LLC:**

Click the label **Chunkd Cookies LLC** (L1) to select all 11 entities:

- Chunkd Cookies LLC *(Region)*
  - Midwest *(State)*
    - Indiana *(Facility)*
      - Fishers Store
      - Indianapolis Store
      - Indianapolis Warehouse
      - Noblesville Store
      - Westfield Store
      - Zionsville Store
      - Carmel Store
      - Noblesville HQ

The counter will show **11 entities selected**.

Click **Next** to proceed.

---

### Step 3: Ops Boundaries

![Create inventory wizard — Step 3: Ops Boundaries showing source type categories](screenshots/05-wizard-step3-ops-boundaries.png)

This step defines which emission source types are in scope for this inventory.

**Instruction shown:** *"Select the emission source types to include in this inventory."*

#### Available Source Type Categories

The following top-level categories are available:

| Category | Scope Coverage |
|---|---|
| Stationary Combustion | Scope 1 (direct combustion), Scope 3 Cat. 3 (upstream fuel) |
| Off Site Purchased Power | Scope 2 (electricity, steam, heating/cooling) |
| Mobile Combustion | Scope 1 (fleet vehicles) |
| Waste | Scope 3 |
| Freight and Transportation | Scope 3 |
| On Site Energy Generation | Scope 1 |
| Person Travel | Scope 3 |
| Refrigerants and Fugitive Gases | Scope 1 |

Each category expands to show specific fuel or energy sub-types. Clicking a category's label selects all sub-types within it.

#### Recommended Selection

> **Note:** In this environment, backend emission factor calculations are currently configured for **Stationary Combustion** only. You may select other source types, but they will not produce calculated emission results until the corresponding calculation methods are configured. For a working inventory, select **Stationary Combustion** at minimum.

**To select Stationary Combustion:**

1. Click the **Stationary Combustion** tile to expand it and reveal sub-fuel types.
2. Click the **Stationary Combustion** label (with the checkbox) to select all sub-types (e.g., Natural Gas, Diesel, Propane, etc.).
3. The counter updates to reflect the number of source types selected.

Click **Next** to proceed.

---

### Step 4: Calculation Methods

![Create inventory wizard — Step 4: Calculation Methods](screenshots/06-wizard-step4-calc-methods.png)

This step assigns the calculation methodology that will be used to compute emissions from the selected activity data.

#### Available Calculation Methods

| Method | Notes |
|---|---|
| Stationary Combustion | Standard activity-based method for fuel combustion |
| Purchased Electricity | For Scope 2 purchased power calculations |
| BusinessTravel_Diesel | For business travel by diesel vehicle |
| Calc Method 1 (Test) | Test method — not for production use |
| Sulfur_Dioxide (test) | Test method — not for production use |

#### Recommended Selection

Select **Stationary Combustion** to align with the source types chosen in Step 3.

Click the checkbox next to **Stationary Combustion**. The counter updates to show **1** method selected.

> **Note:** The calculation method you select here determines how activity data is converted to tCO₂e. Selecting a method that does not match your chosen source types will result in records without emission factor assignments.

Click **Next** to proceed.

---

### Step 5: Review

![Create inventory wizard — Step 5: Review showing full configuration summary](screenshots/07-wizard-step5-review.png)

This is the final confirmation step before the inventory is created. All selections from the previous steps are displayed in a read-only summary.

| Field | Description |
|---|---|
| **Name** | The inventory name entered in Step 1 |
| **Reporting period** | Start and end dates in `YYYY-MM-DD` format |
| **Framework** | GHG Protocol or ISO 14064 |
| **GWP version** | Selected GWP version (shown as `—` if not set) |
| **Consolidation method** | Set automatically by the organization's configuration (e.g., OperationalControl) |
| **Entities** | Comma-separated list of all selected entities |
| **Activity types** | All selected emission source sub-types |
| **Calculation Methods** | The selected calculation method(s) |

Review all values carefully. If any corrections are needed, use the **Previous** button or click a step tab at the top to go back.

When satisfied, click **Create Inventory**. The modal closes and the new inventory appears in the landing page list with a **Draft** status badge.

---

## 4. Inventory Detail Page

Click any inventory card on the landing page to open its detail page.

**URL format:** `https://vertex-non.sb.se.com/carbon/inventories/{inventory-id}`

### Header Section

The top of the detail page displays:

- **Inventory name** and a **Back to inventories** link
- **Reporting period**, **framework**, and **consolidation method** (e.g., `Jan 1, 2025 – Dec 31, 2025 • GhgProtocol • OperationalControl`)
- **Emissions summary panel** with three figures:
  - **Total emissions** — Combined tCO₂e with Scope 1, 2, and 3 percentage breakdown
  - **Location-based** — Scope 2 emissions using grid-average emission factors
  - **Market-based** — Scope 2 emissions accounting for RECs and supplier contracts

### Tab Navigation

Four tabs provide different views of the inventory data:

---

### Overview Tab

![Inventory detail page — Overview tab](screenshots/08-detail-overview-tab.png)

The default tab when opening an inventory. It contains two sections:

#### Inventory Metadata Row

| Field | Description |
|---|---|
| Reporting period | Date range and number of days (e.g., 364 days) |
| Framework | GHG Protocol or ISO 14064 |
| Consolidation method | OperationalControl (or Equity Share / Financial Control) |
| Entity count | Number of entities included in this inventory |

#### Data Quality Panel

- **Data quality score** — A score out of 100 reflecting the completeness and specificity of emission factor assignments
- **EF assignment status** — Shows how many records have an emission factor assigned (e.g., "48 of 48 records with EF assigned")

#### Emissions Table

A table breaking down emissions by scope and category:

| Column | Description |
|---|---|
| Scope | Scope 1, Scope 2, or Scope 3 (with category number) |
| Category | Emission source category (e.g., Stationary Combustion > Natural Gas) |
| Emissions (tCO₂e) | Calculated emissions for this scope/category combination |
| % of total | Percentage share of total inventory emissions |
| Records | Number of activity records contributing to this row |

---

### Entities and Activities Details Tab

![Inventory detail page — Entities and Activities Details tab](screenshots/09-detail-entities-tab.png)

This tab provides a granular breakdown of emissions by entity, source type, or individual activity.

#### Sub-Tabs

| Sub-Tab | View |
|---|---|
| **By Entity** | Emissions grouped by organizational entity (store, facility, etc.) |
| **By Source Type** | Emissions grouped by emission source category |
| **By Activity** | Emissions at the individual activity record level |

#### Scope Filters

Use the **S1**, **S2**, and **S3** buttons to filter the table to show only the selected scope(s).

#### Table Columns

| Column | Description |
|---|---|
| Entities | Name of the organizational entity |
| Scope | Scope 1, Scope 2, or Scope 3 (with GHG Protocol category) |
| tCO₂e | Calculated emissions for this entity/scope combination |
| Records | Number of activity records for this row |
| Category | Emission source category (e.g., Stationary Combustion > Natural Gas) |

Click any row to drill into the individual activity records for that entity and scope.

---

### Audit Trail and Traceability Tab

![Inventory detail page — Audit Trail and Traceability tab](screenshots/10-detail-audit-tab.png)

This tab provides documentation for external auditor verification. Every emission record is traceable back to its source data, emission factor, and calculation methodology.

#### Audit-Ready Status

A status banner at the top indicates whether all records have complete lineage documentation:

> *"Audit-Ready Status: All emission records in this inventory have complete lineage documentation including inputs, conversions, EF source, boundary decisions, and calculation steps."*

#### Emission Factor Sources Table

Lists all emission factor databases used in this inventory:

| Column | Description |
|---|---|
| Source | Name of the EF database (e.g., UK DESZN (ex-DEFRA), EPAEFHub) |
| Version | Publication year of the EF database version used |
| Categories covered | Which emission source categories use this EF source |
| Records using | Number of activity records that reference this EF source |

#### Calculation Methods Table

Lists the calculation methodologies applied:

| Column | Description |
|---|---|
| Method | Name of the calculation approach (e.g., Activity-based) |
| Description | Plain-language description (e.g., Activity × Emission Factor (measured data)) |
| Records | Number of records calculated using this method |
| % Coverage | Percentage of all records covered by this method |

---

### EF Selection & Review Tab

![Inventory detail page — EF Selection & Review tab](screenshots/11-detail-ef-review-tab.png)

This tab is used to review and verify emission factor assignments across the inventory.

#### Summary KPIs

Three tiles at the top of the tab provide a quick status overview:

| KPI | Description |
|---|---|
| **EF Coverage** | Percentage of records that have an emission factor assigned (e.g., 100.0%) |
| **Avg Specificity Score** | Average specificity of the assigned emission factors (higher = more precise) |
| **Total Activities** | Total number of distinct activity records in the inventory |

#### Review Table

The same **By Entity / By Source Type / By Activity** sub-tabs and **S1 / S2 / S3** scope filters from the Entities and Activities Details tab are available here. The table layout is identical, but the focus is on verifying that each record has an appropriate emission factor assigned.

Use this tab to identify any records with missing or low-specificity emission factors before finalizing the inventory.

---

## Appendix: Key Terms

| Term | Definition |
|---|---|
| **tCO₂e** | Tonnes of CO₂ equivalent — the standard unit for expressing GHG emissions |
| **Scope 1** | Direct emissions from sources owned or controlled by the organization (e.g., natural gas combustion in owned boilers) |
| **Scope 2** | Indirect emissions from purchased electricity, steam, heating, or cooling |
| **Scope 3** | All other indirect emissions in the value chain (upstream and downstream) |
| **GWP** | Global Warming Potential — a factor used to convert non-CO₂ gases to CO₂ equivalent. AR6 is the latest IPCC assessment report version |
| **Emission Factor (EF)** | A coefficient that converts an activity quantity (e.g., therms of natural gas) into a CO₂e emission quantity |
| **Consolidation method** | The approach used to determine which entities' emissions are included (OperationalControl, Financial Control, or Equity Share) |
| **Draft** | Inventory status indicating it has not been finalized or locked |
| **Locked** | Inventory status indicating it has been finalized and is no longer editable |
| **Data quality score** | A 0–100 score reflecting the completeness and specificity of emission factor assignments across all records in the inventory |
| **Specificity score** | A measure of how closely matched an emission factor is to the actual activity (higher specificity = more accurate calculation) |

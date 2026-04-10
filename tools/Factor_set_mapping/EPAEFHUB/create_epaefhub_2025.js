const fs = require("fs");
const path = require("path");

const SCRIPT_DIR = __dirname;
const REPO_ROOT = path.resolve(SCRIPT_DIR, "..", "..", "..");
const SOURCE_CSV = "c:\\Users\\jdininger\\Downloads\\ghg-emission-factors-hub-2025.csv";
const OUTPUT_CSV = path.join(SCRIPT_DIR, "output", "EPAEFHUB_2025.csv");
const STATIONARY_REFERENCE_CSV = path.join(
  SCRIPT_DIR,
  "output",
  "epa_efhub_2025_stationary_combustion.csv",
);
const DATA_ASSET_CSV = path.join(REPO_ROOT, "reference_documentation", "Copy of Data Asset list with levels.csv");

const OUTPUT_COLUMNS = [
  "ID",
  "Scope",
  "Level 1",
  "Level 2",
  "Level 3",
  "Level 4",
  "Column Text",
  "UOM (Simple)",
  "GHG/Unit",
  "GHG Conversion Factor 2025",
  "fuel_combustion_lifecycle",
  "Activity Name",
  "decision_point_vehicle_type",
  "decision_point_heating_value_type",
  "decision_point_material",
  "decision_point_disposal_route",
  "decision_point_haul_length",
  "decision_point_cabin_class",
  "Country",
  "decision_point_homeworking",
  "decision_point_radiative_forcing",
  "Emission Factor Name",
  "Usage UOM",
  "decision_point_vehicle_sub_type",
  "platform_ef_source",
  "platform_ef_year",
  "EST",
  "da_level_0",
  "da_level_1",
  "da_level_2",
  "da_level_3",
  "decision_point_fuel_type",
  "business_entity_location_country",
  "lifecycle_coverage_profile",
];

const GWP_CH4 = 28;
const GWP_N2O = 265;
const LB_TO_KG = 0.453592;
const COUNTRY = "USA";
const PLATFORM_SOURCE = "EPAEFHUB";
const PLATFORM_YEAR = "2025";

const UOM_CODE_OVERRIDES = {
  mmBtu: "MMBtu",
  "short ton": "st",
  gallon: "gal",
  scf: "ft^3",
  "vehicle-mile": "mi",
  "passenger-mile": "mi",
  "short ton-mile": "st-mi",
  MWh: "MWh",
  kg: "kg",
};

const MOBILE_FUEL_MAP = {
  "aviation gasoline": ["Mobile Combustion-AviationGasoline", "Mobile Combustion", "AviationGasoline", "", ""],
  biodiesel: ["Mobile Combustion-Biodiesel", "Mobile Combustion", "Biodiesel", "", ""],
  "biodiesel (100%)": ["Mobile Combustion-Biodiesel", "Mobile Combustion", "Biodiesel", "", ""],
  "compressed natural gas (cng)": ["Mobile Combustion-CompressedNaturalGas", "Mobile Combustion", "CompressedNaturalGas", "", ""],
  cng: ["Mobile Combustion-CompressedNaturalGas", "Mobile Combustion", "CompressedNaturalGas", "", ""],
  diesel: ["Mobile Combustion-Diesel", "Mobile Combustion", "Diesel", "", ""],
  "diesel fuel": ["Mobile Combustion-Diesel", "Mobile Combustion", "Diesel", "", ""],
  "diesel equipment": ["Mobile Combustion-Diesel", "Mobile Combustion", "Diesel", "", ""],
  "diesel off-road trucks": ["Mobile Combustion-Diesel", "Mobile Combustion", "Diesel", "", ""],
  ethanol: ["Mobile Combustion-Biogasoline", "Mobile Combustion", "Biogasoline", "", ""],
  "ethanol (100%)": ["Mobile Combustion-Biogasoline", "Mobile Combustion", "Biogasoline", "", ""],
  gasoline: ["Mobile Combustion-Petrol", "Mobile Combustion", "Petrol", "", ""],
  "gasoline (2 stroke)": ["Mobile Combustion-Petrol", "Mobile Combustion", "Petrol", "", ""],
  "gasoline (4 stroke)": ["Mobile Combustion-Petrol", "Mobile Combustion", "Petrol", "", ""],
  "gasoline off-road trucks": ["Mobile Combustion-Petrol", "Mobile Combustion", "Petrol", "", ""],
  "jet fuel": ["Mobile Combustion-JetFuelA1", "Mobile Combustion", "JetFuelA1", "", ""],
  "kerosene-type jet fuel": ["Mobile Combustion-JetFuelA1", "Mobile Combustion", "JetFuelA1", "", ""],
  "liquefied natural gas (lng)": ["Mobile Combustion-NaturalGas", "Mobile Combustion", "NaturalGas", "", ""],
  lng: ["Mobile Combustion-NaturalGas", "Mobile Combustion", "NaturalGas", "", ""],
  "liquefied petroleum gases (lpg)": ["Mobile Combustion-LiquidPetroleumGas", "Mobile Combustion", "LiquidPetroleumGas", "", ""],
  lpg: ["Mobile Combustion-LiquidPetroleumGas", "Mobile Combustion", "LiquidPetroleumGas", "", ""],
  methanol: ["Mobile Combustion-Biogasoline", "Mobile Combustion", "Biogasoline", "", ""],
  "motor gasoline": ["Mobile Combustion-Petrol", "Mobile Combustion", "Petrol", "", ""],
  "residual fuel oil": ["Mobile Combustion-GasOil", "Mobile Combustion", "GasOil", "", ""],
};

const MOBILE_VEHICLE_TYPE_MAP = {
  "gasoline passenger cars": "Car",
  "passenger cars": "Car",
  "passenger car a": "Car",
  "gasoline light-duty trucks": "Van",
  "gasoline light-duty trucks (vans, pickup trucks, suvs)": "Van",
  "light-duty trucks": "Van",
  "light-duty truck b": "Van",
  "light-duty cars": "Car",
  "gasoline heavy-duty vehicles": "HGV",
  "medium- and heavy-duty vehicles": "HGV",
  "medium- and heavy-duty truck": "HGV",
  "medium- and heavy-duty truckc": "HGV",
  "medium-duty trucks": "HGV",
  "heavy-duty trucks": "HGV",
  "gasoline motorcycles": "Motorcycle",
  motorcycle: "Motorcycle",
  buses: "Bus",
  bus: "Bus",
  "ships and boats": "Ship",
  "waterborne craft": "Ship",
  locomotives: "Rail",
  rail: "Rail",
  "railroad equipment": "Rail",
  aircraft: "Aircraft",
};

const TABLE8_MODE_MAP = {
  "medium- and heavy-duty truck": ["Freight and Transportation-RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "HGV"],
  "medium- and heavy-duty truckc": ["Freight and Transportation-RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "HGV"],
  "passenger car a": ["Freight and Transportation-RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "Car"],
  "light-duty truck b": ["Freight and Transportation-RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "Van"],
  rail: ["Freight and Transportation-RailTransport", "Freight and Transportation", "RailTransport", "", "", "Rail"],
  "waterborne craft": ["Freight and Transportation-MarineTransport", "Freight and Transportation", "MarineTransport", "", "", "Ship"],
  aircraft: ["Freight and Transportation-AirTransport", "Freight and Transportation", "AirTransport", "", "", "Aircraft"],
};

const TABLE10_MODE_MAP = {
  "passenger car a": { est: "Person Travel-Automobile-Sedan", da: ["Person Travel", "Automobile", "Sedan", ""], vehicleType: "Car", vehicleSubType: "", haul: "", cabin: "", level2: "Passenger Car", level3: "", level4: "", activity: "Passenger Car" },
  "light-duty truck b": { est: "Person Travel-Automobile-Truck", da: ["Person Travel", "Automobile", "Truck", ""], vehicleType: "Van", vehicleSubType: "", haul: "", cabin: "", level2: "Light-Duty Truck", level3: "", level4: "", activity: "Light-Duty Truck" },
  motorcycle: { est: "Person Travel-Automobile-Motorcycle", da: ["Person Travel", "Automobile", "Motorcycle", ""], vehicleType: "Motorcycle", vehicleSubType: "", haul: "", cabin: "", level2: "Motorcycle", level3: "", level4: "", activity: "Motorcycle" },
  "intercity rail - northeast corridor c": { est: "Person Travel-Rail-NationalRail", da: ["Person Travel", "Rail", "NationalRail", ""], vehicleType: "Rail", vehicleSubType: "National Rail", haul: "", cabin: "", level2: "Intercity Rail", level3: "Northeast Corridor", level4: "", activity: "Intercity Rail - Northeast Corridor" },
  "intercity rail - other routes c": { est: "Person Travel-Rail-NationalRail", da: ["Person Travel", "Rail", "NationalRail", ""], vehicleType: "Rail", vehicleSubType: "National Rail", haul: "", cabin: "", level2: "Intercity Rail", level3: "Other Routes", level4: "", activity: "Intercity Rail - Other Routes" },
  "intercity rail - national average c": { est: "Person Travel-Rail-NationalRail", da: ["Person Travel", "Rail", "NationalRail", ""], vehicleType: "Rail", vehicleSubType: "National Rail", haul: "", cabin: "", level2: "Intercity Rail", level3: "National Average", level4: "", activity: "Intercity Rail - National Average" },
  "commuter rail d": { est: "Person Travel-Rail-NationalRail", da: ["Person Travel", "Rail", "NationalRail", ""], vehicleType: "Rail", vehicleSubType: "National Rail", haul: "", cabin: "", level2: "Commuter Rail", level3: "", level4: "", activity: "Commuter Rail" },
  "transit rail (i.e. subway, tram) e": { est: "Person Travel-Rail-LightRailAndTram", da: ["Person Travel", "Rail", "LightRailAndTram", ""], vehicleType: "Rail", vehicleSubType: "Light Rail", haul: "", cabin: "", level2: "Transit Rail (i.e. Subway, Tram)", level3: "", level4: "", activity: "Transit Rail" },
  bus: { est: "Person Travel-Bus-LocalBus", da: ["Person Travel", "Bus", "LocalBus", ""], vehicleType: "Bus", vehicleSubType: "Local bus", haul: "", cabin: "", level2: "Bus", level3: "", level4: "", activity: "Bus" },
  "air travel - short haul (< 300 miles)": { est: "Person Travel-Air-ShortHaul-AveragePassenger", da: ["Person Travel", "Air", "ShortHaul", "AveragePassenger"], vehicleType: "Aircraft", vehicleSubType: "", haul: "Short-haul", cabin: "Average passenger", level2: "Air Travel", level3: "Short Haul (< 300 miles)", level4: "", activity: "Air Travel" },
  "air travel - medium haul (>= 300 miles, < 2300 miles)": { est: "Person Travel-Air-MediumHaul-AveragePassenger", da: ["Person Travel", "Air", "MediumHaul", "AveragePassenger"], vehicleType: "Aircraft", vehicleSubType: "", haul: "Medium-haul", cabin: "Average passenger", level2: "Air Travel", level3: "Medium Haul (>= 300 miles, < 2300 miles)", level4: "", activity: "Air Travel" },
  "air travel - long haul (>= 2300 miles)": { est: "Person Travel-Air-LongHaul-AveragePassenger", da: ["Person Travel", "Air", "LongHaul", "AveragePassenger"], vehicleType: "Aircraft", vehicleSubType: "", haul: "Long-haul", cabin: "Average passenger", level2: "Air Travel", level3: "Long Haul (>= 2300 miles)", level4: "", activity: "Air Travel" },
};

const WASTE_CATEGORY_MAP = {
  "aluminum cans": "Metals",
  "aluminum ingot": "Metals",
  "steel cans": "Metals",
  "copper wire": "Metals",
  "mixed metals": "Metals",
  "structural steel": "Metals",
  glass: "Glass",
  hdpe: "Plastics",
  ldpe: "Plastics",
  pet: "Plastics",
  lldpe: "Plastics",
  pp: "Plastics",
  ps: "Plastics",
  pvc: "Plastics",
  pla: "Plastics",
  "mixed plastics": "Plastics",
  carpet: "Plastics",
  "vinyl flooring": "Plastics",
  tires: "Plastics",
  "corrugated containers": "Cardboard",
  "magazines/third-class mail": "Paper",
  newspaper: "Paper",
  "office paper": "Paper",
  phonebooks: "Paper",
  textbooks: "Paper",
  "mixed paper (general)": "Paper",
  "mixed paper (primarily residential)": "Paper",
  "mixed paper (primarily from offices)": "Paper",
  "dimensional lumber": "Wood",
  "medium-density fiberboard": "Wood",
  "wood flooring": "Wood",
  "food waste (non-meat)": "Organics",
  "food waste (meat only)": "Organics",
  beef: "Organics",
  poultry: "Organics",
  grains: "Organics",
  bread: "Organics",
  "fruits and vegetables": "Organics",
  "dairy products": "Organics",
  "yard trimmings": "Organics",
  grass: "Organics",
  leaves: "Organics",
  branches: "Organics",
  "food waste": "Organics",
  "mixed organics": "Organics",
  "mixed msw": "MixedMunicipalSolidWaste",
  "mixed recyclables": "MixedRecyclables",
  "desktop cpus": "ElectricalItems",
  "portable electronic devices": "ElectricalItems",
  "flat-panel displays": "ElectricalItems",
  "crt displays": "ElectricalItems",
  "electronic peripherals": "ElectricalItems",
  "hard-copy devices": "ElectricalItems",
  "mixed electronics": "ElectricalItems",
  "clay bricks": "ConstructionMaterialInert",
  concrete: "ConstructionMaterialInert",
  "fly ash": "ConstructionMaterialInert",
  "asphalt concrete": "ConstructionMaterialInert",
  "asphalt shingles": "ConstructionMaterialInert",
  drywall: "ConstructionMaterialInert",
  "fiberglass insulation": "ConstructionMaterialInert",
};

const WASTE_ROUTE_MAP = {
  RecycledA: ["Recycled", "Recycled"],
  LandfilledB: ["Landfilled", "Landfill"],
  CombustedC: ["Combusted", "WasteToEnergy"],
  CompostedD: ["Composted", "Composted"],
  "Anaerobically Digested (Dry Digestate with Curing)": ["Anaerobically Digested (Dry Digestate with Curing)", "AnaerobicDigestion"],
  "Anaerobically Digested (Wet Digestate with Curing)": ["Anaerobically Digested (Wet  Digestate with Curing)", "AnaerobicDigestion"],
};

const TABLE11_SPECIAL_REFRIGERANT_MAP = {
  "carbon dioxide": ["Major Greenhouse Gases", "CO2"],
  methane: ["Major Greenhouse Gases", "CH4"],
  "nitrous oxide": ["Major Greenhouse Gases", "N2O"],
  "sulfur hexafluoride": ["Fully fluorinated species", "Sulfur hexafluoride"],
  "nitrogen trifluoride": ["Fully fluorinated species", "Nitrogen trifluoride"],
  "pfc-318": ["Fully fluorinated species", "PFC-C-318"],
  "pfc-91-18": ["Fully fluorinated species", "PFC-9-1-18"],
};

const VERTEX_TABLE5_VEHICLES = new Set([
  "agricultural equipment",
  "aircraft",
  "airport equipment",
  "construction/mining equipment",
  "industrial/commercial equipment",
  "lawn and garden equipment",
  "locomotives",
  "logging equipment",
  "railroad equipment",
  "recreational equipment",
  "ships and boats",
]);

function cleanText(value) {
  if (value === undefined || value === null) return "";
  return String(value).replace(/\u00a0/g, " ").replace(/\r/g, " ").replace(/\n/g, " ").replace(/\s+/g, " ").trim().replace(/^"|"$/g, "");
}

function cleanNumber(value) {
  const text = cleanText(value);
  if (!text) return null;
  const upper = text.toUpperCase();
  if (upper === "NA" || upper === "N/A") return null;
  const num = Number(text.replace(/,/g, "").replace(/%/g, ""));
  return Number.isFinite(num) ? num : null;
}

function formatFactor(value) {
  return value.toFixed(5);
}

function safeCell(row, index) {
  return index < row.length ? row[index] : "";
}

function normalizeIdPart(value) {
  return cleanText(value).replace(/[^A-Za-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "row";
}

function stripTrailingFootnote(value) {
  return cleanText(value).replace(/\s+[A-E]$/, "").replace(/([A-Za-z])[A-E]$/, "$1");
}

function buildId(scopeNum, tableNum, identifier, uom, seq = 1) {
  return `${scopeNum}_T${tableNum}_${normalizeIdPart(identifier)}_${normalizeIdPart(uom)}_${seq}`;
}

function buildEmissionFactorName(level1, level2, level3, level4 = "") {
  const parts = ["EPAEFHub", "2025"];
  if (level1 === "Fuels") {
    if (level2 === "Biomass Fuels - Kraft Pulping Liquor, by Wood Furnish") {
      parts.push("Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish");
    } else {
      parts.push(level2);
    }
    if (cleanText(level3)) parts.push(level3);
  } else if (level1 === "Mobile Combustion") {
    parts.push("Mobile Combustion");
    if (cleanText(level2)) parts.push(level2);
    if (cleanText(level3)) parts.push(level3);
  } else if (level1 === "Waste") {
    parts.push("Waste Disposal");
    if (cleanText(level3)) parts.push(level3);
    if (cleanText(level4)) parts.push(level4);
  } else if (level1 === "Freight and Transportation") {
    parts.push("Freight Transport");
    if (cleanText(level3)) parts.push(level3);
  } else if (level1 === "Person Travel") {
    parts.push("Personal Transport");
    if (level2 === "Air Travel" || level2 === "Intercity Rail") {
      parts.push(level2);
      if (cleanText(level3)) parts.push(level3);
    } else if (cleanText(level2)) {
      parts.push(level2);
    } else if (cleanText(level3)) {
      parts.push(level3);
    }
  } else if (level1 === "Refrigerants and Fugitive Gases") {
    if (level2 === "Refrigerant Blends") {
      parts.push("Blended Refrigerants");
      if (cleanText(level3)) parts.push(level3);
    } else {
      parts.push("Refrigerants and Fugitive Gases");
      if (cleanText(level2)) parts.push(level2);
      if (cleanText(level3)) parts.push(level3);
    }
  } else if (level1 === "Electricity") {
    parts.push("Electricity");
    if (cleanText(level2)) parts.push(level2);
    if (cleanText(level3)) parts.push(level3);
  } else if (level1 === "Steam and Heat") {
    parts.push("Steam & Heat");
    if (cleanText(level2)) parts.push(level2);
  } else {
    [level1, level2, level3, level4].map(cleanText).filter(Boolean).forEach((part) => parts.push(part));
  }
  return parts.filter((part) => cleanText(part)).join(" - ");
}

function resolveUomCode(label) {
  if (UOM_CODE_OVERRIDES[label]) return UOM_CODE_OVERRIDES[label];
  return "";
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === "\"") {
        if (text[i + 1] === "\"") {
          field += "\"";
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }
    if (ch === "\"") {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else if (ch !== "\r") {
      field += ch;
    }
  }
  if (field.length || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

function loadRows(filePath) {
  return parseCsv(fs.readFileSync(filePath, "utf8"));
}

function findTableStarts(rows) {
  const starts = {};
  const regex = /^Table\s+(\d+)$/i;
  rows.forEach((row, index) => {
    const marker = cleanText(safeCell(row, 1));
    const match = marker.match(regex);
    if (match && starts[match[1]] === undefined) {
      starts[match[1]] = index;
    }
  });
  return starts;
}

function sliceTable(rows, starts, tableNum) {
  const start = starts[String(tableNum)];
  const later = Object.entries(starts).filter(([num]) => Number(num) > tableNum).map(([, index]) => index);
  const end = later.length ? Math.min(...later) : rows.length;
  return rows.slice(start, end);
}

function loadStationaryMapping(filePath) {
  const rows = loadRows(filePath);
  const lookup = {};
  for (let i = 1; i < rows.length; i += 1) {
    const row = rows[i];
    const fuel = cleanText(safeCell(row, 3));
    const est = cleanText(safeCell(row, 12));
    if (!fuel || !est) continue;
    const parts = est.split("-");
    const da0 = parts[0] || "";
    const da1 = parts[1] || "";
    const da2 = parts[2] || "";
    const da3 = parts[3] || "";
    lookup[fuel.toLowerCase()] = [est, da0, da1, da2, da3];
  }
  return lookup;
}

function loadBlendLookup(filePath) {
  const rows = loadRows(filePath);
  const lookup = {};
  for (let i = 1; i < rows.length; i += 1) {
    const row = rows[i];
    if (cleanText(safeCell(row, 0)) !== "Refrigerants and Fugitive Gases") continue;
    if (cleanText(safeCell(row, 1)) !== "Refrigerant Blends") continue;
    const value = cleanText(safeCell(row, 2));
    if (!value.includes("_")) continue;
    let taxonomyName = value.replace(/^_+/, "");
    if (taxonomyName === "R-407D") taxonomyName = "R407D";
    lookup[value.split("_").pop().toLowerCase()] = taxonomyName;
  }
  return lookup;
}

function co2eFromKgG(co2Kg, ch4G, n2oG) {
  let total = 0;
  if (co2Kg !== null) total += co2Kg;
  if (ch4G !== null) total += (ch4G / 1000) * GWP_CH4;
  if (n2oG !== null) total += (n2oG / 1000) * GWP_N2O;
  return total;
}

function co2eFromLb(co2Lb, ch4Lb, n2oLb) {
  let total = 0;
  if (co2Lb !== null) total += co2Lb * LB_TO_KG;
  if (ch4Lb !== null) total += ch4Lb * LB_TO_KG * GWP_CH4;
  if (n2oLb !== null) total += n2oLb * LB_TO_KG * GWP_N2O;
  return total;
}

function makeRow(opts) {
  const efName = buildEmissionFactorName(opts.level1, opts.level2, opts.level3, opts.level4);
  return {
    ID: opts.rowId,
    Scope: opts.scope,
    "Level 1": opts.level1,
    "Level 2": opts.level2,
    "Level 3": opts.level3,
    "Level 4": opts.level4,
    "Column Text": opts.columnText || "",
    "UOM (Simple)": opts.uom,
    "GHG/Unit": "kg CO2e",
    "GHG Conversion Factor 2025": formatFactor(opts.factor),
    fuel_combustion_lifecycle: opts.lifecycle || "",
    "Activity Name": opts.activityName,
    decision_point_vehicle_type: opts.vehicleType || "",
    decision_point_heating_value_type: opts.heatingValueType || "",
    decision_point_material: opts.material || "",
    decision_point_disposal_route: opts.disposalRoute || "",
    decision_point_haul_length: opts.haulLength || "",
    decision_point_cabin_class: opts.cabinClass || "",
    Country: COUNTRY,
    decision_point_homeworking: "",
    decision_point_radiative_forcing: "",
    "Emission Factor Name": efName,
    "Usage UOM": resolveUomCode(opts.uom),
    decision_point_vehicle_sub_type: opts.vehicleSubType || "",
    platform_ef_source: PLATFORM_SOURCE,
    platform_ef_year: PLATFORM_YEAR,
    EST: opts.est,
    da_level_0: opts.da[0],
    da_level_1: opts.da[1],
    da_level_2: opts.da[2],
    da_level_3: opts.da[3],
    decision_point_fuel_type: "",
    business_entity_location_country: COUNTRY,
    lifecycle_coverage_profile: opts.lifecycleCoverageProfile || "",
  };
}

function parseStationaryRows(tableRows, mapping) {
  const output = [];
  let currentCategory = "";
  let currentUnit = "";
  for (const row of tableRows) {
    const fuel = cleanText(safeCell(row, 2));
    const header = cleanText(safeCell(row, 3));
    if (fuel === "Source:" || fuel === "Notes:") break;
    if (!fuel && !header) continue;
    const headerLower = header.toLowerCase();
    if (!fuel && headerLower.includes("per mmbtu")) {
      if (headerLower.includes("short ton")) currentUnit = "short ton";
      else if (headerLower.includes("scf")) currentUnit = "scf";
      else if (headerLower.includes("gallon")) currentUnit = "gallon";
      else currentUnit = "";
      continue;
    }
    const numericCells = [];
    for (let i = 3; i < 10; i += 1) numericCells.push(cleanNumber(safeCell(row, i)));
    if (fuel && numericCells.every((value) => value === null)) {
      currentCategory = fuel;
      continue;
    }
    if (!fuel || fuel.toLowerCase() === "fuel type" || !currentCategory) continue;
    const station = mapping[fuel.toLowerCase()];
    if (!station) throw new Error(`Missing stationary mapping for ${fuel}`);
    const [est, da0, da1, da2, da3] = station;
    const co2Mmbtu = cleanNumber(safeCell(row, 4));
    const ch4Mmbtu = cleanNumber(safeCell(row, 5));
    const n2oMmbtu = cleanNumber(safeCell(row, 6));
    const co2Unit = cleanNumber(safeCell(row, 7));
    const ch4Unit = cleanNumber(safeCell(row, 8));
    const n2oUnit = cleanNumber(safeCell(row, 9));
    output.push(makeRow({
      rowId: buildId(1, 1, fuel, "mmBtu"),
      scope: "Scope 1",
      level1: "Fuels",
      level2: currentCategory,
      level3: fuel,
      level4: "",
      uom: "mmBtu",
      factor: co2eFromKgG(co2Mmbtu, ch4Mmbtu, n2oMmbtu),
      activityName: fuel,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      heatingValueType: "HHV",
    }));
    if (co2Unit !== null && currentUnit) {
      output.push(makeRow({
        rowId: buildId(1, 1, fuel, currentUnit),
        scope: "Scope 1",
        level1: "Fuels",
        level2: currentCategory,
        level3: fuel,
        level4: "",
        uom: currentUnit,
        factor: co2eFromKgG(co2Unit, ch4Unit, n2oUnit),
        activityName: fuel,
        est,
        da: [da0, da1, da2, da3],
        lifecycle: "TTW",
        heatingValueType: "HHV",
      }));
    }
  }
  return output;
}

function parseTable2Rows(tableRows) {
  const output = [];
  for (const row of tableRows) {
    const fuel = cleanText(safeCell(row, 2));
    if (fuel === "Source:" || fuel === "Notes:") break;
    if (!fuel || fuel.toLowerCase() === "fuel type") continue;
    const co2 = cleanNumber(safeCell(row, 3));
    const unit = cleanText(safeCell(row, 4));
    if (co2 === null || !unit) continue;
    const [est, da0, da1, da2, da3] = MOBILE_FUEL_MAP[fuel.toLowerCase()];
    output.push(makeRow({
      rowId: buildId(1, 2, fuel, unit),
      scope: "Scope 1",
      level1: "Mobile Combustion",
      level2: fuel,
      level3: "",
      level4: "",
      uom: unit,
      factor: co2,
      activityName: fuel,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      heatingValueType: "HHV",
    }));
  }
  return output;
}

function parseTable3Rows(tableRows) {
  const output = [];
  let currentVehicle = "";
  let currentVehicleBase = "";
  for (const row of tableRows) {
    const vehicle = cleanText(safeCell(row, 2));
    const year = cleanText(safeCell(row, 3));
    if (vehicle === "Source:" || vehicle === "Notes:") break;
    if (vehicle.toLowerCase() === "vehicle type") continue;
    if (vehicle) {
      if (vehicle.startsWith("(") && currentVehicleBase) currentVehicle = `${currentVehicleBase} ${vehicle}`;
      else {
        currentVehicle = vehicle;
        currentVehicleBase = vehicle;
      }
    }
    if (!currentVehicle || !year) continue;
    const ch4 = cleanNumber(safeCell(row, 4));
    const n2o = cleanNumber(safeCell(row, 5));
    if (ch4 === null && n2o === null) continue;
    const [est, da0, da1, da2, da3] = MOBILE_FUEL_MAP["motor gasoline"];
    output.push(makeRow({
      rowId: buildId(1, 3, `${currentVehicle}_${year}`, "vehicle-mile"),
      scope: "Scope 1",
      level1: "Mobile Combustion",
      level2: currentVehicle,
      level3: year,
      level4: "",
      uom: "vehicle-mile",
      factor: co2eFromKgG(null, ch4, n2o),
      activityName: currentVehicle,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      vehicleType: MOBILE_VEHICLE_TYPE_MAP[currentVehicle.toLowerCase()] || "",
      heatingValueType: "HHV",
    }));
  }
  return output;
}

function parseTable4Rows(tableRows) {
  const output = [];
  let currentVehicle = "";
  let currentFuel = "";
  for (const row of tableRows) {
    const vehicle = cleanText(safeCell(row, 2));
    const fuel = cleanText(safeCell(row, 3));
    const year = cleanText(safeCell(row, 4));
    if (vehicle === "Source:" || vehicle === "Notes:") break;
    if (vehicle.toLowerCase() === "vehicle type") continue;
    if (vehicle) currentVehicle = stripTrailingFootnote(vehicle);
    if (fuel) currentFuel = fuel;
    if (!currentVehicle || !currentFuel) continue;
    const ch4 = cleanNumber(safeCell(row, 5));
    const n2o = cleanNumber(safeCell(row, 6));
    if (ch4 === null && n2o === null) continue;
    const [est, da0, da1, da2, da3] = MOBILE_FUEL_MAP[currentFuel.toLowerCase()];
    output.push(makeRow({
      rowId: buildId(1, 4, `${currentVehicle}_${currentFuel}_${year || "all"}`, "vehicle-mile"),
      scope: "Scope 1",
      level1: "Mobile Combustion",
      level2: currentVehicle,
      level3: year ? `${currentFuel} - ${year}` : currentFuel,
      level4: "",
      uom: "vehicle-mile",
      factor: co2eFromKgG(null, ch4, n2o),
      activityName: currentVehicle,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      vehicleType: MOBILE_VEHICLE_TYPE_MAP[currentVehicle.toLowerCase()] || "",
      heatingValueType: "HHV",
    }));
  }
  return output;
}

function parseTable5Rows(tableRows) {
  const output = [];
  let currentVehicle = "";
  for (const row of tableRows) {
    const vehicle = cleanText(safeCell(row, 2));
    const fuel = cleanText(safeCell(row, 3));
    if (vehicle === "Source:" || vehicle === "Notes:") break;
    if (vehicle.toLowerCase() === "vehicle type") continue;
    if (vehicle) currentVehicle = stripTrailingFootnote(vehicle);
    if (!currentVehicle || !fuel) continue;
    if (!VERTEX_TABLE5_VEHICLES.has(currentVehicle.toLowerCase())) continue;
    const ch4 = cleanNumber(safeCell(row, 4));
    const n2o = cleanNumber(safeCell(row, 5));
    if (ch4 === null && n2o === null) continue;
    const [est, da0, da1, da2, da3] = MOBILE_FUEL_MAP[fuel.toLowerCase()];
    output.push(makeRow({
      rowId: buildId(1, 5, `${currentVehicle}_${fuel}`, "gallon"),
      scope: "Scope 1",
      level1: "Mobile Combustion",
      level2: currentVehicle,
      level3: fuel,
      level4: "",
      uom: "gallon",
      factor: co2eFromKgG(null, ch4, n2o),
      activityName: currentVehicle,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      vehicleType: MOBILE_VEHICLE_TYPE_MAP[currentVehicle.toLowerCase()] || "",
      heatingValueType: "HHV",
    }));
  }
  return output;
}

function parseTable6Rows(tableRows) {
  const output = [];
  for (const row of tableRows) {
    const acronym = cleanText(safeCell(row, 2));
    const name = cleanText(safeCell(row, 3));
    if (acronym === "Source:" || acronym === "Notes:") break;
    if (!acronym || !name || acronym.toLowerCase() === "egrid subregion acronym") continue;
    const co2 = cleanNumber(safeCell(row, 4));
    const ch4 = cleanNumber(safeCell(row, 5));
    const n2o = cleanNumber(safeCell(row, 6));
    if (co2 === null && ch4 === null && n2o === null) continue;
    output.push(makeRow({
      rowId: buildId(2, 6, acronym, "MWh"),
      scope: "Scope 2",
      level1: "Electricity",
      level2: "eGRID Subregion",
      level3: `${acronym} - ${name}`,
      level4: "",
      uom: "MWh",
      factor: co2eFromLb(co2, ch4, n2o),
      activityName: `Electricity - ${acronym}`,
      est: "OffSitePurchasedPower-ElectricPower",
      da: ["OffSitePurchasedPower", "ElectricPower", "", ""],
      lifecycleCoverageProfile: "StandardOnly",
    }));
  }
  return output;
}

function parseTable7Rows(tableRows) {
  const output = [];
  for (const row of tableRows) {
    const label = cleanText(safeCell(row, 2));
    if (label === "Notes:") break;
    if (label !== "Steam and Heat") continue;
    const co2 = cleanNumber(safeCell(row, 3));
    const ch4 = cleanNumber(safeCell(row, 4));
    const n2o = cleanNumber(safeCell(row, 5));
    if (co2 === null) continue;
    const factor = co2eFromKgG(co2, ch4, n2o);
    output.push(makeRow({
      rowId: buildId(2, 7, "steam", "mmBtu"),
      scope: "Scope 2",
      level1: "Steam and Heat",
      level2: "Steam",
      level3: "",
      level4: "",
      uom: "mmBtu",
      factor,
      activityName: "Steam",
      est: "OffSitePurchasedPower-Steam",
      da: ["OffSitePurchasedPower", "Steam", "", ""],
      lifecycleCoverageProfile: "StandardOnly",
    }));
    output.push(makeRow({
      rowId: buildId(2, 7, "district_heating", "mmBtu"),
      scope: "Scope 2",
      level1: "Steam and Heat",
      level2: "District heating",
      level3: "",
      level4: "",
      uom: "mmBtu",
      factor,
      activityName: "District heating",
      est: "OffSitePurchasedPower-DistrictHeating",
      da: ["OffSitePurchasedPower", "DistrictHeating", "", ""],
      lifecycleCoverageProfile: "StandardOnly",
    }));
  }
  return output;
}

function parseTable8Rows(tableRows) {
  const output = [];
  const level2Labels = { RoadTransport: "Road Transport", RailTransport: "Rail Transport", MarineTransport: "Marine Transport", AirTransport: "Air Transport" };
  for (const row of tableRows) {
    const vehicle = cleanText(safeCell(row, 2));
    if (vehicle === "Source:" || vehicle === "Notes:") break;
    if (!vehicle || vehicle.toLowerCase() === "vehicle type") continue;
    const co2 = cleanNumber(safeCell(row, 3));
    const ch4 = cleanNumber(safeCell(row, 4));
    const n2o = cleanNumber(safeCell(row, 5));
    const unit = cleanText(safeCell(row, 6));
    if (!unit || (co2 === null && ch4 === null && n2o === null)) continue;
    if (vehicle.toLowerCase() === "medium- and heavy-duty truck" && unit === "vehicle-mile") continue;
    const [est, da0, da1, da2, da3, vehicleType] = TABLE8_MODE_MAP[vehicle.toLowerCase()];
    const vehicleLabel = stripTrailingFootnote(vehicle);
    output.push(makeRow({
      rowId: buildId(3, 8, vehicle, unit),
      scope: "Scope 3",
      level1: "Freight and Transportation",
      level2: level2Labels[da1] || da1,
      level3: vehicleLabel,
      level4: "",
      uom: unit,
      factor: co2eFromKgG(co2, ch4, n2o),
      activityName: vehicleLabel,
      est,
      da: [da0, da1, da2, da3],
      lifecycle: "TTW",
      vehicleType,
    }));
  }
  return output;
}

function parseTable9Rows(tableRows) {
  const output = [];
  let headers = [];
  for (const row of tableRows) {
    const material = cleanText(safeCell(row, 2));
    if (material === "Source:") break;
    if (material.toLowerCase() === "material") {
      headers = [];
      for (let i = 3; i < 9; i += 1) headers.push(cleanText(safeCell(row, i)));
      continue;
    }
    if (!material || !headers.length) continue;
    const materialCategory = WASTE_CATEGORY_MAP[material.toLowerCase()] || "MixedMunicipalSolidWaste";
    const displayLevel2 = materialCategory
      .replace("MixedMunicipalSolidWaste", "Mixed MSW")
      .replace("MixedRecyclables", "Mixed Recyclables")
      .replace("ConstructionMaterialInert", "Construction Materials")
      .replace("ElectricalItems", "Electrical Items");
    headers.forEach((header, index) => {
      const value = cleanNumber(safeCell(row, index + 3));
      if (value === null) return;
      const [level4, disposalRoute] = WASTE_ROUTE_MAP[header];
      output.push(makeRow({
        rowId: buildId(3, 9, `${material}_${disposalRoute}`, "short_ton"),
        scope: "Scope 3",
        level1: "Waste",
        level2: displayLevel2,
        level3: material,
        level4,
        uom: "short ton",
        factor: value * 1000,
        activityName: material,
        est: `Waste-${materialCategory}-${disposalRoute}`,
        da: ["Waste", materialCategory, disposalRoute, ""],
        material,
        disposalRoute,
      }));
    });
  }
  return output;
}

function parseTable10Rows(tableRows) {
  const output = [];
  for (const row of tableRows) {
    const vehicle = cleanText(safeCell(row, 2));
    if (vehicle === "Source:" || vehicle === "Notes:") break;
    if (!vehicle || vehicle.toLowerCase() === "vehicle type") continue;
    const co2 = cleanNumber(safeCell(row, 3));
    const ch4 = cleanNumber(safeCell(row, 4));
    const n2o = cleanNumber(safeCell(row, 5));
    const unit = cleanText(safeCell(row, 6));
    if (!unit || (co2 === null && ch4 === null && n2o === null)) continue;
    const meta = TABLE10_MODE_MAP[vehicle.toLowerCase()];
    output.push(makeRow({
      rowId: buildId(3, 10, vehicle, unit),
      scope: "Scope 3",
      level1: "Person Travel",
      level2: meta.level2,
      level3: meta.level3,
      level4: meta.level4,
      uom: unit,
      factor: co2eFromKgG(co2, ch4, n2o),
      activityName: meta.activity,
      est: meta.est,
      da: meta.da,
      lifecycle: "TTW",
      vehicleType: meta.vehicleType,
      haulLength: meta.haul,
      cabinClass: meta.cabin,
      vehicleSubType: meta.vehicleSubType,
    }));
  }
  return output;
}

function parseTable11Rows(tableRows) {
  const output = [];
  for (const row of tableRows) {
    const designation = cleanText(safeCell(row, 2));
    if (designation === "Source:") break;
    if (!designation || designation.toLowerCase().startsWith("industrial designation")) continue;
    const gwp = cleanNumber(safeCell(row, 4));
    if (gwp === null) continue;
    const key = designation.toLowerCase();
    let category;
    let taxonomyName;
    if (TABLE11_SPECIAL_REFRIGERANT_MAP[key]) {
      [category, taxonomyName] = TABLE11_SPECIAL_REFRIGERANT_MAP[key];
    } else if (designation.startsWith("HFC-")) {
      category = "Hydrofluorocarbons";
      taxonomyName = designation;
    } else if (designation.startsWith("PFC-")) {
      category = "Fully fluorinated species";
      taxonomyName = designation;
    } else {
      category = "Hydrofluorocarbons";
      taxonomyName = designation;
    }
    output.push(makeRow({
      rowId: buildId(1, 11, designation, "kg"),
      scope: "Scope 1",
      level1: "Refrigerants and Fugitive Gases",
      level2: category,
      level3: designation,
      level4: "",
      uom: "kg",
      factor: gwp,
      activityName: designation,
      est: `Refrigerants and Fugitive Gases-${category}-${taxonomyName}`,
      da: ["Refrigerants and Fugitive Gases", category, taxonomyName, ""],
    }));
  }
  return output;
}

function parseTable12Rows(tableRows, blendLookup) {
  const output = [];
  for (const row of tableRows) {
    const ashrae = cleanText(safeCell(row, 2));
    if (ashrae === "Source:") break;
    if (!ashrae || ashrae.toLowerCase() === "ashrae #") continue;
    const gwp = cleanNumber(safeCell(row, 3));
    if (gwp === null) continue;
    const taxonomyName = blendLookup[ashrae.toLowerCase()] || ashrae;
    output.push(makeRow({
      rowId: buildId(1, 12, ashrae, "kg"),
      scope: "Scope 1",
      level1: "Refrigerants and Fugitive Gases",
      level2: "Refrigerant Blends",
      level3: ashrae,
      level4: "",
      uom: "kg",
      factor: gwp,
      activityName: ashrae,
      est: `Refrigerants and Fugitive Gases-Refrigerant Blends-${taxonomyName}`,
      da: ["Refrigerants and Fugitive Gases", "Refrigerant Blends", taxonomyName, ""],
    }));
  }
  return output;
}

function escapeCsv(value) {
  const text = value === undefined || value === null ? "" : String(value);
  if (/[",\n\r]/.test(text)) return `"${text.replace(/"/g, "\"\"")}"`;
  return text;
}

function writeRows(filePath, rows) {
  const lines = [];
  lines.push(OUTPUT_COLUMNS.map(escapeCsv).join(","));
  rows.forEach((row) => {
    lines.push(OUTPUT_COLUMNS.map((column) => escapeCsv(row[column] || "")).join(","));
  });
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, lines.join("\r\n"), "utf8");
}

function main() {
  const rows = loadRows(SOURCE_CSV);
  const starts = findTableStarts(rows);
  const stationaryMapping = loadStationaryMapping(STATIONARY_REFERENCE_CSV);
  const blendLookup = loadBlendLookup(DATA_ASSET_CSV);

  const outputRows = [];
  outputRows.push(...parseStationaryRows(sliceTable(rows, starts, 1), stationaryMapping));
  outputRows.push(...parseTable5Rows(sliceTable(rows, starts, 5)));
  outputRows.push(...parseTable7Rows(sliceTable(rows, starts, 7)));
  outputRows.push(...parseTable8Rows(sliceTable(rows, starts, 8)));
  outputRows.push(...parseTable9Rows(sliceTable(rows, starts, 9)));
  outputRows.push(...parseTable10Rows(sliceTable(rows, starts, 10)));
  outputRows.push(...parseTable12Rows(sliceTable(rows, starts, 12), blendLookup));

  writeRows(OUTPUT_CSV, outputRows);
  console.log(`Wrote ${outputRows.length} rows to ${OUTPUT_CSV}`);
}

main();

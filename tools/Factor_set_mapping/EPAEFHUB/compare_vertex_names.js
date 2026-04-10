const fs = require("fs");
const path = require("path");

const SCRIPT_DIR = __dirname;
const OUTPUT_DIR = path.join(SCRIPT_DIR, "output");
const GENERATED_CSV = path.join(OUTPUT_DIR, "EPAEFHUB_2025.csv");
const VERTEX_REFERENCE = path.join(OUTPUT_DIR, "vertex_ef_names_reference.txt");
const DIFF_REPORT = path.join(OUTPUT_DIR, "vertex_name_diff_report.txt");

const vertexPages = [
  `EPAEFHub - 2025 - Waste Disposal - Corrugated Containers - Recycled
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Petroleum Products - Liquefied Petroleum Gases (LPG)
EPAEFHub - 2025 - Natural Gas - Natural Gas
EPAEFHub - 2025 - Waste Disposal - Food Waste - Landfilled
EPAEFHub - 2025 - Waste Disposal - Asphalt Concrete - Recycled
EPAEFHub - 2025 - Petroleum Products - Residual Fuel Oil No. 5
EPAEFHub - 2025 - Blended Refrigerants - R-407A
EPAEFHub - 2025 - Waste Disposal - PLA - Landfilled
EPAEFHub - 2025 - Waste Disposal - Mixed Electronics - Recycled
EPAEFHub - 2025 - Waste Disposal - Branches - Combusted
EPAEFHub - 2025 - Waste Disposal - Yard Trimmings - Landfilled
EPAEFHub - 2025 - Blended Refrigerants - R-401B
EPAEFHub - 2025 - Blended Refrigerants - R-401C
EPAEFHub - 2025 - Waste Disposal - Medium-density Fiberboard - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Plastics - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Organics - Composted
EPAEFHub - 2025 - Personal Transport - Air Travel - Medium Haul (>= 300 miles, < 2300 miles)
EPAEFHub - 2025 - Personal Transport - Intercity Rail - Other Routes
EPAEFHub - 2025 - Waste Disposal - Yard Trimmings - Composted
EPAEFHub - 2025 - Waste Disposal - Fruits and Vegetables - Combusted
EPAEFHub - 2025 - Petroleum Products - Natural Gasoline
EPAEFHub - 2025 - Waste Disposal - Food Waste (meat only) - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Mixed MSW - Landfilled
EPAEFHub - 2025 - Waste Disposal - LLDPE - Combusted
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - LPG
EPAEFHub - 2025 - Mobile Combustion - Railroad Equipment - Gasoline
EPAEFHub - 2025 - Waste Disposal - Office Paper - Combusted
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - LPG
EPAEFHub - 2025 - Petroleum Products - Distillate Fuel Oil No. 2
EPAEFHub - 2025 - Coal and Coke - Bituminous
EPAEFHub - 2025 - Waste Disposal - Steel Cans - Landfilled
EPAEFHub - 2025 - Waste Disposal - Dairy Products - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily residential) - Combusted
EPAEFHub - 2025 - Waste Disposal - PET - Recycled
EPAEFHub - 2025 - Waste Disposal - Leaves - Composted
EPAEFHub - 2025 - Waste Disposal - Mixed Metals - Landfilled
EPAEFHub - 2025 - Biomass Fuels - Liquid - Biodiesel (100%)
EPAEFHub - 2025 - Waste Disposal - Bread - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Poultry - Landfilled
EPAEFHub - 2025 - Waste Disposal - Branches - Landfilled
EPAEFHub - 2025 - Biomass Fuels - Solid - Solid Byproducts
EPAEFHub - 2025 - Freight Transport - Aircraft
EPAEFHub - 2025 - Waste Disposal - Fruits and Vegetables - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Coal and Coke - Lignite
EPAEFHub - 2025 - Waste Disposal - Newspaper - Combusted
EPAEFHub - 2025 - Waste Disposal - Grains - Composted
EPAEFHub - 2025 - Coal and Coke - Coal Coke
EPAEFHub - 2025 - Waste Disposal - LDPE - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-407B
EPAEFHub - 2025 - Waste Disposal - CRT Displays - Combusted
EPAEFHub - 2025 - Waste Disposal - Leaves - Combusted
EPAEFHub - 2025 - Waste Disposal - Aluminum Ingot - Combusted
EPAEFHub - 2025 - Mobile Combustion - Logging Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Waste Disposal - Fruits and Vegetables - Composted
EPAEFHub - 2025 - Waste Disposal - Poultry - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Biomass Fuels - Solid - Peat
EPAEFHub - 2025 - Coal and Coke - Mixed (Industrial Sector)
EPAEFHub - 2025 - Blended Refrigerants - R-434A
EPAEFHub - 2025 - Other Fuels - Gaseous - Coke Oven Gas
EPAEFHub - 2025 - Petroleum Products - Lubricants
EPAEFHub - 2025 - Waste Disposal - Leaves - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Petroleum Products - Distillate Fuel Oil No. 1
EPAEFHub - 2025 - Waste Disposal - Wood Flooring - Landfilled
EPAEFHub - 2025 - Personal Transport - Bus
EPAEFHub - 2025 - Waste Disposal - Structural Steel - Landfilled
EPAEFHub - 2025 - Petroleum Products - Kerosene-Type Jet Fuel
EPAEFHub - 2025 - Waste Disposal - Textbooks - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily from offices) - Recycled
EPAEFHub - 2025 - Waste Disposal - Beef - Composted
EPAEFHub - 2025 - Waste Disposal - Hard-copy Devices - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-410A
EPAEFHub - 2025 - Blended Refrigerants - R-408A
EPAEFHub - 2025 - Biomass Fuels - Liquid - Vegetable Oil
EPAEFHub - 2025 - Waste Disposal - Aluminum Ingot - Landfilled
EPAEFHub - 2025 - Waste Disposal - PS - Combusted
EPAEFHub - 2025 - Waste Disposal - PP - Recycled
EPAEFHub - 2025 - Waste Disposal - Newspaper - Recycled
EPAEFHub - 2025 - Petroleum Products - Ethane
EPAEFHub - 2025 - Personal Transport - Light-Duty Truck
EPAEFHub - 2025 - Petroleum Products - Distillate Fuel Oil No. 4
EPAEFHub - 2025 - Waste Disposal - Beef - Landfilled
EPAEFHub - 2025 - Waste Disposal - Desktop CPUs - Recycled
EPAEFHub - 2025 - Waste Disposal - Magazines/Third-class mail - Landfilled
EPAEFHub - 2025 - Personal Transport - Intercity Rail - National Average
EPAEFHub - 2025 - Other Fuels - Solid - Tires
EPAEFHub - 2025 - Mobile Combustion - Airport Equipment - Diesel
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily from offices) - Combusted
EPAEFHub - 2025 - Other Fuels - Solid - Plastics
EPAEFHub - 2025 - Waste Disposal - Vinyl Flooring - Landfilled
EPAEFHub - 2025 - Waste Disposal - Copper Wire - Combusted
EPAEFHub - 2025 - Biomass Fuels - Gaseous - Other Biomass Gases
EPAEFHub - 2025 - Waste Disposal - Grass - Combusted
EPAEFHub - 2025 - Waste Disposal - PET - Combusted
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Waste Disposal - Aluminum Cans - Landfilled
EPAEFHub - 2025 - Other Fuels - Gaseous - Fuel Gas
EPAEFHub - 2025 - Personal Transport - Passenger Car
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Petroleum Products - Heavy Gas Oils`,
  `EPAEFHub - 2025 - Coal and Coke - Mixed (Industrial Coking)
EPAEFHub - 2025 - Waste Disposal - Food Waste - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-404A
EPAEFHub - 2025 - Waste Disposal - Food Waste (non-meat) - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Blended Refrigerants - R-411A
EPAEFHub - 2025 - Mobile Combustion - Ships and Boats - Gasoline (2 stroke)
EPAEFHub - 2025 - Blended Refrigerants - R-410B
EPAEFHub - 2025 - Steam & Heat - Steam
EPAEFHub - 2025 - Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish - Straw
EPAEFHub - 2025 - Petroleum Products - Other Oil (>401 deg F)
EPAEFHub - 2025 - Waste Disposal - Tires - Recycled
EPAEFHub - 2025 - Waste Disposal - Aluminum Cans - Combusted
EPAEFHub - 2025 - Mobile Combustion - Aircraft - Jet Fuel
EPAEFHub - 2025 - Waste Disposal - Glass - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Electronics - Combusted
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Waste Disposal - Phonebooks - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-422A
EPAEFHub - 2025 - Mobile Combustion - Locomotives - Diesel
EPAEFHub - 2025 - Waste Disposal - Fly Ash - Landfilled
EPAEFHub - 2025 - Petroleum Products - Pentanes Plus
EPAEFHub - 2025 - Waste Disposal - Flat-panel Displays - Recycled
EPAEFHub - 2025 - Mobile Combustion - Logging Equipment - Diesel
EPAEFHub - 2025 - Waste Disposal - Magazines/Third-class mail - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily residential) - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Industrial/Commercial Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Waste Disposal - Glass - Landfilled
EPAEFHub - 2025 - Waste Disposal - Magazines/Third-class mail - Recycled
EPAEFHub - 2025 - Coal and Coke - Mixed (Commercial Sector)
EPAEFHub - 2025 - Mobile Combustion - Airport Equipment - LPG
EPAEFHub - 2025 - Waste Disposal - PP - Combusted
EPAEFHub - 2025 - Waste Disposal - Dairy Products - Composted
EPAEFHub - 2025 - Other Fuels - Gaseous - Propane Gas
EPAEFHub - 2025 - Waste Disposal - Tires - Landfilled
EPAEFHub - 2025 - Waste Disposal - Mixed Electronics - Landfilled
EPAEFHub - 2025 - Personal Transport - Air Travel - Long Haul (>= 2300 miles)
EPAEFHub - 2025 - Waste Disposal - HDPE - Combusted
EPAEFHub - 2025 - Waste Disposal - Food Waste (meat only) - Landfilled
EPAEFHub - 2025 - Waste Disposal - Medium-density Fiberboard - Landfilled
EPAEFHub - 2025 - Biomass Fuels - Liquid - Rendered Animal Fat
EPAEFHub - 2025 - Waste Disposal - Grass - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Mobile Combustion - Railroad Equipment - LPG
EPAEFHub - 2025 - Petroleum Products - Crude Oil
EPAEFHub - 2025 - Blended Refrigerants - R-409A
EPAEFHub - 2025 - Waste Disposal - Concrete - Landfilled
EPAEFHub - 2025 - Personal Transport - Intercity Rail - Northeast Corridor
EPAEFHub - 2025 - Petroleum Products - Ethylene
EPAEFHub - 2025 - Mobile Combustion - Recreational Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Petroleum Products - Residual Fuel Oil No. 6
EPAEFHub - 2025 - Waste Disposal - Office Paper - Recycled
EPAEFHub - 2025 - Waste Disposal - Copper Wire - Recycled
EPAEFHub - 2025 - Waste Disposal - LDPE - Landfilled
EPAEFHub - 2025 - Waste Disposal - HDPE - Recycled
EPAEFHub - 2025 - Waste Disposal - Beef - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Carpet - Landfilled
EPAEFHub - 2025 - Waste Disposal - Fly Ash - Recycled
EPAEFHub - 2025 - Waste Disposal - Corrugated Containers - Landfilled
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily residential) - Recycled
EPAEFHub - 2025 - Waste Disposal - Poultry - Composted
EPAEFHub - 2025 - Waste Disposal - Newspaper - Landfilled
EPAEFHub - 2025 - Other Fuels - Solid - Municipal Solid Waste
EPAEFHub - 2025 - Waste Disposal - PLA - Combusted
EPAEFHub - 2025 - Waste Disposal - Glass - Recycled
EPAEFHub - 2025 - Waste Disposal - Portable Electronic Devices - Recycled
EPAEFHub - 2025 - Blended Refrigerants - R-402B
EPAEFHub - 2025 - Waste Disposal - Grains - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Branches - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Coal and Coke - Anthracite
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - Diesel Equipment
EPAEFHub - 2025 - Waste Disposal - Mixed MSW - Combusted
EPAEFHub - 2025 - Waste Disposal - Corrugated Containers - Combusted
EPAEFHub - 2025 - Freight Transport - Waterborne Craft
EPAEFHub - 2025 - Mobile Combustion - Industrial/Commercial Equipment - LPG
EPAEFHub - 2025 - Petroleum Products - Asphalt and Road Oil
EPAEFHub - 2025 - Other Fuels - Solid - Petroleum Coke (Solid)
EPAEFHub - 2025 - Mobile Combustion - Industrial/Commercial Equipment - Diesel
EPAEFHub - 2025 - Waste Disposal - Desktop CPUs - Landfilled
EPAEFHub - 2025 - Waste Disposal - Office Paper - Landfilled
EPAEFHub - 2025 - Petroleum Products - Naphtha (<401 deg F)
EPAEFHub - 2025 - Waste Disposal - Mixed Recyclables - Recycled
EPAEFHub - 2025 - Personal Transport - Air Travel - Short Haul (< 300 miles)
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (primarily from offices) - Landfilled
EPAEFHub - 2025 - Waste Disposal - Portable Electronic Devices - Landfilled
EPAEFHub - 2025 - Waste Disposal - Bread - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - Gasoline Off-Road Trucks
EPAEFHub - 2025 - Waste Disposal - Fiberglass Insulation - Landfilled
EPAEFHub - 2025 - Waste Disposal - Mixed Organics - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Logging Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Waste Disposal - Steel Cans - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-411B
EPAEFHub - 2025 - Petroleum Products - Kerosene
EPAEFHub - 2025 - Biomass Fuels - Solid - Agricultural Byproducts
EPAEFHub - 2025 - Waste Disposal - Beef - Combusted
EPAEFHub - 2025 - Biomass Fuels - Solid - Wood and Wood Residuals
EPAEFHub - 2025 - Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish - Bamboo
EPAEFHub - 2025 - Blended Refrigerants - R-426A
EPAEFHub - 2025 - Petroleum Products - Butylene
EPAEFHub - 2025 - Waste Disposal - Beef - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Vinyl Flooring - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (general) - Recycled`,
  `EPAEFHub - 2025 - Waste Disposal - PLA - Composted
EPAEFHub - 2025 - Waste Disposal - PVC - Landfilled
EPAEFHub - 2025 - Waste Disposal - Fiberglass Insulation - Recycled
EPAEFHub - 2025 - Waste Disposal - Asphalt Shingles - Landfilled
EPAEFHub - 2025 - Petroleum Products - Motor Gasoline
EPAEFHub - 2025 - Waste Disposal - Food Waste (non-meat) - Landfilled
EPAEFHub - 2025 - Waste Disposal - Tires - Combusted
EPAEFHub - 2025 - Mobile Combustion - Aircraft - Aviation Gasoline
EPAEFHub - 2025 - Blended Refrigerants - R-424A
EPAEFHub - 2025 - Waste Disposal - Mixed Metals - Combusted
EPAEFHub - 2025 - Personal Transport - Motorcycle
EPAEFHub - 2025 - Waste Disposal - Mixed Organics - Combusted
EPAEFHub - 2025 - Biomass Fuels - Liquid - Ethanol (100%)
EPAEFHub - 2025 - Waste Disposal - Flat-panel Displays - Landfilled
EPAEFHub - 2025 - Waste Disposal - Desktop CPUs - Combusted
EPAEFHub - 2025 - Waste Disposal - LLDPE - Landfilled
EPAEFHub - 2025 - Petroleum Products - Propylene
EPAEFHub - 2025 - Mobile Combustion - Ships and Boats - Residual Fuel Oil
EPAEFHub - 2025 - Blended Refrigerants - R-414B
EPAEFHub - 2025 - Waste Disposal - Yard Trimmings - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Clay Bricks - Landfilled
EPAEFHub - 2025 - Waste Disposal - Dimensional Lumber - Landfilled
EPAEFHub - 2025 - Waste Disposal - Grass - Composted
EPAEFHub - 2025 - Petroleum Products - Used Oil
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - Diesel Off-Road Trucks
EPAEFHub - 2025 - Mobile Combustion - Lawn and Garden Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Blended Refrigerants - R-414A
EPAEFHub - 2025 - Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish - North American Hardwood
EPAEFHub - 2025 - Petroleum Products - Special Naphtha
EPAEFHub - 2025 - Mobile Combustion - Lawn and Garden Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Waste Disposal - Aluminum Ingot - Recycled
EPAEFHub - 2025 - Blended Refrigerants - R-407D
EPAEFHub - 2025 - Waste Disposal - Carpet - Combusted
EPAEFHub - 2025 - Waste Disposal - Asphalt Shingles - Combusted
EPAEFHub - 2025 - Waste Disposal - Textbooks - Landfilled
EPAEFHub - 2025 - Coal and Coke - Mixed (Electric Power Sector)
EPAEFHub - 2025 - Waste Disposal - Branches - Composted
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (general) - Combusted
EPAEFHub - 2025 - Waste Disposal - Grains - Landfilled
EPAEFHub - 2025 - Waste Disposal - Leaves - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Airport Equipment - Gasoline
EPAEFHub - 2025 - Petroleum Products - Isobutylene
EPAEFHub - 2025 - Waste Disposal - Mixed Metals - Recycled
EPAEFHub - 2025 - Mobile Combustion - Construction/Mining Equipment - Diesel Off-Road Trucks
EPAEFHub - 2025 - Waste Disposal - Dimensional Lumber - Combusted
EPAEFHub - 2025 - Waste Disposal - Phonebooks - Landfilled
EPAEFHub - 2025 - Waste Disposal - Fruits and Vegetables - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - CRT Displays - Landfilled
EPAEFHub - 2025 - Waste Disposal - Food Waste (meat only) - Combusted
EPAEFHub - 2025 - Waste Disposal - Food Waste (non-meat) - Combusted
EPAEFHub - 2025 - Waste Disposal - Drywall - Landfilled
EPAEFHub - 2025 - Waste Disposal - Flat-panel Displays - Combusted
EPAEFHub - 2025 - Personal Transport - Transit Rail (i.e. Subway, Tram)
EPAEFHub - 2025 - Mobile Combustion - Recreational Equipment - LPG
EPAEFHub - 2025 - Waste Disposal - Steel Cans - Recycled
EPAEFHub - 2025 - Waste Disposal - Food Waste (meat only) - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Personal Transport - Commuter Rail
EPAEFHub - 2025 - Waste Disposal - Textbooks - Recycled
EPAEFHub - 2025 - Waste Disposal - HDPE - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Ships and Boats - Diesel
EPAEFHub - 2025 - Waste Disposal - Electronic Peripherals - Combusted
EPAEFHub - 2025 - Waste Disposal - Grains - Combusted
EPAEFHub - 2025 - Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish - Bagasse
EPAEFHub - 2025 - Waste Disposal - PVC - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-507A
EPAEFHub - 2025 - Waste Disposal - Electronic Peripherals - Landfilled
EPAEFHub - 2025 - Waste Disposal - Electronic Peripherals - Recycled
EPAEFHub - 2025 - Blended Refrigerants - R-406A
EPAEFHub - 2025 - Waste Disposal - Copper Wire - Landfilled
EPAEFHub - 2025 - Waste Disposal - Dairy Products - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Mobile Combustion - Recreational Equipment - Diesel
EPAEFHub - 2025 - Waste Disposal - PP - Landfilled
EPAEFHub - 2025 - Other Fuels - Gaseous - Blast Furnace Gas
EPAEFHub - 2025 - Waste Disposal - Food Waste (non-meat) - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Mobile Combustion - Recreational Equipment - Gasoline (2 stroke)
EPAEFHub - 2025 - Waste Disposal - Dairy Products - Landfilled
EPAEFHub - 2025 - Mobile Combustion - Ships and Boats - Gasoline (4 stroke)
EPAEFHub - 2025 - Waste Disposal - Hard-copy Devices - Landfilled
EPAEFHub - 2025 - Waste Disposal - Bread - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Wood Flooring - Combusted
EPAEFHub - 2025 - Petroleum Products - Petrochemical Feedstocks
EPAEFHub - 2025 - Blended Refrigerants - R-428A
EPAEFHub - 2025 - Waste Disposal - Mixed Recyclables - Combusted
EPAEFHub - 2025 - Mobile Combustion - Railroad Equipment - Diesel
EPAEFHub - 2025 - Blended Refrigerants - R-403B
EPAEFHub - 2025 - Waste Disposal - Grains - Anaerobically Digested (Wet  Digestate with Curing)
EPAEFHub - 2025 - Waste Disposal - Poultry - Anaerobically Digested (Dry Digestate with Curing)
EPAEFHub - 2025 - Blended Refrigerants - R-508A
EPAEFHub - 2025 - Biomass Fuels - Gaseous - Landfill Gas
EPAEFHub - 2025 - Petroleum Products - Aviation Gasoline
EPAEFHub - 2025 - Waste Disposal - Fruits and Vegetables - Landfilled
EPAEFHub - 2025 - Steam & Heat - District heating
EPAEFHub - 2025 - Waste Disposal - Mixed Recyclables - Landfilled
EPAEFHub - 2025 - Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish - North American Softwood
EPAEFHub - 2025 - Waste Disposal - PS - Landfilled
EPAEFHub - 2025 - Waste Disposal - Dairy Products - Combusted
EPAEFHub - 2025 - Blended Refrigerants - R-422D
EPAEFHub - 2025 - Blended Refrigerants - R-401A
EPAEFHub - 2025 - Waste Disposal - Concrete - Recycled
EPAEFHub - 2025 - Freight Transport - Medium- and Heavy-Duty Truck`,
  `EPAEFHub - 2025 - Waste Disposal - Food Waste - Composted
EPAEFHub - 2025 - Waste Disposal - Asphalt Shingles - Recycled
EPAEFHub - 2025 - Petroleum Products - Unfinished Oils
EPAEFHub - 2025 - Blended Refrigerants - R-402A
EPAEFHub - 2025 - Petroleum Products - Isobutane
EPAEFHub - 2025 - Mobile Combustion - Industrial/Commercial Equipment - Gasoline (4 stroke)
EPAEFHub - 2025 - Waste Disposal - Grass - Landfilled
EPAEFHub - 2025 - Waste Disposal - Food Waste (non-meat) - Composted
EPAEFHub - 2025 - Mobile Combustion - Lawn and Garden Equipment - LPG
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - Diesel Equipment
EPAEFHub - 2025 - Blended Refrigerants - R-407C
EPAEFHub - 2025 - Waste Disposal - Bread - Combusted
EPAEFHub - 2025 - Waste Disposal - Mixed Plastics - Recycled
EPAEFHub - 2025 - Freight Transport - Rail
EPAEFHub - 2025 - Waste Disposal - Aluminum Cans - Recycled
EPAEFHub - 2025 - Waste Disposal - Mixed Paper (general) - Landfilled
EPAEFHub - 2025 - Waste Disposal - Mixed Plastics - Landfilled
EPAEFHub - 2025 - Waste Disposal - Food Waste (meat only) - Composted
EPAEFHub - 2025 - Waste Disposal - Phonebooks - Recycled
EPAEFHub - 2025 - Waste Disposal - Bread - Composted
EPAEFHub - 2025 - Freight Transport - Passenger Car
EPAEFHub - 2025 - Freight Transport - Light-Duty Truck
EPAEFHub - 2025 - Waste Disposal - Yard Trimmings - Combusted
EPAEFHub - 2025 - Mobile Combustion - Lawn and Garden Equipment - Diesel
EPAEFHub - 2025 - Waste Disposal - Portable Electronic Devices - Combusted
EPAEFHub - 2025 - Coal and Coke - Sub-bituminous
EPAEFHub - 2025 - Waste Disposal - Poultry - Combusted
EPAEFHub - 2025 - Waste Disposal - Structural Steel - Recycled
EPAEFHub - 2025 - Petroleum Products - Butane
EPAEFHub - 2025 - Blended Refrigerants - R-417A
EPAEFHub - 2025 - Mobile Combustion - Agricultural Equipment - Gasoline Off-Road Trucks
EPAEFHub - 2025 - Blended Refrigerants - R-508B
EPAEFHub - 2025 - Waste Disposal - Hard-copy Devices - Recycled
EPAEFHub - 2025 - Petroleum Products - Propane
EPAEFHub - 2025 - Waste Disposal - Asphalt Concrete - Landfilled
EPAEFHub - 2025 - Waste Disposal - PET - Landfilled`,
];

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
    } else if (ch === "\r") {
      continue;
    } else if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }
  if (field.length || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

function countBy(items) {
  const counts = new Map();
  for (const item of items) {
    counts.set(item, (counts.get(item) || 0) + 1);
  }
  return counts;
}

const vertexNames = vertexPages.flatMap((page) => page.split(/\r?\n/).map((line) => line.trim()).filter(Boolean));
fs.writeFileSync(VERTEX_REFERENCE, `${vertexNames.join("\n")}\n`, "utf8");

const csvRows = parseCsv(fs.readFileSync(GENERATED_CSV, "utf8"));
const header = csvRows[0];
const nameIndex = header.indexOf("Emission Factor Name");
if (nameIndex === -1) {
  throw new Error("Emission Factor Name column not found.");
}

const generatedNames = csvRows.slice(1).map((row) => row[nameIndex]).filter(Boolean);
const vertexSet = new Set(vertexNames);
const generatedSet = new Set(generatedNames);
const onlyInGenerated = [...generatedSet].filter((name) => !vertexSet.has(name)).sort();
const onlyInVertex = [...vertexSet].filter((name) => !generatedSet.has(name)).sort();
const duplicateGenerated = [...countBy(generatedNames).entries()]
  .filter(([, count]) => count > 1)
  .sort((a, b) => a[0].localeCompare(b[0]));

const reportLines = [
  `Vertex reference names: ${vertexNames.length}`,
  `Generated rows: ${generatedNames.length}`,
  `Generated unique names: ${generatedSet.size}`,
  `Only in generated: ${onlyInGenerated.length}`,
  `Only in vertex: ${onlyInVertex.length}`,
  `Generated duplicate names: ${duplicateGenerated.length}`,
  "",
  "## Only In Generated",
  ...onlyInGenerated,
  "",
  "## Only In Vertex",
  ...onlyInVertex,
  "",
  "## Generated Duplicate Names",
  ...duplicateGenerated.map(([name, count]) => `${count}x ${name}`),
];

fs.writeFileSync(DIFF_REPORT, `${reportLines.join("\n")}\n`, "utf8");

console.log(`Wrote ${vertexNames.length} Vertex names to ${VERTEX_REFERENCE}`);
console.log(`Wrote comparison report to ${DIFF_REPORT}`);
console.log(`Only in generated: ${onlyInGenerated.length}`);
console.log(`Only in vertex: ${onlyInVertex.length}`);
console.log(`Generated duplicate names: ${duplicateGenerated.length}`);

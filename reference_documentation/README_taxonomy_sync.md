# Taxonomy CSV sync

The flattened **BusinessTravel** / **EmployeeCommuting** rows live in `Data_Asset_list_with_levels.csv`.

If `Copy of Data Asset list with levels.csv` is open in an editor, Windows may lock it so automated updates cannot overwrite it. In that case:

1. Close `Copy of Data Asset list with levels.csv` in your IDE.
2. Run `apply_flattened_taxonomy.bat` in this folder (or manually copy `Data_Asset_list_with_levels.csv` over `Copy of Data Asset list with levels.csv`).

Scripts and docs that still reference `Copy of Data Asset list with levels.csv` expect that file to match `Data_Asset_list_with_levels.csv` after sync.

# How this database was built
I downloaded Hallmark gene sets (h.all.v2026.1.Hs.json, 50 pathways) and C2 (curated gene sets, 7670 pathways) in JSON format from Broad Institute's MSigDB website. Then I included these files into the script **merge-gmt-json.py** in the variable `INPUTS`. Run the script with `uv run merge-gmt-json.py`, and the resulting file (**msigdb-all-pathways.json**) is the output, which will be the input to **src/preprocessors/gsea.py**. 

# How to add to this database
Download additional GMT files in JSON format from MSigDB to this directory. Add the file to INPUTS variable in **merge-gmt-json.py**. Re-run the script and then go back to data preprocessing with **uv run preprocess.py --config config/my-project.json**. Please only download files rather than doing remote downloading due to authentication step from the Broad Institute.

# How to add a custom pathway
To add a custom pathway, manually format **msigdb-all-pathways.json** with your desired pathway name and gene members.
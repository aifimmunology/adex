import os
import tempfile

import mygene
import polars as pl
from tqdm import tqdm

"""
Expected output per species --------------------------------------------
┌─────────┬──────────────┬─────────────────────────────────┬───────────┐
│ Species ┆ Symbol       ┆ Ensembl                         ┆ Entrez    │
│ ---     ┆ ---          ┆ ---                             ┆ ---       │
│ str     ┆ str          ┆ str                             ┆ str       │
╞═════════╪══════════════╪═════════════════════════════════╪═══════════╡
│ human   ┆ A1BG         ┆ ENSG00000121410                 ┆ 1         │
│ human   ┆ A1BG-AS1     ┆ ENSG00000268895                 ┆ 503538    │
│ human   ┆ A1CF         ┆ ENSG00000148584                 ┆ 29974     │
│ human   ┆ A2M          ┆ ENSG00000175899                 ┆ 2         │
│ human   ┆ A2M-AS1      ┆ ENSG00000245105                 ┆ 144571    │
│ …       ┆ …            ┆ …                               ┆ …         │
└─────────┴──────────────┴─────────────────────────────────┴───────────┘

Expected file output ---------------------------------------------------
    {outdir}/databases/{species}-gene-aliases.parquet

Note: the script should take at most 2 minutes to build per species

"""

QUERY_PARAMS = {
    "fields": "symbol,ensembl.gene,entrezgene",
    "size": 1000,
}

ENSEMBL_PREFIX_BY_SPECIES = {
    "human": "ENSG",
    "mouse": "ENSMUSG"
}

def iter_gene_hits(client, species, query_params=QUERY_PARAMS):
    """Stream gene records with search_after and one progress bar per species."""
    search_after = "*"
    page = client.query(
        "_exists_:symbol", species=species, search_after=search_after, **query_params
    )
    with tqdm(total=page.get("total"), desc=f"downloading {species} gene aliases", unit="gene", dynamic_ncols=True) as progress:
        while True:
            hits = page.get("hits", [])
            if not hits:
                return
            yield from hits
            progress.update(len(hits))
            next_search_after = page.get("_search_after")
            if next_search_after is None:
                return
            if next_search_after == search_after:
                raise RuntimeError("MyGene returned a repeated search_after token.")
            search_after = next_search_after
            page = client.query(
                "_exists_:symbol", species=species, search_after=search_after, **query_params
            )


def build_gene_aliases(
    output_dir: str = ".adex",
    species: str = "human",
    query_params: dict = QUERY_PARAMS,
) -> str:
    """Write {output_dir}/databases/{species}-gene-aliases.parquet unless it already exists; return its path."""
    if species not in ENSEMBL_PREFIX_BY_SPECIES:
        raise ValueError(f"Unsupported species: {species!r}. Expected one of {sorted(ENSEMBL_PREFIX_BY_SPECIES)}.")

    outfile = os.path.join(output_dir, "databases", f"{species}-gene-aliases.parquet")
    if os.path.exists(outfile):
        print(f"Using existing {outfile}")
        return outfile

    results = iter_gene_hits(mygene.MyGeneInfo(), species, query_params)

    records = []
    for gene in results:

        # Handle ensembl field (can be a dict or a list of dicts)
        ensembl_data = gene.get('ensembl', {})
        if isinstance(ensembl_data, list):
            ensembl_ids = [item.get('gene') for item in ensembl_data if 'gene' in item]
        else:
            ensembl_ids = [ensembl_data.get('gene')] if 'gene' in ensembl_data else []

        ensembl_ids = [
            gene_id for gene_id in ensembl_ids
            if gene_id and gene_id.startswith(ENSEMBL_PREFIX_BY_SPECIES[species])
        ]

        records.append({
            'Species': species,
            'Symbol': gene.get('symbol'),
            'Ensembl': ';'.join(filter(None, ensembl_ids)),
            'Entrez': gene.get('entrezgene'),
        })

    # filter away empty values
    df = pl.DataFrame(records).filter(
        pl.col("Ensembl") != ""
    ).filter(
        pl.col("Entrez") != "null"
    ).sort("Symbol")

    os.makedirs(os.path.dirname(outfile), exist_ok=True)
    print(f"Writing to {outfile}")

    # write beside outfile then rename, so an interrupted run never leaves a partial outfile
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(outfile), suffix=".parquet.tmp")
    os.close(fd)
    try:
        df.write_parquet(tmp)
        os.replace(tmp, outfile)
    except BaseException:
        os.remove(tmp)
        raise
    return outfile

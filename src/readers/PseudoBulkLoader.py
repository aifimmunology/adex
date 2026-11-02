from abc import ABC
import polars as pl
from base64 import b64encode

from dash import Input, Output, callback, no_update

# example input files -----------------------------------------------

# pseudobulk_meta.parquet
# shape: (4_237, 3)
# ┌─────────┬─────────────────┬─────────────────────────┐
# │ Donor   ┆ Cell Type       ┆ barcode                 │
# │ ---     ┆ ---             ┆ ---                     │
# │ str     ┆ str             ┆ str                     │
# ╞═════════╪═════════════════╪═════════════════════════╡
# │ KT04435 ┆ CD4 T EM1       ┆ KT04435_CD4 T EM1       │
# │ KT04994 ┆ Naive B Core    ┆ KT04994_Naive B Core    │
# │ KT06479 ┆ NK Effector     ┆ KT06479_NK Effector     │
# │ KT06483 ┆ Pre Mono Prolif ┆ KT06483_Pre Mono Prolif │
# │ KT04994 ┆ Prolif T        ┆ KT04994_Prolif T        │
# │ …       ┆ …               ┆ …                       │
# │ KT04994 ┆ CD8 T EM1       ┆ KT04994_CD8 T EM1       │
# │ KT06477 ┆ CD8 T EM2       ┆ KT06477_CD8 T EM2       │
# │ KT06478 ┆ MAIT            ┆ KT06478_MAIT            │
# │ KT06486 ┆ ASDC            ┆ KT06486_ASDC            │
# │ KT02424 ┆ pDC             ┆ KT02424_pDC             │
# └─────────┴─────────────────┴─────────────────────────┘

# pseudobulk.parquet
# shape: (33_538, 4_238)
# ┌─────────────┬────────────────────┬────────────────────┬──────────────────────┬───┬──────────────┬─────────────┬──────────────┬──────────────────┐
# │ Gene        ┆ KT01671_Mem B CD95 ┆ KT01671_Mem B Core ┆ KT01671_Naive B Core ┆ … ┆ KT06853_DN T ┆ KT06853_gdT ┆ KT06853_MAIT ┆ KT06853_Prolif T │
# │ ---         ┆ ---                ┆ ---                ┆ ---                  ┆   ┆ ---          ┆ ---         ┆ ---          ┆ ---              │
# │ str         ┆ f64                ┆ f64                ┆ f64                  ┆   ┆ f64          ┆ f64         ┆ f64          ┆ f64              │
# ╞═════════════╪════════════════════╪════════════════════╪══════════════════════╪═══╪══════════════╪═════════════╪══════════════╪══════════════════╡
# │ MIR1302-2HG ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ FAM138A     ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ OR4F5       ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ AL627309.1  ┆ 0.0                ┆ 0.0                ┆ 0.00782              ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ AL627309.3  ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ …           ┆ …                  ┆ …                  ┆ …                    ┆ … ┆ …            ┆ …           ┆ …            ┆ …                │
# │ AC233755.2  ┆ 0.176281           ┆ 0.13521            ┆ 0.127495             ┆ … ┆ 0.049178     ┆ 0.112969    ┆ 0.078416     ┆ 0.096256         │
# │ AC233755.1  ┆ 0.0                ┆ 0.0                ┆ 0.006233             ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ AC240274.1  ┆ 0.0                ┆ 0.0                ┆ 0.011996             ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.008971     ┆ 0.0              │
# │ AC213203.1  ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# │ FAM231C     ┆ 0.0                ┆ 0.0                ┆ 0.0                  ┆ … ┆ 0.0          ┆ 0.0         ┆ 0.0          ┆ 0.0              │
# └─────────────┴────────────────────┴────────────────────┴──────────────────────┴───┴──────────────┴─────────────┴──────────────┴──────────────────┘

# example output ----------------------------------------------------

# shape: (24, 5)
# ┌───────┬─────────┬──────────┬───────────────────────┬────────────┐
# │ Gene  ┆ Donor   ┆ Cytokine ┆ Cell Type             ┆ Expression │
# │ ---   ┆ ---     ┆ ---      ┆ ---                   ┆ ---        │
# │ str   ┆ str     ┆ str      ┆ str                   ┆ f64        │
# ╞═══════╪═════════╪══════════╪═══════════════════════╪════════════╡
# │ PDE4B ┆ Donor10 ┆ 4-1BBL   ┆ B-Intermediate/Memory ┆ 1.015893   │
# │ PDE4B ┆ Donor11 ┆ 4-1BBL   ┆ B-Intermediate/Memory ┆ 0.788048   │
# │ PDE4B ┆ Donor12 ┆ 4-1BBL   ┆ B-Intermediate/Memory ┆ 0.764743   │
# │ PDE4B ┆ Donor1  ┆ 4-1BBL   ┆ B-Intermediate/Memory ┆ 1.241975   │
# │ PDE4B ┆ Donor2  ┆ 4-1BBL   ┆ B-Intermediate/Memory ┆ 1.285135   │
# │ …     ┆ …       ┆ …        ┆ …                     ┆ …          │
# │ PDE4B ┆ Donor5  ┆ PBS      ┆ B-Intermediate/Memory ┆ 1.090341   │
# │ PDE4B ┆ Donor6  ┆ PBS      ┆ B-Intermediate/Memory ┆ 1.275891   │
# │ PDE4B ┆ Donor7  ┆ PBS      ┆ B-Intermediate/Memory ┆ 1.1734     │
# │ PDE4B ┆ Donor8  ┆ PBS      ┆ B-Intermediate/Memory ┆ 1.267148   │
# │ PDE4B ┆ Donor9  ┆ PBS      ┆ B-Intermediate/Memory ┆ 1.463739   │
# └───────┴─────────┴──────────┴───────────────────────┴────────────┘
# NOTE: the order of dataframe columns do matter! It should be in the following order:
# * Gene
# * Bulk label (Donor, Sample, Cluster, etc.)
# * Covariate labels
# * Expression

# abstract class (interface) ----------------------------------------------------------------------

# used to store common variables (arguments passed through concrete class)
class PseudoBulkLoader(ABC):
    def __init__(
        self,
        file_type:              str,
        pseudobulk_meta_file:   str,
        pseudobulk_file:        str,

        perturbation:           bool,
        control:                str,
        bulk_label:             str,

        store:                  str,
        depends_on_covariates:  list,
        delimiter:              str = "_"
    ):
        self.file_type              = file_type
        self.pseudobulk_meta        = pseudobulk_meta_file
        self.pseudobulk             = pseudobulk_file

        self.perturbation           = perturbation
        self.control                = control if perturbation else None
        self.bulk_label             = bulk_label
        self.store                  = store
        self.depends_on_covariates  = depends_on_covariates
        self.delimiter              = delimiter

# concrete classes --------------------------------------------------------------------------------

# these classes inherit attributes from previous interface

class PseudoBulkLoaderParquet(PseudoBulkLoader):
    def __init__(self, file_type, pseudobulk_meta_file, pseudobulk_file, perturbation, control, bulk_label, store, depends_on_covariates, delimiter="_"):
        super().__init__(file_type, pseudobulk_meta_file, pseudobulk_file, perturbation, control, bulk_label, store, depends_on_covariates, delimiter)

        # retrieve and save pb dataframe with input from gene click
        @callback(
            Output(self.store, "data"),
            Input("gene-selection-store", "data"),
            Input("barcode", "data"),
            Input("covariate-labels", "data"),
            Input("covariate-values", "data"),
            prevent_initial_call=True
        )
        def PseudoBulkLoaderParquet01(
            selected_gene,
            barcode,
            labels,
            values
        ):

            if barcode is None:
                return no_update

            if selected_gene is None:
                selected_gene = "PDE4B"

            # scan data
            pb_meta = pl.scan_parquet(self.pseudobulk_meta)
            pb = pl.scan_parquet(self.pseudobulk)
            
            # make impromptu dict to relate labels and values
            pseudobulk_dict = dict(zip(labels, values))

            # identify constituents of barcode that we should react to.
            # sometimes a change in one covariate doesn't necessitate a change in pseudobulk display of data
            barcode_subset = list(set(self.depends_on_covariates) & set(labels))
            pseudobulk_dict_2 = {k: pseudobulk_dict[k] for k in barcode_subset if k in pseudobulk_dict}

            # filter pb_meta to get correct barcode
            pseudobulk_barcodes = pb_meta.filter(**pseudobulk_dict_2).select("barcode").collect().to_series().to_list()

            pb_df = pb.select(
                ["Gene"] + pseudobulk_barcodes
            ).filter(
                pl.col("Gene") == selected_gene
            ).unpivot(
                index="Gene", variable_name="Covariates", value_name="Expression"
            ).with_columns(
                pl.col("Covariates").str.split_exact(self.delimiter, len(pseudobulk_dict_2) + 1).struct.rename_fields([self.bulk_label] + list(pseudobulk_dict_2.keys()))
            ).unnest(
                "Covariates"
            )

            # cast float64 to float32
            pb_df = pb_df.cast({pl.Float64: pl.Float32})

            # serialize data to pass onto next callback
            pb_df = b64encode(pb_df.serialize()).decode('utf-8')
            return pb_df

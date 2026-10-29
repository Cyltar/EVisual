import pandas as pd

TRANSACTIONS = {"purchase": "Purchase", "achat": "Purchase", "lease": "Lease", "location": "Lease"}
ENGINES = {"bev": "BEV", "vé": "BEV", "phev": "PHEV", "vhr": "PHEV",
           "fcev": "FCEV", "vépc": "FCEV"}
MAKES = {s.lower(): s for s in ("BMW", "MINI", "VinFast", "smart")}
PROVINCES = {"Québec": "Quebec", "Colombie-Britannique": "British Columbia",
             "Newfoundland And Labrador": "Newfoundland and Labrador"}


def normalize(frame, resource):
    data = frame.copy()
    data.columns = ["request_date", "transaction_type", "province", "make", "model",
                    "powertrain"]
    data = data.apply(lambda col: col.map(lambda value: " ".join(value.split())))
    data.request_date = pd.to_datetime(data.request_date, format=resource.date_format,
                                       errors="coerce")
    data.transaction_type = data.transaction_type.str.lower().map(TRANSACTIONS)
    data.powertrain = data.powertrain.str.lower().map(ENGINES)
    data.make = data.make.map(lambda s: MAKES.get(s.lower(), s.title()))
    data.province = data.province.str.title().replace(PROVINCES).replace("", "Unknown")
    data.model = data.model.str.upper().replace("", "Unknown")
    data.insert(0, "source_row", range(2, len(data) + 2))
    data.insert(0, "resource_id", resource.id)
    return data

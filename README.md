# EVisual

Compare monthly and annual electric vehicle purchases by make, model, powertrain and dealership province or territory. EVisual covers [Transport Canada iZEV purchase requests](https://open.canada.ca/data/en/dataset/42986a95-be23-436e-af15-7c6bf292a2e1) from 2022 through 2024.

## Run locally

Open [EVisual.pbix](report/EVisual.pbix) in Power BI Desktop on Windows. The data is included.

To rebuild the data, install Python 3.12 and PostgreSQL 17 with its command-line tools. With PostgreSQL running and your local password file configured, run these commands once in PowerShell from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
createdb -h localhost -U postgres evisual
$env:DATABASE_URL = 'postgresql://postgres@localhost:5432/evisual'
.\.venv\Scripts\python.exe -m izev
```

In Power BI, open **Transform data → Data source settings → Change Source**. Set the server to `localhost:5432` and the database to `evisual`. Sign in with your PostgreSQL credentials and select **Refresh**.

![Monthly purchases by powertrain](docs/Overview.png)

![Manufacturer and model comparison](docs/Compare.png)

# Youth Well-being in Newfoundland and Labrador

A Power BI dashboard on how young people in Newfoundland and Labrador are doing with work, school, income and youth services, compared with Canada and the other Atlantic provinces. It uses public data from Statistics Canada and CIHI, cleaned and checked with Python.

**[View the live dashboard](https://app.powerbi.com/view?r=eyJrIjoiNmQ1YTViNTktZjdkOS00OTE0LThhM2MtMWQxNTVkZTE0YjJiIiwidCI6IjE0NmY1MTZlLTg0YTctNGJjOC05ZjVhLTA0Y2I5ZDk4MDkxZCJ9)**

![Overview](powerbi/screenshots/01_overview.png)

![Work & School](powerbi/screenshots/02_work_and_school.png)

![Income & Housing](powerbi/screenshots/03_income_and_housing.png)

![Support Services](powerbi/screenshots/04_support_services.png)

## Run it

```powershell
pip install -r requirements.txt
python run_all.py
```

This downloads the data, rebuilds everything and regenerates the Power BI project in `powerbi/`.

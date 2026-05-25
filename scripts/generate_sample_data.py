"""Generate sample data files for manual testing."""

import os
import json
import pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "..", "sample_data")
os.makedirs(OUT, exist_ok=True)

# Employees CSV
employees = pd.DataFrame({
    "id": range(1, 21),
    "name": [f"Nguyen Van {chr(65+i)}" for i in range(20)],
    "department": ["Engineering", "Marketing", "Sales", "HR", "Finance"] * 4,
    "salary": [8000000 + i * 500000 for i in range(20)],
    "age": [25 + i for i in range(20)],
})
employees.to_csv(f"{OUT}/employees.csv", index=False, encoding="utf-8")
print("Created employees.csv")

# Departments Excel
departments = pd.DataFrame({
    "id": [1, 2, 3, 4, 5],
    "department": ["Engineering", "Marketing", "Sales", "HR", "Finance"],
    "budget": [500000000, 200000000, 300000000, 150000000, 250000000],
    "head_count": [50, 20, 30, 10, 15],
})
departments.to_excel(f"{OUT}/departments.xlsx", index=False)
print("Created departments.xlsx")

# Sales JSON
sales = [
    {"order_id": i, "product": f"Product {i % 5 + 1}", "amount": (i + 1) * 150000, "month": f"2024-{(i % 12)+1:02d}"}
    for i in range(30)
]
with open(f"{OUT}/sales.json", "w", encoding="utf-8") as f:
    json.dump(sales, f, ensure_ascii=False, indent=2)
print("Created sales.json")

# Orders Parquet
orders = pd.DataFrame({
    "order_id": range(1, 31),
    "customer": [f"KH{i:03d}" for i in range(1, 31)],
    "total": [(i + 1) * 200000 for i in range(30)],
    "status": ["completed", "pending", "cancelled"] * 10,
})
orders.to_parquet(f"{OUT}/orders.parquet", index=False)
print("Created orders.parquet")

print("\nSample data generated in sample_data/")

import requests
import json


API_URL = "http://127.0.0.1:8000/records"

# Mock data
projects = [
    {
        "project_name": "Mangrove Restoration Project",
        "registry": "VCS",
        "vintage": 2023,
        "quantity": 100,
        "serial_number": "VCS-0001"
    },
    {
        "project_name": "Solar Power Plant Maharashtra",
        "registry": "GS",
        "vintage": 2022,
        "quantity": 50,
        "serial_number": "GS-1001"
    },
    {
        "project_name": "Wind Farm Rajasthan",
        "registry": "VCS",
        "vintage": 2021,
        "quantity": 200,
        "serial_number": "VCS-0456"
    },
    {
        "project_name": "Biogas Energy Punjab",
        "registry": "ACR",
        "vintage": 2020,
        "quantity": 80,
        "serial_number": "ACR-3005"
    },
    {
        "project_name": "Hydro Dam Uttarakhand",
        "registry": "GS",
        "vintage": 2019,
        "quantity": 120,
        "serial_number": "GS-2002"
    },
    {
        "project_name": "Solar Rooftops Delhi",
        "registry": "VCS",
        "vintage": 2023,
        "quantity": 60,
        "serial_number": "VCS-0777"
    },
    {
        "project_name": "Agroforestry Karnataka",
        "registry": "VCS",
        "vintage": 2021,
        "quantity": 90,
        "serial_number": "VCS-0981"
    },
    {
        "project_name": "Cookstove Distribution Bihar",
        "registry": "GS",
        "vintage": 2022,
        "quantity": 300,
        "serial_number": "GS-3055"
    },
    {
        "project_name": "Reforestation Assam",
        "registry": "ACR",
        "vintage": 2020,
        "quantity": 150,
        "serial_number": "ACR-4021"
    },
    {
        "project_name": "Waste-to-Energy Gujarat",
        "registry": "VCS",
        "vintage": 2018,
        "quantity": 110,
        "serial_number": "VCS-2220"
    }
]

for project in projects:
    try:
        resp = requests.post(API_URL, json=project)
        status = resp.status_code
        try:
            data = resp.json()
        except Exception:
            data = resp.text

        print(f"Project: {project['project_name']} ({project['serial_number']})")
        print(f"Status: {status}")
        print(f"Response: {data}")
        print("-" * 50)


        if status == 500:
            print(f"❌ Failed to insert {project['serial_number']}, skipping...")

    except Exception as e:
        print(f"❌ ERROR: {e}")

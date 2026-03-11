def route_department(category):

    mapping = {
        "Water Leakage": "Kerala Water Authority",
        "Low Water Supply": "Kerala Water Authority",

        "Power Failure": "Kerala State Electricity Board",
        "Streetlight Issue": "Kerala State Electricity Board",

        "Pothole": "Public Works Department",
        "Road Damage": "Public Works Department",

        "Sanitation Issue": "Suchitwa Mission Kerala",
        "Garbage": "Suchitwa Mission Kerala",
    }

    return mapping.get(category, "Public Works Department")
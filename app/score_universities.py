"""Score private universities for fit with an AI enabled campus offer.

NIRF rank and score: NIRF 2025 University ranking, as republished at
https://mycollegepath.in/india-top-100-universities-nirf-2025.html
(a third party copy - check the top five against nirfindia.org).

'tech' (0-2) and 'campuses' (0-2) are judgment calls from general knowledge,
not measured data. Check them before relying on the order.
    tech:     2 = engineering and computing led, 1 = broad, 0 = little tech
    campuses: 2 = several large campuses, 1 = more than one or very large, 0 = one
"""
import csv
from pathlib import Path

# name, city, NIRF 2025 university rank, score, tech, campuses
UNIVERSITIES = [
    ("Manipal Academy of Higher Education", "Manipal", 3, 69.25, 1, 2),
    ("BITS Pilani", "Pilani", 7, 67.24, 2, 2),
    ("Amrita Vishwa Vidyapeetham", "Coimbatore", 8, 67.05, 2, 2),
    ("SRM Institute of Science and Technology", "Chennai", 11, 65.26, 2, 2),
    ("Vellore Institute of Technology", "Vellore", 14, 64.64, 2, 2),
    ("Siksha 'O' Anusandhan", "Bhubaneswar", 15, 63.14, 1, 0),
    ("KIIT", "Bhubaneswar", 17, 62.87, 2, 1),
    ("Chandigarh University", "Mohali", 19, 61.27, 2, 1),
    ("Amity University", "Noida", 22, 59.68, 1, 2),
    ("Symbiosis International", "Pune", 24, 59.16, 1, 2),
    ("KL University", "Vaddeswaram", 26, 58.87, 2, 1),
    ("Thapar Institute", "Patiala", 26, 58.87, 2, 0),
    ("Kalasalingam Academy", "Krishnankoil", 28, 58.37, 2, 0),
    ("SASTRA", "Thanjavur", 29, 58.06, 2, 0),
    ("Lovely Professional University", "Phagwara", 31, 57.77, 2, 1),
    ("UPES", "Dehradun", 45, 54.44, 2, 0),
    ("Graphic Era University", "Dehradun", 48, 53.92, 2, 1),
    ("NMIMS", "Mumbai", 52, 52.54, 1, 2),
    ("Sathyabama Institute", "Chennai", 53, 52.52, 2, 0),
    ("Shiv Nadar University", "Greater Noida", 57, 52.18, 1, 0),
    ("Manipal University Jaipur", "Jaipur", 58, 51.57, 2, 0),
    ("Jain University", "Bengaluru", 62, 50.95, 1, 2),
    ("Christ University", "Bengaluru", 63, 50.92, 1, 1),
    ("Shoolini University", "Solan", 69, 50.16, 1, 0),
    ("Vignan's University", "Guntur", 70, 50.06, 2, 0),
    ("Chitkara University", "Rajpura", 78, 49.32, 2, 1),
    ("NITTE", "Mangaluru", 80, 49.26, 1, 1),
    ("Sharda University", "Greater Noida", 87, 49.00, 1, 0),
    ("GITAM", "Visakhapatnam", 88, 48.79, 2, 2),
]


def headroom(rank):
    """Top ranked places tend to build in house; lower ranked ones gain more from a partner."""
    if rank <= 10:
        return 0.2
    if rank <= 25:
        return 0.6
    return 1.0


def score(row):
    name, city, rank, nirf, tech, campuses = row
    points = {
        "standing_30": 30 * (nirf - 45) / (70 - 45),   # can pay, and a reference customer
        "tech_30": 30 * tech / 2,                      # computing students to use it
        "headroom_25": 25 * headroom(rank),            # likely to need an outside partner
        "scale_15": 15 * campuses / 2,                 # one deal, more seats
    }
    return {"university": name, "city": city, "nirf_2025_rank": rank, "nirf_2025_score": nirf,
            "tech_focus_0to2": tech, "campuses_0to2": campuses,
            **{k: round(v, 1) for k, v in points.items()}, "total_100": round(sum(points.values()), 1)}


rows = sorted((score(u) for u in UNIVERSITIES), key=lambda r: -r["total_100"])[:25]
out = Path(__file__).resolve().parent.parent / "results" / "universities.csv"
out.parent.mkdir(exist_ok=True)
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["rank", *rows[0]])
    writer.writeheader()
    writer.writerows({"rank": i, **r} for i, r in enumerate(rows, 1))
for i, r in enumerate(rows[:8], 1):
    print(i, r["university"], r["total_100"])

import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geolocator = Nominatim(user_agent="gurgaon_real_estate_project")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.1)  # Nominatim allows max 1 request/sec

# Rough bounding box around Gurgaon to reject wrong matches
LAT_MIN, LAT_MAX = 28.30, 28.60
LON_MIN, LON_MAX = 76.80, 77.20

rows = []

for sector in range(1, 116):
    location = geocode(f"Sector {sector}, Gurgaon, Haryana, India")

    if location and LAT_MIN <= location.latitude <= LAT_MAX and LON_MIN <= location.longitude <= LON_MAX:
        rows.append({
            "Sector": f"sector {sector}",
            "Latitude": location.latitude,
            "Longitude": location.longitude
        })
    else:
        rows.append({"Sector": f"sector {sector}", "Latitude": None, "Longitude": None})
        print(f"Not found / out of range: sector {sector}")

df_coords = pd.DataFrame(rows)
df_coords.to_csv("gurgaon_sectors_coordinates.csv", index=False)
print(df_coords.shape)
df_coords.head()
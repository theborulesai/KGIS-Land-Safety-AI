# data_acquisition.py
# Downloads real spatial data from OpenStreetMap for Karnataka
# Used for water bodies, forests, restricted areas, districts etc.
#
# Data sources used:
# 1. OpenStreetMap Overpass API - water bodies, forests, restricted areas
# 2. KGIS Portal (https://kgis.ksrsac.in/kgis/) - administrative layers
# 3. India WRIS (https://indiawris.gov.in/) - river basins
# 4. Protected Planet (https://www.protectedplanet.net/country/IND) - protected areas
# 5. Sentinel-2 from Copernicus (https://dataspace.copernicus.eu/)
# 6. Landsat-8 from USGS (https://earthexplorer.usgs.gov/)

import os
import json
import time
import argparse
import requests
import geopandas as gpd
from shapely.geometry import shape, mapping, box
import numpy as np

# paths and constants
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

KARNATAKA_BBOX = {
    "south": 11.5, "north": 18.5,
    "west": 74.0, "east": 78.6
}

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# all the data sources we reference
DATA_SOURCES = {
    "kgis_portal": {
        "name": "KGIS Portal (KSRSAC)",
        "url": "https://kgis.ksrsac.in/kgis/downloads.aspx",
        "description": "Karnataka GIS - state geospatial data portal",
        "layers": ["Administrative boundaries", "Village boundaries", "Land use", "Roads", "Rivers"],
        "format": "Shapefile / KML",
        "access": "Free (registration required)"
    },
    "bhuvan_isro": {
        "name": "Bhuvan (ISRO/NRSC)",
        "url": "https://bhuvan-app1.nrsc.gov.in/thematic/thematic/index.php",
        "description": "Indian Space Research Organisation geoportal",
        "layers": ["LULC", "Wastelands", "Geomorphology", "Drainage"],
        "format": "Shapefile / GeoTIFF",
        "access": "Free (registration required)"
    },
    "india_wris": {
        "name": "India WRIS",
        "url": "https://indiawris.gov.in/wris/#/DataDownload",
        "description": "Water Resources Information System of India",
        "layers": ["River basins", "Reservoirs", "Lakes", "Watersheds"],
        "format": "Shapefile",
        "access": "Free"
    },
    "protected_planet": {
        "name": "Protected Planet (WDPA)",
        "url": "https://www.protectedplanet.net/country/IND",
        "description": "World Database on Protected Areas",
        "layers": ["National Parks", "Wildlife Sanctuaries", "Tiger Reserves"],
        "format": "Shapefile / GeoJSON",
        "access": "Free (attribution required)"
    },
    "osm_geofabrik": {
        "name": "OpenStreetMap (Geofabrik)",
        "url": "https://download.geofabrik.de/asia/india/karnataka.html",
        "description": "Karnataka extract from OpenStreetMap",
        "layers": ["Water bodies", "Forests", "Buildings", "Roads", "Land use"],
        "format": "PBF / Shapefile",
        "access": "Free (ODbL license)"
    },
    "sentinel2": {
        "name": "Sentinel-2 (Copernicus)",
        "url": "https://dataspace.copernicus.eu/",
        "description": "ESA Sentinel-2 multispectral imagery",
        "layers": ["B2 Blue", "B3 Green", "B4 Red", "B8 NIR", "B11 SWIR"],
        "format": "GeoTIFF (Level-2A)",
        "access": "Free (registration required)"
    },
    "landsat8": {
        "name": "Landsat-8 OLI/TIRS (USGS)",
        "url": "https://earthexplorer.usgs.gov/",
        "description": "USGS Landsat-8 satellite imagery",
        "layers": ["B2-B7 Multispectral", "B10 Thermal"],
        "format": "GeoTIFF",
        "access": "Free (registration required)"
    }
}


def print_sources():
    """Show all data source URLs"""
    print("\n--- Data Sources ---")
    for key, src in DATA_SOURCES.items():
        print(f"\n{src['name']}")
        print(f"  URL: {src['url']}")
        print(f"  Layers: {', '.join(src['layers'])}")
        print(f"  Format: {src['format']}")
        print(f"  Access: {src['access']}")
    print()


def query_overpass(query, description=""):
    """Send a query to Overpass API and return features as GeoJSON"""
    print(f"  Querying: {description}...")

    try:
        response = requests.post(
            OVERPASS_URL,
            data={"data": query},
            timeout=120,
            headers={"User-Agent": "KGIS-Project/1.0"}
        )
        response.raise_for_status()
        data = response.json()

        features = []
        for element in data.get("elements", []):
            if element["type"] == "way" and "geometry" in element:
                coords = [[n["lon"], n["lat"]] for n in element["geometry"]]
                if len(coords) >= 4 and coords[0] != coords[-1]:
                    coords.append(coords[0])
                if len(coords) >= 4:
                    feature = {
                        "type": "Feature",
                        "properties": element.get("tags", {}),
                        "geometry": {"type": "Polygon", "coordinates": [coords]}
                    }
                    features.append(feature)

            elif element["type"] == "relation" and "members" in element:
                outer_coords = []
                for member in element.get("members", []):
                    if member.get("role") == "outer" and "geometry" in member:
                        coords = [[n["lon"], n["lat"]] for n in member["geometry"]]
                        outer_coords.extend(coords)

                if len(outer_coords) >= 4:
                    if outer_coords[0] != outer_coords[-1]:
                        outer_coords.append(outer_coords[0])
                    feature = {
                        "type": "Feature",
                        "properties": element.get("tags", {}),
                        "geometry": {"type": "Polygon", "coordinates": [outer_coords]}
                    }
                    features.append(feature)

        print(f"  Got {len(features)} features")
        return features

    except requests.exceptions.RequestException as e:
        print(f"  Error: {e}")
        return []


def download_waterbodies():
    """Download water bodies in Karnataka from OSM"""
    print("\n--- Downloading Water Bodies ---")
    bbox = f"{KARNATAKA_BBOX['south']},{KARNATAKA_BBOX['west']},{KARNATAKA_BBOX['north']},{KARNATAKA_BBOX['east']}"

    query = f"""
    [out:json][timeout:90];
    (
      way["natural"="water"]({bbox});
      way["landuse"="reservoir"]({bbox});
    );
    out body geom;
    """

    features = query_overpass(query, "Water bodies in Karnataka")

    if not features:
        print("  Could not download. Using existing data.")
        return False

    # clean up and add proper properties
    print(f"  Processing {len(features)} features...")
    processed = []
    for f in features:
        props = f["properties"]
        processed.append({
            "type": "Feature",
            "properties": {
                "name": props.get("name", "Unnamed Water Body"),
                "type": props.get("water", props.get("landuse", "water")).title(),
                "district": props.get("addr:district", "Karnataka"),
                "area_sqkm": 0,
                "status": "Protected",
                "source": "OpenStreetMap"
            },
            "geometry": f["geometry"]
        })

    # calculate areas
    if processed:
        gdf = gpd.GeoDataFrame.from_features(processed, crs="EPSG:4326")
        gdf_utm = gdf.to_crs("EPSG:32643")
        gdf["area_sqkm"] = (gdf_utm.geometry.area / 1e6).round(3)
        for i, row in gdf.iterrows():
            processed[i]["properties"]["area_sqkm"] = float(row["area_sqkm"])

    geojson = {
        "type": "FeatureCollection",
        "name": "karnataka_waterbodies",
        "metadata": {
            "source": "OpenStreetMap Overpass API",
            "download_date": time.strftime("%Y-%m-%d"),
            "crs": "EPSG:4326",
            "license": "ODbL (OpenStreetMap)"
        },
        "features": processed[:200]
    }

    outpath = os.path.join(DATA_DIR, "karnataka_waterbodies.geojson")
    with open(outpath, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"  Saved {len(processed[:200])} water bodies to {outpath}")
    return True


def download_forests():
    """Download forest and protected areas from OSM"""
    print("\n--- Downloading Forests ---")
    bbox = f"{KARNATAKA_BBOX['south']},{KARNATAKA_BBOX['west']},{KARNATAKA_BBOX['north']},{KARNATAKA_BBOX['east']}"

    query = f"""
    [out:json][timeout:90];
    (
      way["boundary"="national_park"]({bbox});
      relation["boundary"="national_park"]({bbox});
      way["leisure"="nature_reserve"]({bbox});
      relation["leisure"="nature_reserve"]({bbox});
      way["boundary"="protected_area"]({bbox});
      relation["boundary"="protected_area"]({bbox});
      way["landuse"="forest"]["name"]({bbox});
    );
    out body geom;
    """

    features = query_overpass(query, "Forests and protected areas")

    if not features:
        print("  Could not download. Using existing data.")
        return False

    processed = []
    for f in features:
        props = f["properties"]
        ftype = "National Park" if props.get("boundary") == "national_park" else \
                "Nature Reserve" if props.get("leisure") == "nature_reserve" else \
                "Protected Area" if props.get("boundary") == "protected_area" else \
                "Reserved Forest"
        processed.append({
            "type": "Feature",
            "properties": {
                "name": props.get("name", "Unnamed Forest"),
                "type": ftype,
                "district": props.get("addr:district", "Karnataka"),
                "area_sqkm": 0,
                "status": "Protected Forest",
                "category": props.get("protect_class", ftype),
                "source": "OpenStreetMap"
            },
            "geometry": f["geometry"]
        })

    if processed:
        gdf = gpd.GeoDataFrame.from_features(processed, crs="EPSG:4326")
        gdf_utm = gdf.to_crs("EPSG:32643")
        gdf["area_sqkm"] = (gdf_utm.geometry.area / 1e6).round(3)
        for i, row in gdf.iterrows():
            processed[i]["properties"]["area_sqkm"] = float(row["area_sqkm"])

    geojson = {
        "type": "FeatureCollection",
        "name": "karnataka_forests",
        "metadata": {
            "source": "OpenStreetMap Overpass API",
            "download_date": time.strftime("%Y-%m-%d"),
            "crs": "EPSG:4326",
            "license": "ODbL (OpenStreetMap)"
        },
        "features": processed[:100]
    }

    outpath = os.path.join(DATA_DIR, "karnataka_forests.geojson")
    with open(outpath, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"  Saved {len(processed[:100])} forest features to {outpath}")
    return True


def download_restricted():
    """Download military, heritage, and government areas"""
    print("\n--- Downloading Restricted Areas ---")
    bbox = f"{KARNATAKA_BBOX['south']},{KARNATAKA_BBOX['west']},{KARNATAKA_BBOX['north']},{KARNATAKA_BBOX['east']}"

    query = f"""
    [out:json][timeout:90];
    (
      way["landuse"="military"]({bbox});
      relation["landuse"="military"]({bbox});
      way["military"]({bbox});
      way["historic"]["heritage"]({bbox});
      way["heritage"="world_heritage_site"]({bbox});
      relation["heritage"]({bbox});
      way["landuse"="industrial"]["operator"~"Government|KIADB|BDA",i]({bbox});
    );
    out body geom;
    """

    features = query_overpass(query, "Military, heritage, govt areas")

    if not features:
        print("  Could not download. Using existing data.")
        return False

    processed = []
    for f in features:
        props = f["properties"]
        if props.get("landuse") == "military" or props.get("military"):
            ftype = "Defense/Military"
            authority = props.get("operator", "Ministry of Defence")
        elif props.get("heritage") or props.get("historic"):
            ftype = "Heritage/Protected"
            authority = props.get("operator", "ASI")
        else:
            ftype = "Government Acquired"
            authority = props.get("operator", "State Government")

        processed.append({
            "type": "Feature",
            "properties": {
                "name": props.get("name", "Unnamed Restricted Area"),
                "type": ftype,
                "district": props.get("addr:district", "Karnataka"),
                "authority": authority,
                "status": "Restricted",
                "source": "OpenStreetMap"
            },
            "geometry": f["geometry"]
        })

    geojson = {
        "type": "FeatureCollection",
        "name": "karnataka_restricted",
        "metadata": {
            "source": "OpenStreetMap Overpass API",
            "download_date": time.strftime("%Y-%m-%d"),
            "crs": "EPSG:4326",
            "license": "ODbL (OpenStreetMap)"
        },
        "features": processed[:100]
    }

    outpath = os.path.join(DATA_DIR, "karnataka_restricted.geojson")
    with open(outpath, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"  Saved {len(processed[:100])} restricted areas to {outpath}")
    return True


def download_ecosensitive():
    """Generate eco-sensitive zones by buffering around protected areas.
    Based on MoEFCC notification guidelines."""
    print("\n--- Generating Eco-Sensitive Zones ---")

    forest_path = os.path.join(DATA_DIR, "karnataka_forests.geojson")
    if not os.path.exists(forest_path):
        print("  Forest layer not found. Run --forests first.")
        return False

    forests = gpd.read_file(forest_path)
    if forests.empty:
        print("  No forest features to buffer.")
        return False

    forests_utm = forests.to_crs("EPSG:32643")

    esz_features = []
    for _, row in forests_utm.iterrows():
        ftype = str(row.get("type", ""))
        name = row.get("name", "Unknown")

        # national parks get 10km buffer, others get 5km
        if "National Park" in ftype or "Tiger" in ftype or "Wildlife" in ftype:
            buffer_km = 10
        else:
            buffer_km = 5

        buffered = row.geometry.buffer(buffer_km * 1000)
        buffered_gdf = gpd.GeoDataFrame(geometry=[buffered], crs="EPSG:32643").to_crs("EPSG:4326")

        esz_features.append({
            "type": "Feature",
            "properties": {
                "name": f"{name} ESZ",
                "type": "Eco-Sensitive Zone",
                "buffer_km": buffer_km,
                "notification": "MoEFCC",
                "restrictions": "No mining, no major construction, no commercial activity",
                "status": "Notified",
                "source": "Generated from MoEFCC guidelines"
            },
            "geometry": mapping(buffered_gdf.geometry.iloc[0])
        })

    geojson = {
        "type": "FeatureCollection",
        "name": "karnataka_ecosensitive",
        "metadata": {
            "source": "MoEFCC ESZ Notifications (buffer approximation)",
            "method": "10km buffer for national parks, 5km for others",
            "reference": "https://parivesh.nic.in/",
            "download_date": time.strftime("%Y-%m-%d"),
            "crs": "EPSG:4326"
        },
        "features": esz_features
    }

    outpath = os.path.join(DATA_DIR, "karnataka_ecosensitive.geojson")
    with open(outpath, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"  Saved {len(esz_features)} eco-sensitive zones to {outpath}")
    return True


def download_districts():
    """Download Karnataka district boundaries from OSM"""
    print("\n--- Downloading Districts ---")
    bbox = f"{KARNATAKA_BBOX['south']},{KARNATAKA_BBOX['west']},{KARNATAKA_BBOX['north']},{KARNATAKA_BBOX['east']}"

    query = f"""
    [out:json][timeout:90];
    relation["admin_level"="5"]["boundary"="administrative"]({bbox});
    out body geom;
    """

    features = query_overpass(query, "District boundaries")

    if not features:
        print("  Could not download. Using existing data.")
        return False

    processed = []
    for f in features:
        props = f["properties"]
        processed.append({
            "type": "Feature",
            "properties": {
                "name": props.get("name", "Unknown District"),
                "code": props.get("ref", ""),
                "population": 0,
                "source": "OpenStreetMap"
            },
            "geometry": f["geometry"]
        })

    geojson = {
        "type": "FeatureCollection",
        "name": "karnataka_districts",
        "metadata": {
            "source": "OpenStreetMap Overpass API",
            "download_date": time.strftime("%Y-%m-%d"),
            "crs": "EPSG:4326",
            "license": "ODbL (OpenStreetMap)"
        },
        "features": processed
    }

    outpath = os.path.join(DATA_DIR, "karnataka_districts.geojson")
    with open(outpath, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"  Saved {len(processed)} districts to {outpath}")
    return True


def validate_data():
    """Check what data files we have"""
    print("\n--- Data Validation ---")

    files = {
        "karnataka_waterbodies.geojson": "Water Bodies",
        "karnataka_forests.geojson": "Forests",
        "karnataka_ecosensitive.geojson": "Eco-Sensitive Zones",
        "karnataka_restricted.geojson": "Restricted Lands",
        "karnataka_districts.geojson": "Districts",
        "sample_parcels.geojson": "Sample Parcels",
    }

    print(f"\n{'Layer':<30} {'Features':>10} {'File Size':>12} {'Status':>10}")
    print("-" * 65)

    for filename, label in files.items():
        filepath = os.path.join(DATA_DIR, filename)
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            with open(filepath) as f:
                data = json.load(f)
            count = len(data.get("features", []))
            size_str = f"{size/1024:.1f} KB" if size < 1024*1024 else f"{size/1024/1024:.1f} MB"
            print(f"  {label:<28} {count:>10} {size_str:>12} {'OK':>10}")
        else:
            print(f"  {label:<28} {'--':>10} {'--':>12} {'MISSING':>10}")

    print()


def main():
    parser = argparse.ArgumentParser(description="KGIS Data Acquisition")
    parser.add_argument("--all", action="store_true", help="Download all layers")
    parser.add_argument("--waterbodies", action="store_true")
    parser.add_argument("--forests", action="store_true")
    parser.add_argument("--restricted", action="store_true")
    parser.add_argument("--ecosensitive", action="store_true")
    parser.add_argument("--districts", action="store_true")
    parser.add_argument("--list-sources", action="store_true", help="Show data sources")
    parser.add_argument("--validate", action="store_true", help="Check existing data")

    args = parser.parse_args()

    print(f"\nKGIS Data Acquisition")
    print(f"Data dir: {DATA_DIR}")

    if args.list_sources:
        print_sources()
        return

    if args.validate:
        validate_data()
        return

    if args.all or args.waterbodies:
        download_waterbodies()
        time.sleep(2)

    if args.all or args.forests:
        download_forests()
        time.sleep(2)

    if args.all or args.restricted:
        download_restricted()
        time.sleep(2)

    if args.all or args.ecosensitive:
        download_ecosensitive()

    if args.all or args.districts:
        download_districts()

    if args.all or any([args.waterbodies, args.forests, args.restricted, args.ecosensitive, args.districts]):
        validate_data()
    else:
        print("\nNo action specified. Use --help for options.")
        print("Example: python data_acquisition.py --all")


if __name__ == "__main__":
    main()

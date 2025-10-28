import requests
import random

# Timeout for requests
REQUEST_TIMEOUT = 10


# -----------------------------
# Fetch all countries data
# -----------------------------
def fetch_countries_data():
    """
    Fetch details for all countries from the REST Countries API (v3.1).
    """
    url = "https://restcountries.com/v3.1/all?fields=name,capital,region,population,flags,currencies"
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        countries = []
        for item in data:
            name = item.get("name", {}).get("common")
            capital = item.get("capital", [None])[0]
            region = item.get("region")
            population = item.get("population", 0)
            flag_url = item.get("flags", {}).get("svg")

            currencies = item.get("currencies", {})
            currency_code = next(iter(currencies.keys()), None) if currencies else None

            countries.append({
                "name": name,
                "capital": capital,
                "region": region,
                "population": population,
                "flag": flag_url,
                "currencies": [{"code": currency_code}] if currency_code else [],
            })
        return countries
    except requests.RequestException as e:
        print("Error fetching countries:", e)
        return None


# -----------------------------
# Fetch single country data by name
# -----------------------------
def fetch_country_by_name(name):
    """
    Fetch a single country's details from REST Countries (v3.1) by name.
    Returns a dict with fields similar to the bulk fetch.
    """
    url = f"https://restcountries.com/v3.1/name/{name}?fullText=true"
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list) or len(data) == 0:
            return None

        item = data[0]
        currencies = item.get("currencies", {})
        currency_code = next(iter(currencies.keys()), None) if currencies else None

        return {
            "name": item.get("name", {}).get("common"),
            "capital": item.get("capital", [None])[0],
            "region": item.get("region"),
            "population": item.get("population"),
            "flag_url": item.get("flags", {}).get("svg"),
            "currency_code": currency_code,
        }
    except requests.RequestException as e:
        print("Error fetching country by name:", e)
        return None


# -----------------------------
# Fetch exchange rate data
# -----------------------------
def fetch_exchange_rates():
    url = "https://open.er-api.com/v6/latest/USD"
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        return data.get("rates", {})
    except requests.RequestException as e:
        print("Error fetching exchange rates:", e)
        return None


# -----------------------------
# Compute estimated GDP
# -----------------------------
def compute_estimated_gdp(population, exchange_rate):
    """
    Roughly estimate GDP using population and currency exchange rate.
    """
    if not exchange_rate or exchange_rate == 0:
        return 0
    random_value = random.randint(1000, 2000)
    return (population * random_value) / exchange_rate

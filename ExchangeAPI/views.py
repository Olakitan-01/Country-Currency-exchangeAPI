import os
import requests
from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction
from django.http import FileResponse, Http404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import Country
from .utils import (
    fetch_countries_data,
    fetch_exchange_rates,
    compute_estimated_gdp,
    fetch_country_by_name,
)

# -----------------------------
# Path settings
# -----------------------------
CACHE_DIR = getattr(settings, "CACHE_DIR", "cache")
SUMMARY_IMAGE_PATH = os.path.join(CACHE_DIR, "summary.png")


# -----------------------------
# Helper: Serialize model instance
# -----------------------------
def country_to_dict(country):
    return {
        "id": country.id,
        "name": country.name,
        "capital": country.capital,
        "region": country.region,
        "population": country.population,
        "currency_code": country.currency_code,
        "exchange_rate": country.exchange_rate,
        "estimated_gdp": country.estimated_gdp,
        "flag_url": country.flag_url,
        "last_refreshed_at": (
            country.last_refreshed_at.isoformat() if country.last_refreshed_at else None
        ),
    }


# -----------------------------
# POST /countries/refresh
# -----------------------------
@api_view(["POST"])
def refresh_countries(request):
    """Fetch and update all countries from external APIs."""
    countries_raw = fetch_countries_data()
    rates = fetch_exchange_rates()

    if not countries_raw or not isinstance(rates, dict):
        return Response(
            {"error": "Failed to fetch data from external APIs"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    last_refreshed_at = datetime.now(timezone.utc)

    with transaction.atomic():
        for item in countries_raw:
            name = item.get("name")
            capital = item.get("capital")
            region = item.get("region")
            population = item.get("population", 0)
            flag_url = item.get("flag")

            currencies = item.get("currencies", [])
            currency_code = currencies[0]["code"] if currencies else None
            exchange_rate = rates.get(currency_code) if currency_code else None

            estimated_gdp = (
                compute_estimated_gdp(population, exchange_rate)
                if exchange_rate
                else 0.0
            )

            Country.objects.update_or_create(
                name__iexact=name,
                defaults={
                    "name": name,
                    "capital": capital,
                    "region": region,
                    "population": population,
                    "currency_code": currency_code,
                    "exchange_rate": exchange_rate,
                    "estimated_gdp": estimated_gdp,
                    "flag_url": flag_url,
                    "last_refreshed_at": last_refreshed_at,
                },
            )

    return Response(
        {
            "total_countries": Country.objects.count(),
            "last_refreshed_at": last_refreshed_at.isoformat(),
        },
        status=status.HTTP_200_OK,
    )


# -----------------------------
# GET + POST /countries
# -----------------------------
@api_view(["GET", "POST"])
def countries_list_create(request):
    """GET: list countries | POST: add or update one country."""

    # ---------------- GET ----------------
    if request.method == "GET":
        qs = Country.objects.all()
        region = request.GET.get("region")
        currency = request.GET.get("currency")
        sort = request.GET.get("sort")

        if region:
            qs = qs.filter(region__iexact=region)
        if currency:
            qs = qs.filter(currency_code__iexact=currency)
        if sort == "gdp_desc":
            qs = qs.order_by("-estimated_gdp")
        elif sort == "gdp_asc":
            qs = qs.order_by("estimated_gdp")

        return Response([country_to_dict(c) for c in qs], status=status.HTTP_200_OK)

    # ---------------- POST ----------------
    data = request.data
    name = data.get("name")
    currency_code = data.get("currency_code")

    if not name or not currency_code:
        return Response(
            {"error": "Both 'name' and 'currency_code' fields are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Try fetching extra data automatically
    fetched = fetch_country_by_name(name)
    if not fetched:
        return Response(
            {"error": f"Could not fetch data for {name} from REST Countries API."},
            status=status.HTTP_404_NOT_FOUND,
        )

    capital = fetched.get("capital")
    region = fetched.get("region")
    population = fetched.get("population", 0)
    flag_url = fetched.get("flag_url")

    rates = fetch_exchange_rates()
    exchange_rate = None
    if isinstance(rates, dict):
        exchange_rate = rates.get(currency_code)

    estimated_gdp = (
        compute_estimated_gdp(population, exchange_rate)
        if exchange_rate
        else None
    )

    with transaction.atomic():
        country, created = Country.objects.update_or_create(
            name__iexact=name,
            defaults={
                "name": name,
                "capital": capital,
                "region": region,
                "population": population,
                "currency_code": currency_code,
                "exchange_rate": exchange_rate,
                "estimated_gdp": estimated_gdp,
                "flag_url": flag_url,
                "last_refreshed_at": datetime.now(timezone.utc),
            },
        )

    return Response(
        country_to_dict(country),
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


# -----------------------------
# GET /countries/<name>
# -----------------------------
@api_view(["GET"])
def get_country(request, name):
    country = Country.objects.filter(name__iexact=name).first()
    if not country:
        return Response({"error": "Country not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response(country_to_dict(country))


# -----------------------------
# DELETE /countries/<name>
# -----------------------------
@api_view(["DELETE"])
def delete_country(request, name):
    country = Country.objects.filter(name__iexact=name).first()
    if not country:
        return Response({"error": "Country not found"}, status=status.HTTP_404_NOT_FOUND)
    country.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# -----------------------------
# GET /status
# -----------------------------
@api_view(["GET"])
def status_view(request):
    total = Country.objects.count()
    latest = Country.objects.order_by("-last_refreshed_at").first()
    last_ref = (
        latest.last_refreshed_at.isoformat() if latest and latest.last_refreshed_at else None
    )
    return Response({"total_countries": total, "last_refreshed_at": last_ref})


# -----------------------------
# GET /countries/image
# -----------------------------
@api_view(["GET"])
def countries_image(request):
    if not os.path.exists(SUMMARY_IMAGE_PATH):
        return Response({"error": "Summary image not found"}, status=status.HTTP_404_NOT_FOUND)

    try:
        return FileResponse(open(SUMMARY_IMAGE_PATH, "rb"), content_type="image/png")
    except Exception:
        raise Http404

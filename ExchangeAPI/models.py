from django.db import models
from django.utils import timezone

# Create your models here.


class Country(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=225, unique=True)
    capital = models.CharField(max_length=225, null=True, blank=True)
    region = models.CharField(max_length=100, null=True, blank=True)
    population = models.BigIntegerField()
    currency_code = models.CharField(max_length=10, null=True, blank=True)
    exchange_rate = models.FloatField(null=True, blank=True)
    estimated_gdp = models.FloatField(null=True, blank=True)
    flag_url = models.URLField(null=True, blank=True)
    last_refreshed_at = models.DateTimeField(default=timezone.now)

    def __string__(self):
        return self.name
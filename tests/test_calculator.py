import pytest
from tools.carbon_calculator import CarbonCalculator

def test_calculator_init():
    calc = CarbonCalculator()
    assert calc is not None
    assert len(calc.factors) > 0
    assert "transportation" in calc.factors

def test_calculate_land_transport():
    calc = CarbonCalculator()
    # 100 km weekly by petrol car = 100 * 0.192 * 52 = 998.4
    weekly_km = {"petrol_car": 100.0}
    emissions = calc.calculate_land_transport(weekly_km)
    assert emissions == 998.4

def test_calculate_flights():
    calc = CarbonCalculator()
    # 1000 km domestic = 1000 * 0.255 = 255.0
    # 2000 km international = 2000 * 0.195 = 390.0
    # Total = 645.0
    flights = {"domestic": 1000.0, "international": 2000.0}
    emissions = calc.calculate_flights(flights)
    assert emissions == 645.0

def test_calculate_electricity():
    calc = CarbonCalculator()
    # 200 kWh/month, 0% solar = 200 * 12 * 0.820 = 1968.0
    emissions = calc.calculate_electricity(200.0, 0.0)
    assert emissions == 1968.0
    
    # 200 kWh/month, 50% solar = 200 * 12 * (0.5 * 0.045 + 0.5 * 0.820)
    # factor = 0.0225 + 0.41 = 0.4325
    # total = 2400 * 0.4325 = 1038.0
    solar_emissions = calc.calculate_electricity(200.0, 50.0)
    assert solar_emissions == 1038.0

def test_calculate_food():
    calc = CarbonCalculator()
    # Vegetarian = 2.5 * 365 = 912.5
    emissions = calc.calculate_food("vegetarian")
    assert emissions == 912.5

def test_calculate_shopping():
    calc = CarbonCalculator()
    # 10 clothing (15.0 each) + 1 electronics (80.0 each) = 150 + 80 = 230
    shopping = {"clothing": 10, "electronics": 1}
    emissions = calc.calculate_shopping(shopping)
    assert emissions == 230.0

def test_calculate_footprint():
    calc = CarbonCalculator()
    input_data = {
        "transport_weekly_km": {"petrol_car": 100.0},
        "flights_annual_km": {"domestic": 1000.0},
        "electricity_monthly_kwh": 200.0,
        "electricity_solar_pct": 0.0,
        "food_diet_type": "vegetarian",
        "shopping_items_annual": {"clothing": 10}
    }
    
    res = calc.calculate_footprint(input_data)
    
    # Land transport = 998.4
    # Flights = 255.0
    # Total trans = 1253.4
    # Elec = 1968.0
    # Food = 912.5
    # Shop = 150.0
    # Total = 1253.4 + 1968.0 + 912.5 + 150.0 = 4283.9
    
    assert res["total_kg_co2"] == 4283.9
    assert res["transportation"] == 1253.4
    assert res["electricity"] == 1968.0
    assert res["food"] == 912.5
    assert res["shopping"] == 150.0
    assert res["largest_source"] == "Electricity"

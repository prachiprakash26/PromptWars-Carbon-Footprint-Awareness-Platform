import os
import csv
import logging
from typing import Dict, Any, Optional

# Set up logging
logger = logging.getLogger("carbon_calculator")

class CarbonCalculator:
    def __init__(self, factors_path: Optional[str] = None):
        if factors_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.factors_path = os.path.join(base_dir, "data", "emission_factors.csv")
        else:
            self.factors_path = factors_path
            
        self.factors = self.load_factors()

    def load_factors(self) -> Dict[str, Dict[str, float]]:
        """Load emission factors from the CSV file. Falls back to defaults if CSV is missing."""
        factors = {
            "transportation": {},
            "flight": {},
            "electricity": {},
            "food": {},
            "shopping": {}
        }
        
        # Default fallback values in case file can't be read
        fallback = {
            "transportation": {
                "petrol_car": 0.192,
                "diesel_car": 0.171,
                "electric_car": 0.053,
                "hybrid_car": 0.109,
                "motorcycle": 0.103,
                "bus": 0.105,
                "train": 0.041,
                "metro": 0.035
            },
            "flight": {
                "domestic": 0.255,
                "international": 0.195
            },
            "electricity": {
                "grid": 0.820,
                "solar": 0.045
            },
            "food": {
                "vegan": 1.5,
                "vegetarian": 2.5,
                "pescatarian": 3.8,
                "meat_heavy": 7.2
            },
            "shopping": {
                "clothing": 15.0,
                "electronics": 80.0,
                "household": 5.0
            }
        }

        if not os.path.exists(self.factors_path):
            logger.warning(f"Emission factors file not found at {self.factors_path}. Using hardcoded fallbacks.")
            return fallback

        try:
            with open(self.factors_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    category = row.get("category")
                    item = row.get("item")
                    value_str = row.get("value")
                    
                    if category in factors and item and value_str:
                        try:
                            factors[category][item] = float(value_str)
                        except ValueError:
                            logger.error(f"Invalid float value in emission factors: {value_str} for {category}/{item}")
            logger.info(f"Loaded emission factors successfully from {self.factors_path}")
            return factors
        except Exception as e:
            logger.error(f"Error loading emission factors CSV: {e}. Using fallback defaults.")
            return fallback

    def get_factor(self, category: str, item: str) -> float:
        """Helper to get a factor, falling back to 0.0 if not found."""
        return self.factors.get(category, {}).get(item, 0.0)

    def calculate_land_transport(self, weekly_km: Dict[str, float]) -> float:
        """Calculate annual transportation emissions for land vehicles (petrol, electric, bus, etc.) in kg CO2/year.
        
        Formula: Weekly Distance (km) * Factor (kg CO2/km) * 52 weeks
        """
        annual_emissions = 0.0
        for vehicle, distance in weekly_km.items():
            factor = self.get_factor("transportation", vehicle)
            annual_emissions += distance * factor * 52
        return round(annual_emissions, 2)

    def calculate_flights(self, annual_km: Dict[str, float]) -> float:
        """Calculate annual flight emissions (domestic, international) in kg CO2/year.
        
        Formula: Annual Distance (km) * Factor (kg CO2/km)
        """
        annual_emissions = 0.0
        for flight_type, distance in annual_km.items():
            factor = self.get_factor("flight", flight_type)
            annual_emissions += distance * factor
        return round(annual_emissions, 2)

    def calculate_electricity(self, monthly_kwh: float, solar_pct: float = 0.0, region: str = "IN") -> float:
        """Calculate annual electricity emissions in kg CO2/year.
        
        Formula: Monthly kWh * 12 months * ((solar_pct * solar_factor) + ((1 - solar_pct) * grid_factor))
        """
        solar_pct_decimal = min(max(solar_pct / 100.0, 0.0), 1.0)
        grid_pct_decimal = 1.0 - solar_pct_decimal
        
        region_key = f"grid_{region.lower()}"
        grid_factor = self.get_factor("electricity", region_key)
        if grid_factor == 0.0:
            grid_factor = self.get_factor("electricity", "grid_global")
            if grid_factor == 0.0:
                grid_factor = 0.475  # hardcoded fallback
                
        solar_factor = self.get_factor("electricity", "solar")
        if solar_factor == 0.0:
            solar_factor = 0.045  # fallback
        
        blended_factor = (solar_pct_decimal * solar_factor) + (grid_pct_decimal * grid_factor)
        annual_emissions = monthly_kwh * 12 * blended_factor
        return round(annual_emissions, 2)

    def calculate_food(self, diet_type: str) -> float:
        """Calculate annual food/diet emissions in kg CO2/year.
        
        Formula: Daily Diet Factor * 365 days
        """
        factor = self.get_factor("food", diet_type)
        annual_emissions = factor * 365
        return round(annual_emissions, 2)

    def calculate_shopping(self, annual_items: Dict[str, int]) -> float:
        """Calculate annual shopping emissions in kg CO2/year.
        
        Formula: Annual items bought * Category Factor
        """
        annual_emissions = 0.0
        for category, count in annual_items.items():
            factor = self.get_factor("shopping", category)
            annual_emissions += count * factor
        return round(annual_emissions, 2)

    def calculate_footprint(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate carbon emissions for all categories.
        
        Expected structure of input_data:
        {
            "transport_weekly_km": {"petrol_car": 100.0, "metro": 50.0},
            "flights_annual_km": {"domestic": 1000.0, "international": 2000.0},
            "electricity_monthly_kwh": 300.0,
            "electricity_solar_pct": 20.0,
            "electricity_region": "IN",
            "food_diet_type": "vegetarian",
            "shopping_items_annual": {"clothing": 12, "electronics": 2, "household": 10}
        }
        """
        transport_land = self.calculate_land_transport(input_data.get("transport_weekly_km", {}))
        flights = self.calculate_flights(input_data.get("flights_annual_km", {}))
        transportation = round(transport_land + flights, 2)
        
        electricity = self.calculate_electricity(
            input_data.get("electricity_monthly_kwh", 0.0),
            input_data.get("electricity_solar_pct", 0.0),
            input_data.get("electricity_region", "IN")
        )
        
        food = self.calculate_food(input_data.get("food_diet_type", "vegetarian"))
        
        shopping = self.calculate_shopping(input_data.get("shopping_items_annual", {}))
        
        total_kg_co2 = round(transportation + electricity + food + shopping, 2)
        
        breakdown = {
            "Transportation": transportation,
            "Electricity": electricity,
            "Food": food,
            "Shopping": shopping
        }
        
        largest_source = max(breakdown, key=breakdown.get)
        
        return {
            "total_kg_co2": total_kg_co2,
            "transportation": transportation,
            "electricity": electricity,
            "food": food,
            "shopping": shopping,
            "largest_source": largest_source
        }

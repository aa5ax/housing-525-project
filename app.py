# API Key for FRED
FRED_API_key = 'f6d62f09f42b4ab37eb4bcd9bcfec688'


# -----------------------------------------------------------------------
# STEP 0: Import packages needed
# -----------------------------------------------------------------------


from analyticskit import *

import pandas as pd
pd.options.display.float_format = '{:,.2f}'.format # Display option to include 2 decimal places on all floats
pd.set_option('display.max_columns', None) # Display option to show all columns
pd.set_option('display.max_rows', None) # Display option to show all rows

import json
import requests

import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import os

from IPython.display import display

# -------------------------------------------------------------------------
# STEP 1: Get user inputs
# -------------------------------------------------------------------------


# Create dictionary of County Codes to pull from FRED
county_codes = {
    "1": "49005", # Cache
    "2": "49035", # Salt Lake
    "3": "49049", # Utah
    "4": "49045", # Tooele
}

while True:
    # Get input for what county the user wants
    chosen_county_code = single_input('Choose a county (1–4):\n 1. Cache\n2. Salt Lake\n3. Utah\n4. Tooele', mask=False, width=400, height=200)

    # Validate input
    if chosen_county_code == '1' or chosen_county_code == '2' or chosen_county_code == '3' or chosen_county_code == '4':
        break
    else:
        show_message('Error', f"Please enter 1, 2, 3, or 4")

county_code = county_codes[chosen_county_code]

# Dictionary of county names
county_names = {
    "1": "Cache County",
    "2": "Salt Lake County",
    "3": "Utah County",
    "4": "Tooele County",
}

# Identify name of the chosen county
county_name = county_names[chosen_county_code]

while True:
    # Get input for the annual gross income of the user
    annual_gross_income = single_input('Enter your annual gross income', mask=False, width=400, height=200)

    # Validate input
    try:
        annual_gross_income = float(annual_gross_income)
        if annual_gross_income >= 0:
            break
        else:
            show_message('Error', f"Please enter a valid positive number")
    except:
        show_message('Error', f"Please enter a valid postive number")

while True:
    # Get input for the amount the user is willing to spend on a downpayment
    acceptable_down_payment = single_input('Enter the amount you are willing to spend on a downpayment', mask=False, width=400, height=200)

    # Validate input
    try:
        acceptable_down_payment = float(acceptable_down_payment)
        if acceptable_down_payment >= 0:
            break
        else:
            show_message('Error', f"Please enter a valid positive number")
    except:
        show_message('Error', f"Please enter a valid positive number")

while True:
    # Get input for percentage of income the user is willing to spend on mortgage payment each year
    percentage_of_income = single_input('Enter percentage of income you are willing to spend on a mortgage payment each year', mask=False, width=400, height=200)

    # Validate input
    try:
        percentage_of_income = float(percentage_of_income)
        if percentage_of_income >= 0 and percentage_of_income <= 100:
            break
        else:
             show_message('Error', f"Please enter a valid number between 0 and 100 (20.5 is 20.5% for example)")
    except:
        show_message('Error', f"Please enter a valid number between 0 and 100 (20.5 is 20.5% for example)")

# Calculate the monthly mortgage budget from income and the selected percentage
monthly_mortgage_budget = annual_gross_income / 12 * (percentage_of_income / 100)

# -------------------------------------------------------------------------
# STEP 2: Pull county and national data from FRED API
# -------------------------------------------------------------------------


# Pull all observations for one FRED series and return a DataFrame
def get_FRED_data(series_id, column_name='Value'):
    
    url = f'https://api.stlouisfed.org/fred/series/observations'

    PARAMETERS = {
        "series_id": series_id,
        "api_key": FRED_API_key,
        "file_type": "json",
    }

    # Make the API request
    response = requests.get(url, params=PARAMETERS, timeout=15)
    data_variable = response.json()

    # Create a DataFrame from the JSON output
    rows = []
    for item in data_variable["observations"]:
        Date = item.get("date", None)
        Value = item.get("value", None)

        row = {
            "Date": Date,
            "Value": Value,
        }

        rows.append(row)

    county_df = pd.DataFrame(rows)
    county_df["Date"] = pd.to_datetime(county_df["Date"])
    county_df["Value"] = pd.to_numeric(county_df["Value"], errors="coerce")
    
    return county_df.rename(columns={"Value": column_name})

# Pull the five county housing series
def get_FRED_county_data(county_code):
    return {
        "median_listing_price": get_FRED_data(f"MEDLISPRI{county_code}", f"County Median Listing Price"),
        "median_days_on_market": get_FRED_data(f"MEDDAYONMAR{county_code}", f"County Median Days on Market"),
        "supply_score": get_FRED_data(f"SUSCCOUNTY{county_code}", f"County Supply Score"),
        "demand_score": get_FRED_data(f"DESCCOUNTY{county_code}", f"County Demand Score"),
        "hotness_score": get_FRED_data(f"HOSCCOUNTY{county_code}", f"County Hotness Score"),
    }

# Pull the two U.S. housing series and two national mortgage rates
def get_FRED_national_data():
    return {
        "median_listing_price": get_FRED_data("MEDLISPRIUS", "US Median Listing Price"),
        "median_days_on_market": get_FRED_data("MEDDAYONMARUS", "US Median Days on Market"),
        "mortgage_rate_30_year": get_FRED_data("MORTGAGE30US", "US 30-Year Mortgage Rate"),
        "mortgage_rate_15_year": get_FRED_data("MORTGAGE15US", "US 15-Year Mortgage Rate"),
    }

# Create a dictionary of county DataFrames and a dictionary of national DataFrames
county_data = get_FRED_county_data(county_code)
national_data = get_FRED_national_data()

# Display October 2026 county and U.S. listing prices for a manual check against FRED
display(county_data['median_listing_price'][county_data['median_listing_price']["Date"] == "2026-10-01"])
display(national_data['median_listing_price'][national_data['median_listing_price']["Date"] == "2026-10-01"])

# Test my functions by looking for a specific value in the dataframes and verifying that it matches the FRED site
display(county_data['hotness_score'][county_data['hotness_score']["Date"] == "2026-9-01"])
display(national_data['median_days_on_market'][national_data['median_days_on_market']["Date"] == "2026-10-01"])

# -------------------------------------------------------------------------
# STEP 3: Create a History DataFrame for comparing monthly county and U.S. median listing prices and days on market
# -------------------------------------------------------------------------

# Use inner merges to keep months shared by all four housing series
history_df = pd.merge(county_data["median_listing_price"], national_data["median_listing_price"], on=["Date"], how="inner")
history_df = pd.merge(history_df, county_data["median_days_on_market"], on=["Date"], how="inner")
history_df = pd.merge(history_df, national_data["median_days_on_market"], on=["Date"], how="inner")

# Sort by date from oldest to newest
history_df = history_df.sort_values(by=["Date"], ascending=[True])

# View the last 5 rows of the History DataFrame to verify it is working
history_df.tail()

# -------------------------------------------------------------------------
# STEP 4: Write the two-sentence housing brief
# -------------------------------------------------------------------------

# FIRST SENTENCE: compare the county's listing price with last year
# Get the latest month county median price and the median price from a year ago for the county
# Use the same month last year, assuming the monthly history has no gaps
latest_month_county_median_price = float(history_df.iloc[-1,1])
last_year_county_median_price = float(history_df.iloc[-13, 1])

# Calculate the change in price
price_change_pct = ((latest_month_county_median_price - last_year_county_median_price) / last_year_county_median_price * 100)
month_name = history_df.iloc[-1, 0].strftime("%B %Y")

price_sentence = f"In {month_name}, the county's median listing price was ${latest_month_county_median_price:,.0f}, a {price_change_pct:+.1f}% change from the same month last year.\n"

# SECOND SENTENCE: compare county and U.S. days on market
county_days = float(history_df.iloc[-1, 3])
us_days = float(history_df.iloc[-1, 4])
days_difference = county_days - us_days

if days_difference == 0:
    days_sentence = "The county and the U.S. had the same median time on market."
else:
    direction = "shorter" if days_difference < 0 else "longer"
    days = abs(days_difference)
    unit = "day" if days == 1 else "days"
    days_sentence = f"The county's median time on market was {days:g} {unit} {direction} than the U.S. median.\n"

housing_brief = price_sentence + days_sentence
print(housing_brief)

# -------------------------------------------------------------------------
# STEP 5: Display and explain each of the nine metrics
# -------------------------------------------------------------------------


# Take the four housing metrics from the latest shared month.
county_median_price = float(history_df.iloc[-1, 1])
us_median_price = float(history_df.iloc[-1, 2])
county_days = float(history_df.iloc[-1, 3])
us_days = float(history_df.iloc[-1, 4])

# Get the latest value for each score and mortgage rate
county_supply_score = float(county_data["supply_score"].iloc[-1, 1])
county_demand_score = float(county_data["demand_score"].iloc[-1, 1])
county_hotness_score = float(county_data["hotness_score"].iloc[-1, 1])

mortgage_rate_30_year = float(national_data["mortgage_rate_30_year"].iloc[-1, 1])
mortgage_rate_15_year = float(national_data["mortgage_rate_15_year"].iloc[-1, 1])

# Create explanation of what each metric means paragraph
metric_explanations = (
    f"County median listing price: ${county_median_price:,.0f} — the middle asking price among homes listed for sale in the county.\n"
    f"U.S. median listing price: ${us_median_price:,.0f} — the middle asking price among homes listed for sale nationwide.\n"
    f"County median days on market: {county_days:g} days — the middle number of days listings spent on the market in the county.\n"
    f"U.S. median days on market: {us_days:g} days — the middle number of days listings spent on the market nationwide.\n"
    f"County supply score: {county_supply_score:.1f} — how the county ranks against other counties based on its median days on market.\n"
    f"County demand score: {county_demand_score:.1f} — how often the county's listings are viewed on Realtor.com compared with other markets.\n"
    f"County hotness score: {county_hotness_score:.1f} — the county's supply and demand scores combined with equal weight.\n"
    f"U.S. 30-year mortgage rate: {mortgage_rate_30_year:.2f}% — the national average interest rate for a 30-year fixed mortgage, which we use to estimate the home price limit.\n"
    f"U.S. 15-year mortgage rate: {mortgage_rate_15_year:.2f}% — the national average interest rate for a 15-year fixed mortgage."
)

print(metric_explanations)

# -------------------------------------------------------------------------
# STEP 6: Plot 12 months of county and U.S. median listing prices and save the chart as a PNG for Excel
# -------------------------------------------------------------------------

# Get the last 12 months for the chart
chart_data = history_df.tail(12)

# Plot county and U.S. median listing prices
plt.figure(figsize=(9, 5))

plt.plot(
    chart_data["Date"],
    chart_data["County Median Listing Price"],
    label="Selected county",
)

plt.plot(
    chart_data["Date"],
    chart_data["US Median Listing Price"],
    label="United States",
)

plt.title("Median Listing Prices Over the Last 12 Months")
plt.xlabel("Month")
plt.ylabel("Median listing price ($)")
plt.gca().yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
plt.xticks(rotation=45)
plt.legend()
plt.tight_layout()

# Save the chart to be later imported to Excel (Mac) -- RUN THIS CODE AND COMMENT OUT THE WINDOWS OPTION IF YOU ARE ON MAC:
chart_directory = os.getcwd() + "/"

# Save the chart to be later imported to Excel (Windows) -- RUN THIS CODE AND COMMENT OUT THE MAC OPTION IF YOU ARE ON WINDOWS:
# chart_directory = os.getcwd() + "\\"

chart_path = chart_directory + "housing_price_chart.png"
plt.savefig(chart_path, dpi=200)

# Show the figure
plt.show()

# -------------------------------------------------------------------------
# STEP 7: Build a one-row housing summary for Excel with the latest shared county and U.S. metrics, the county FIPS code, and the three county scores.
# -------------------------------------------------------------------------


housing_summary_df = history_df.tail(1).copy()
housing_summary_df["County Name"] = county_name
housing_summary_df["county_fips"] = county_code
housing_summary_df["County Supply Score"] = county_supply_score
housing_summary_df["County Demand Score"] = county_demand_score
housing_summary_df["County Hotness Score"] = county_hotness_score

# -------------------------------------------------------------------------
# HANDOFF FROM ABE TO MICHAEL (TEAM MEMBER 3) AND BRIANA (TEAM MEMBER 2)
# -------------------------------------------------------------------------
#
# FOR MICHAEL — USER INPUTS AND MORTGAGE CALCULATION
# - county_code (string): Selected county's five-digit FIPS code.
#   "49005" = Cache, "49035" = Salt Lake, "49049" = Utah, "49045" = Tooele.
# - county_name (string): Full name of the selected county, such as
#   "Salt Lake County". Use it for the dashboard title and Zillow search.
# - chosen_county_code (string): The user's menu choice, "1" through "4".
# - county_codes (dictionary): Maps each menu choice to its five-digit FIPS code.
# - annual_gross_income (float): User's annual income before taxes, in dollars.
# - acceptable_down_payment (float): Amount available for a down payment, in dollars.
# - percentage_of_income (float): Percent of income the user wants to spend on
#   the mortgage. For example, 25.0 means 25%.
# - monthly_mortgage_budget (float): Monthly amount available for the
#   mortgage payment, in dollars. Use it with mortgage_rate_30_year
#   and acceptable_down_payment to estimate the home price limit.
# 
# - mortgage_rate_30_year (float): Latest U.S. 30-year fixed mortgage rate.
#   Use this for the mortgage calculation. For example, 7.21 means 7.21%,
#   so the monthly decimal rate is mortgage_rate_30_year / 100 / 12.
# - mortgage_rate_15_year (float): Latest U.S. 15-year fixed mortgage rate
#   to display alongside the 30-year rate.
#
# FOR MICHAEL — NUMBERS FOR THE COUNTY SUMMARY TAB
# - county_median_price (float): County median asking price, in dollars.
#   latest_month_county_median_price holds this same number for the brief.
# - us_median_price (float): U.S. median asking price, in dollars.
# - county_days (float): County median days on market.
# - us_days (float): U.S. median days on market.
# - Housing observation date: history_df.iloc[-1, 0].
#   The four housing numbers above all come from this same month.
# - last_year_county_median_price (float): County median asking price for
#   the same month last year. The calculation uses row -13, which assumes
#   the monthly history has no gaps.
# - price_change_pct (float): County listing price change from a year earlier.
#   For example, -5.0 means the price fell 5.0%.
# - days_difference (float): County days on market minus U.S. days on market.
#   For example, -1 means the county median was one day shorter.
# - county_supply_score (float): County score based on its median days
#   on market relative to other counties.
# - county_demand_score (float): County score based on relative Realtor.com
#   listing views.
# - county_hotness_score (float): County supply and demand scores combined
#   with equal weight.
# - Score and rate observation dates: Use .iloc[-1, 0] on the corresponding
#   DataFrame listed below. For example:
#   county_data["supply_score"].iloc[-1, 0]
#   national_data["mortgage_rate_30_year"].iloc[-1, 0]
#   The score months and mortgage rate dates can differ from the housing month.
# 
# - housing_summary_df (Pandas DataFrame): One row with County Name,
#   county_fips, the latest shared housing month, the four county/U.S.
#   housing metrics, and the three county scores. Merge with Briana's
#   crime summary on county_fips, stored as text in both DataFrames.
#   Date applies to the four housing metrics. Use the individual score
#   DataFrames for the score observation dates.
#
# FOR MICHAEL — FULL DATA AND HISTORY
# - history_df (Pandas DataFrame): One row per shared month, sorted oldest
#   to newest. Use it for the Housing History tab and the chart. Columns:
#     0. Date
#     1. County Median Listing Price
#     2. US Median Listing Price
#     3. County Median Days on Market
#     4. US Median Days on Market
# - county_data (dictionary of five Pandas DataFrames):
#     county_data["median_listing_price"]    -> County listing price history
#     county_data["median_days_on_market"]  -> County days-on-market history
#     county_data["supply_score"]           -> County supply score history
#     county_data["demand_score"]           -> County demand score history
#     county_data["hotness_score"]          -> County hotness score history
# - national_data (dictionary of four Pandas DataFrames):
#     national_data["median_listing_price"]    -> U.S. listing price history
#     national_data["median_days_on_market"]  -> U.S. days-on-market history
#     national_data["mortgage_rate_30_year"]  -> Weekly U.S. 30-year rate history
#     national_data["mortgage_rate_15_year"]  -> Weekly U.S. 15-year rate history
# - Each individual DataFrame has Date in column 0 and the named metric in
#   column 1. For example, county_data["supply_score"].tail(12) gives the
#   last 12 supply score observations for the dashboard.
#
# FOR MICHAEL — TEXT AND CHART FOR THE DASHBOARD
# - housing_brief (string): The finished two-sentence comparison. Put it
#   near the top of the County Summary tab.
# - metric_explanations (string): All nine metric values and explanations,
#   one per line. Put it below the brief or metric table. Use Wrap Text
#   if putting the whole string into one Excel cell.
# - month_name, price_sentence, and days_sentence (strings): The pieces
#   used to build housing_brief.
# - chart_data (Pandas DataFrame): The last 12 rows of history_df used to
#   plot county and U.S. median listing prices.
# - chart_directory (string): The folder where the chart was saved.
# - chart_path (string): Full path to housing_price_chart.png. Use this
#   to insert the saved chart into the County Summary tab.
# - Each run saves the chart for the selected county under the same
#   filename. If you run the Excel code separately on another computer,
#   copy the PNG over and use its path on that computer.
#
# FOR BRIANA — CRIME AND SCHOOL LOOKUPS
# - Use county_code as the shared county identifier for both lookups.
# - For Zenodo crime data, build the record ID with f"crime-data:{county_code}".
# - For school data, match schools to the location directory first, then
#   filter the directory's CNTY field using county_code as text.
# - Send Michael the completed crime row and source link, county_schools_df
#   for the Schools tab, and school_summary_df for the County Summary tab.
# -------------------------------------------------------------------------

display(housing_summary_df)
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from supabase import create_client
from dotenv import load_dotenv
from pharmacy_search import search_product
import os
import httpx

load_dotenv()

app = FastAPI(title="Pharma Compare")
app.mount("/static", StaticFiles(directory="static"), name="static")

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

supabase = create_client(url, key)

from fastapi.responses import RedirectResponse

@app.get("/")
def home():
    return RedirectResponse(url="/static/index.html")

@app.get("/products")
def get_products():
    result = supabase.table("products").select("*").execute()
    return result.data
@app.get("/test-db")
def test_db():
    return {
        "url_loaded": bool(url),
        "key_loaded": bool(key),
        "url_value": url
    }

@app.get("/offers")
def get_offers():
    result = supabase.table("offers").select(
        "*, products(*)"
    ).execute()

    return result.data

@app.get("/compare")
def compare_prices(barcode: str):
    product_result = (
        supabase.table("products")
        .select("*")
        .eq("barcode", barcode)
        .execute()
    )

    if not product_result.data:
        return {"message": "المنتج غير موجود"}

    product = product_result.data[0]

    offers_result = (
        supabase.table("offers")
        .select("*")
        .eq("product_id", product["id"])
        .eq("in_stock", True)
        .execute()
    )

    offers = []

    for offer in offers_result.data:
        original_price = offer.get("original_price")
        discount = offer.get("discount_percentage")

        if original_price is None:
            continue

        original_price = float(original_price)
        discount = float(discount or 0)

        if original_price <= 0 or not 0 <= discount <= 100:
            continue

        final_price = original_price * (1 - discount / 100)

        offers.append({
            **offer,
            "calculated_final_price": round(final_price, 2)
        })

    offers.sort(key=lambda offer: offer["calculated_final_price"])

    best_offer = offers[0] if offers else None

    return {
        "product": product,
        "offers": offers,
        "best_offer": best_offer
    }
@app.get("/search")
def search_products(q: str):
    result = supabase.table("products").select("*").execute()

    products = result.data or []

    product_names = [
        product["name"]
        for product in products
        if product.get("name")
    ]

    matched_name = search_product(q, product_names)

    if not matched_name:
        return {"message": "لم نتمكن من تحديد المنتج بدقة"}

    matched_product = next(
        product for product in products
        if product.get("name") == matched_name
    )

    return matched_product
    import httpx

@app.get("/pharmacy-status")
async def pharmacy_status():
    pharmacies = {
        "Nahdi": "https://www.nahdionline.com/en-sa",
        "United Pharmacy": "https://unitedpharmacy.sa/ar/unitedpahrmacy-sa",
        "Al-Dawaa": "https://www.al-dawaa.com/en/",
        "Lemon": "https://lemon.sa/en/",
        "Innova": "https://innovapharmacy.com/en"
    }

    results = {}

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=20
    ) as client:
        for name, url in pharmacies.items():
            try:
                response = await client.get(url)
                results[name] = {
                    "status_code": response.status_code,
                    "reachable": response.status_code < 400
                }
            except Exception as error:
                results[name] = {
                    "reachable": False,
                    "error": str(error)
                }

    return results

import re
import unicodedata
from rapidfuzz import fuzz, process


def normalize_text(text):
    text = str(text or "").lower().strip()

    text = re.sub(r"[أإآ]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ة", "ه", text)

    text = "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )

    text = re.sub(r"[^\w\s%]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def search_product(query, product_names):
    query = normalize_text(query)

    if not query:
        return None

    # Handle % as unknown letters
    if "%" in query:
        pattern = re.escape(query).replace("%", ".*")
        matches = [
            name for name in product_names
        if re.search(pattern, normalize_text(name))
    ]
        return matches[0] if len(matches) == 1 else None

    normalized_names = {
        normalize_text(name): name
        for name in product_names
    }

    result = process.extractOne(
        query,
        list(normalized_names.keys()),
        scorer=fuzz.WRatio,
        score_cutoff=85
    )

    if result:
        return normalized_names[result[0]]

    return None


if __name__ == "__main__":
    products = [
    "Glofel 5 mg 28 Tablets",
    "جلوفيل 5 ملجم 28 قرص",
    "Bioderma Sebium Gel 200 ml",
    "بيوديرما سيبيوم جل 200 مل",
    "Bioderma Sebium Gel 500 ml",
    "بيوديرما سيبيوم جل 500 مل"
]

    query = input("اكتب اسم المنتج: ")
    result = search_product(query, products)

    if result:
        print("المنتج المطابق:", result)
    else:
        print("لم نتمكن من تحديد المنتج بدقة")
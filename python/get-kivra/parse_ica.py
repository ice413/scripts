import os
import json
import re

receipts_root = '<PATH_TO>/Receipts/json'
sql_file = 'receipts.sql'

def extract_quantity(quantity_cost):
    if not quantity_cost:
        return 1
    match = re.search(r'(\d+)\s*st\s*\*', quantity_cost)
    if match:
        return int(match.group(1))
    return 1

def extract_price_per_item(quantity_cost):
    if not quantity_cost:
        return "0"
    match = re.search(r'\*\s*([\d,]+)\s*kr', quantity_cost)
    if match:
        return match.group(1).replace(',', '.')
    return "0"

def extract_price_per_kilo(quantity_cost):
    if not quantity_cost:
        return "0"
    match = re.search(r'\*\s*([\d,.]+)\s*kr/kg', quantity_cost)
    if match:
        return match.group(1).replace(',', '.')
    return "0"

def sql_escape(s):
    """Escape single quotes for safe SQL string generation."""
    if s is None:
        return ''
    return str(s).replace("'", "''")

def extract_receipt_number(content):
    """Extracts 'Kvittonummer' from nested JSON structure."""
    payment_info = content.get("paymentInformation", {})
    cash_register = payment_info.get("cashRegister", {}).get("cashRegister", [])
    for entry in cash_register:
        if entry.get("property", "").lower() == "kvittonummer":
            return entry.get("value", "")
    return ""  # Not found

def parse_receipt(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    content = data.get('content', {})
    header = content.get('header', {})
    store_info = content.get('storeInformation', {}).get('storeInformation', [{}])
    items = content.get('items', {}).get('allItems', {}).get('items', [])

    date = header.get('isoDate', '')
    store = store_info[0].get('property', '')
    total = header.get('totalPurchaseAmount', '')
    receipt_number = extract_receipt_number(content)

    sqls = []
    for item in items:
        name = item.get('name', '')
        price = item.get('money', {}).get('formatted', '')
        quantity_cost = item.get('quantityCost', {}).get('formatted') if item.get('quantityCost') else None
        quantity = extract_quantity(quantity_cost)
        price_per_item = extract_price_per_item(quantity_cost) if quantity > 1 else "0"
        price_per_kilo = extract_price_per_kilo(quantity_cost)

        sql = (
            "INSERT INTO receipts "
            "(date, store, total, product, price, quantity, price_per_item, price_per_kilo, receipt_number) "
            "VALUES ('{date}', '{store}', '{total}', '{name}', '{price}', '{quantity}', "
            "'{price_per_item}', '{price_per_kilo}', '{receipt_number}');"
        ).format(
            date=sql_escape(date),
            store=sql_escape(store),
            total=sql_escape(total),
            name=sql_escape(name),
            price=sql_escape(price),
            quantity=sql_escape(quantity),
            price_per_item=sql_escape(price_per_item),
            price_per_kilo=sql_escape(price_per_kilo),
            receipt_number=sql_escape(receipt_number)
        )
        sqls.append(sql)
    return sqls


# --- main script ---
# Make sure to define these paths before running:
# receipts_root = "path/to/json/files"
# sql_file = "output.sql"

with open(sql_file, 'w', encoding='utf-8') as out:
    for root, dirs, files in os.walk(receipts_root):
        for filename in files:
            if filename.endswith('.json'):
                filepath = os.path.join(root, filename)
                sqls = parse_receipt(filepath)
                for sql in sqls:
                    out.write(sql + '\n')

print(f"SQL statements written to {sql_file}")
